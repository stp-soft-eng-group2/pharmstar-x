import base64
import json
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from pgx_search_app.services import variant_validator as validator


class VariantValidatorServiceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @override_settings(
        VARIANT_VALIDATOR_CACHE_TTL=86400, VARIANT_VALIDATOR_MISSING_CACHE_TTL=60
    )
    @patch.object(
        validator,
        "_get_auth_state",
        return_value={"id_token": "id", "session_cookie": "cookie"},
    )
    @patch.object(validator, "call_algorithm_api")
    def test_caches_each_result_independently_and_forces_mane_select(
        self, call_api, _auth
    ):
        call_api.side_effect = [
            {
                "flag": "gene_variant",
                "NM_000088.4:c.589G>T": {"submitted_variant": "NM_000088.3:c.589G>T"},
            },
            {
                "flag": "gene_variant",
                "NM_000518.6:c.20A>T": {"submitted_variant": "NM_000518.5:c.20A>T"},
            },
        ]
        first = {"description": "NM_000088.3:c.589G>T", "genome_build": "GRCh38"}
        second = {"description": "NM_000518.5:c.20A>T", "genome_build": "GRCh38"}

        first_result = validator.validate_variants([first, second])
        second_result = validator.validate_variants([second, first])

        self.assertEqual(
            first_result[0]["NM_000088.4:c.589G>T"]["submitted_variant"],
            "NM_000088.3:c.589G>T",
        )
        self.assertEqual(
            first_result[1]["NM_000518.6:c.20A>T"]["submitted_variant"],
            "NM_000518.5:c.20A>T",
        )
        self.assertEqual(second_result, [first_result[1], first_result[0]])
        self.assertEqual(call_api.call_count, 2)
        for call in call_api.call_args_list:
            payload = call.args[2]
            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]["select_transcripts"], ["mane_select"])

    @override_settings(VARIANT_VALIDATOR_MISSING_CACHE_TTL=60)
    @patch.object(
        validator,
        "_get_auth_state",
        return_value={"id_token": "id", "session_cookie": None},
    )
    @patch.object(
        validator,
        "call_algorithm_api",
        return_value={"flag": "gene_variant", "metadata": {}},
    )
    def test_briefly_caches_missing_result(self, call_api, _auth):
        variant = {"description": "not-found", "genome_build": "GRCh38"}

        validator.validate_variants([variant])
        validator.validate_variants([variant])

        self.assertEqual(call_api.call_count, 1)

    def test_normalizes_alias_and_rejects_multiple_descriptions(self):
        normalized = validator._normalize_variant(
            {"variant_description": ["NM_000088.3:c.589G>T"], "genome_build": "GRCh38"}
        )
        self.assertEqual(normalized["select_transcripts"], ["mane_select"])
        with self.assertRaises(ValueError):
            validator._normalize_variant(
                {"variant_description": ["a", "b"], "genome_build": "GRCh38"}
            )

    @patch.object(validator, "_refresh_auth_state")
    def test_expired_cached_token_is_refreshed(self, refresh):
        stale_state = {
            "id_token": "expired",
            "refresh_token": "refresh",
            "session_cookie": "session-cookie",
            "expires_at": time.time() - 10,
        }
        refreshed_state = {
            **stale_state,
            "id_token": "new-id",
            "expires_at": time.time() + 3600,
        }
        cache.set(validator.AUTH_CACHE_KEY, stale_state)
        refresh.return_value = refreshed_state

        state = validator._get_auth_state()

        self.assertEqual(state["id_token"], "new-id")
        refresh.assert_called_once_with(stale_state)

    @patch.object(
        validator,
        "_get_auth_state",
        side_effect=[
            {"id_token": "old-id", "session_cookie": "session-cookie"},
            {"id_token": "new-id", "session_cookie": "rotated-cookie"},
        ],
    )
    @patch.object(validator, "call_algorithm_api")
    def test_auth_rejection_refreshes_and_retries_once(self, call_api, get_auth):
        unauthorized = validator.requests.HTTPError()
        unauthorized.response = type("Response", (), {"status_code": 401})()
        call_api.side_effect = [unauthorized, {"flag": "gene_variant", "metadata": {}}]

        result = validator.validate_variants(
            [{"description": "NM_000088.3:c.589G>T", "genome_build": "GRCh38"}]
        )

        self.assertEqual(result[0]["flag"], "gene_variant")
        self.assertEqual(call_api.call_count, 2)
        self.assertEqual(call_api.call_args_list[1].args[0], "new-id")
        get_auth.assert_called_with(force_refresh=True)


# Low-level auth and HTTP helpers

def make_jwt(payload):
    body = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"header.{body}.signature"


def fake_response(json_data=None, headers=None, cookies=None):
    response = MagicMock()
    response.json.return_value = json_data or {}
    response.headers = headers or {}
    response.cookies = cookies or {}
    return response


def test_token_expiry_reads_exp_claim():
    assert validator._token_expiry(make_jwt({"exp": 1234})) == 1234.0


@pytest.mark.parametrize("token", ["not-a-jwt", "a.!!!.c", make_jwt({"sub": "x"})])
def test_token_expiry_falls_back_to_one_hour(token):
    before = time.time()

    expiry = validator._token_expiry(token)

    assert before + 3590 < expiry < time.time() + 3610


@patch.object(validator.requests, "get")
def test_get_initial_tokens_uses_basic_auth(get):
    get.return_value = fake_response(
        json_data={"refreshToken": "refresh"},
        headers={"Authorization": "Bearer id-token"},
        cookies={"session": "cookie"},
    )

    tokens = validator.get_initial_tokens("user@example.com", "pw")

    assert tokens == ("id-token", "refresh", "cookie")
    expected = base64.b64encode(b"user@example.com:pw").decode()
    assert get.call_args.kwargs["headers"] == {"Authorization": f"Basic {expected}"}


@patch.object(validator.requests, "get", return_value=fake_response())
def test_get_initial_tokens_rejects_incomplete_response(_get):
    with pytest.raises(validator.VariantValidatorError, match="incomplete"):
        validator.get_initial_tokens("user@example.com", "pw")


@patch.object(validator.requests, "get")
def test_refresh_id_token_returns_new_token(get):
    get.return_value = fake_response(json_data={"userIDToken": "new-id"})

    assert validator.refresh_id_token("refresh", "cookie") == "new-id"
    assert get.call_args.kwargs["cookies"] == {"session": "cookie"}


@patch.object(validator.requests, "get", return_value=fake_response())
def test_refresh_id_token_rejects_missing_token(_get):
    with pytest.raises(validator.VariantValidatorError):
        validator.refresh_id_token("refresh", None)


@patch.object(validator.requests, "post")
def test_call_algorithm_api_posts_payload_with_bearer_token(post):
    post.return_value = fake_response(json_data={"flag": "gene_variant"})

    result = validator.call_algorithm_api("id", "https://vv.test", [{"a": 1}], None)

    assert result == {"flag": "gene_variant"}
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer id"
    assert post.call_args.kwargs["json"] == [{"a": 1}]
    assert post.call_args.kwargs["cookies"] is None


def test_auth_state_requires_credentials(monkeypatch):
    monkeypatch.setattr(validator, "EMAIL", None)

    with pytest.raises(validator.VariantValidatorError, match="not configured"):
        validator._auth_state_from_credentials()


def test_auth_state_from_credentials(monkeypatch):
    monkeypatch.setattr(validator, "EMAIL", "user@example.com")
    monkeypatch.setattr(validator, "PASSWORD", "pw")
    token = make_jwt({"exp": 9999999999})
    monkeypatch.setattr(
        validator, "get_initial_tokens", lambda *_: (token, "refresh", "cookie")
    )

    state = validator._auth_state_from_credentials()

    assert state == {
        "id_token": token,
        "refresh_token": "refresh",
        "session_cookie": "cookie",
        "expires_at": 9999999999.0,
    }


@patch.object(validator.requests, "get")
def test_refresh_auth_state_keeps_cookie_when_not_rotated(get):
    token = make_jwt({"exp": 9999999999})
    get.return_value = fake_response(json_data={"userIDToken": token})
    state = {"id_token": "old", "refresh_token": "refresh", "session_cookie": "cookie"}

    new_state = validator._refresh_auth_state(state)

    assert new_state["id_token"] == token
    assert new_state["session_cookie"] == "cookie"
    assert new_state["expires_at"] == 9999999999.0


@patch.object(validator.requests, "get", return_value=fake_response())
def test_refresh_auth_state_rejects_missing_token(_get):
    with pytest.raises(validator.VariantValidatorError):
        validator._refresh_auth_state({"refresh_token": "refresh"})


def test_get_auth_state_returns_current_cached_state():
    state = {"id_token": "id", "expires_at": time.time() + 3600}
    cache.set(validator.AUTH_CACHE_KEY, state)

    assert validator._get_auth_state() == state


def test_get_auth_state_logs_in_when_nothing_cached(monkeypatch):
    fresh = {"id_token": "id", "refresh_token": "r", "expires_at": time.time() + 3600}
    monkeypatch.setattr(validator, "_auth_state_from_credentials", lambda: fresh)

    assert validator._get_auth_state() == fresh
    assert cache.get(validator.AUTH_CACHE_KEY) == fresh
    assert cache.get(validator.AUTH_LOCK_KEY) is None


def test_get_auth_state_falls_back_to_login_when_refresh_fails(monkeypatch):
    stale = {"id_token": "old", "refresh_token": "r", "expires_at": 0}
    fresh = {"id_token": "new", "refresh_token": "r2", "expires_at": time.time() + 3600}
    cache.set(validator.AUTH_CACHE_KEY, stale)

    def failing_refresh(_state):
        raise validator.requests.ConnectionError("down")

    monkeypatch.setattr(validator, "_refresh_auth_state", failing_refresh)
    monkeypatch.setattr(validator, "_auth_state_from_credentials", lambda: fresh)

    assert validator._get_auth_state()["id_token"] == "new"


def test_get_auth_state_times_out_waiting_for_other_process(monkeypatch):
    cache.set(validator.AUTH_LOCK_KEY, "someone-else", timeout=30)
    # Patch only the validator's view of time: LocMemCache also calls time.time.
    ticks = iter(range(0, 1000, 2))
    fake_time = SimpleNamespace(time=lambda: next(ticks), sleep=lambda _: None)
    monkeypatch.setattr(validator, "time", fake_time)

    with pytest.raises(validator.VariantValidatorError, match="Timed out"):
        validator._get_auth_state()


@patch.object(validator, "_get_auth_state", return_value={"id_token": "id"})
@patch.object(validator, "call_algorithm_api", return_value=["not", "a", "dict"])
def test_validate_variants_rejects_unexpected_response(_call, _auth):
    with pytest.raises(validator.VariantValidatorError, match="unexpected"):
        validator.validate_variants([{"description": "x", "genome_build": "GRCh38"}])


@patch.object(validator, "_get_auth_state", return_value={"id_token": "id"})
@patch.object(validator, "call_algorithm_api")
def test_validate_variants_reraises_non_auth_http_errors(call_api, _auth):
    error = validator.requests.HTTPError()
    error.response = type("Response", (), {"status_code": 500})()
    call_api.side_effect = error

    with pytest.raises(validator.requests.HTTPError):
        validator.validate_variants([{"description": "x", "genome_build": "GRCh38"}])


@pytest.mark.parametrize(
    "variant",
    [
        "not-a-dict",
        {"description": "", "genome_build": "GRCh38"},
        {"description": "NC_1", "genome_build": " "},
    ],
)
def test_normalize_variant_rejects_invalid_input(variant):
    with pytest.raises(ValueError):
        validator._normalize_variant(variant)


def test_has_variant_result_handles_response_wrapper():
    assert validator._has_variant_result({"response": {"NM_1:c.1A>G": {}}})
    assert not validator._has_variant_result({"flag": "x", "metadata": {}})
    assert not validator._has_variant_result([])
