from unittest.mock import MagicMock, patch

import pytest
import requests

from pgx_search_app.services import variant_validator as validator


def ok_response(json_data=None):
    response = MagicMock()
    response.json.return_value = json_data or {"flag": "gene_variant"}
    return response


def status_response(status_code):
    response = requests.Response()
    response.status_code = status_code
    return response


@pytest.fixture
def sleep():
    with patch.object(validator.time, "sleep") as fake_sleep:
        yield fake_sleep


@pytest.fixture
def post():
    with patch.object(validator.requests, "post") as fake_post:
        yield fake_post


@pytest.fixture(autouse=True)
def retry_settings(settings):
    settings.VARIANT_VALIDATOR_CONNECT_TIMEOUT = 5
    settings.VARIANT_VALIDATOR_READ_TIMEOUT = 45
    settings.VARIANT_VALIDATOR_MAX_RETRIES = 1
    settings.VARIANT_VALIDATOR_RETRY_BACKOFF = 2


def call_api():
    return validator.call_algorithm_api("id", "https://vv.test", [{"a": 1}], None)


def test_request_timeout_comes_from_settings(settings):
    settings.VARIANT_VALIDATOR_CONNECT_TIMEOUT = 3
    settings.VARIANT_VALIDATOR_READ_TIMEOUT = 60

    assert validator._request_timeout() == (3.0, 60.0)


def test_timeout_tuple_is_passed_to_requests(post, sleep):
    post.return_value = ok_response()

    call_api()

    assert post.call_args.kwargs["timeout"] == (5.0, 45.0)
    sleep.assert_not_called()


def test_read_timeout_is_retried_once_then_succeeds(post, sleep):
    post.side_effect = [requests.ReadTimeout("slow"), ok_response()]

    assert call_api() == {"flag": "gene_variant"}
    assert post.call_count == 2
    sleep.assert_called_once_with(2.0)


def test_persistent_timeout_raises_after_retries(post, sleep):
    post.side_effect = requests.ReadTimeout("slow")

    with pytest.raises(requests.ReadTimeout):
        call_api()

    assert post.call_count == 2
    sleep.assert_called_once_with(2.0)


def test_connection_error_is_retried(post, sleep):
    post.side_effect = [requests.ConnectionError("reset"), ok_response()]

    call_api()

    assert post.call_count == 2


@pytest.mark.parametrize("status_code", [429, 502, 503, 504])
def test_transient_http_status_is_retried(post, sleep, status_code):
    post.side_effect = [status_response(status_code), ok_response()]

    assert call_api() == {"flag": "gene_variant"}
    assert post.call_count == 2


def test_persistent_503_raises_after_retries(post, sleep):
    post.return_value = status_response(503)

    with pytest.raises(requests.HTTPError):
        call_api()

    assert post.call_count == 2


@pytest.mark.parametrize("status_code", [400, 401, 403, 500])
def test_non_transient_http_status_is_not_retried(post, sleep, status_code):
    post.return_value = status_response(status_code)

    with pytest.raises(requests.HTTPError):
        call_api()

    assert post.call_count == 1
    sleep.assert_not_called()


def test_backoff_doubles_between_attempts(post, sleep, settings):
    settings.VARIANT_VALIDATOR_MAX_RETRIES = 2
    post.side_effect = requests.ReadTimeout("slow")

    with pytest.raises(requests.ReadTimeout):
        call_api()

    assert post.call_count == 3
    assert [c.args[0] for c in sleep.call_args_list] == [2.0, 4.0]


def test_retries_can_be_disabled(post, sleep, settings):
    settings.VARIANT_VALIDATOR_MAX_RETRIES = 0
    post.side_effect = requests.ReadTimeout("slow")

    with pytest.raises(requests.ReadTimeout):
        call_api()

    assert post.call_count == 1
    sleep.assert_not_called()


@pytest.mark.parametrize(
    "function, args",
    [
        (validator.get_initial_tokens, ("user@example.com", "pw")),
        (validator.refresh_id_token, ("refresh", None)),
    ],
)
def test_token_requests_use_configured_timeout(function, args):
    response = MagicMock()
    response.headers = {"Authorization": "Bearer id"}
    response.json.return_value = {"refreshToken": "r", "userIDToken": "id"}
    with patch.object(validator.requests, "get", return_value=response) as get:
        function(*args)

    assert get.call_args.kwargs["timeout"] == (5.0, 45.0)
