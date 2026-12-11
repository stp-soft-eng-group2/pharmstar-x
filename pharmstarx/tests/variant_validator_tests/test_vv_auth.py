import base64
import json
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from django.core.cache import cache

from pgx_search_app.services import variant_validator as validator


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
