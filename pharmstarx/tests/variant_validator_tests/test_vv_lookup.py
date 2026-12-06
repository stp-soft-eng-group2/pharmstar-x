import logging
from unittest.mock import patch

import pytest
import requests
from django.core.cache import cache

from pgx_search_app.services import variant_validator as validator

NC_CODE = "NC_000017.10:g.48275363C>A"


@pytest.fixture
def auth():
    with patch.object(validator, "_get_auth_state", return_value={"id_token": "id"}):
        yield


@pytest.fixture
def call_api(auth):
    with patch.object(validator, "call_algorithm_api") as fake_call:
        yield fake_call


def cache_response(code, response):
    variant = validator._normalize_variant(validator._grch38_variant(code))
    cache.set(validator._variant_cache_key(variant), response)


# get_validated_variant


def test_get_validated_variant_requests_grch38_mane_and_caches(
    call_api, col1a1_response, expected_col1a1
):
    call_api.return_value = col1a1_response

    first = validator.get_validated_variant(f"  {NC_CODE} ")
    second = validator.get_validated_variant(NC_CODE)

    assert first == second == expected_col1a1
    assert call_api.call_count == 1
    assert call_api.call_args.args[2] == [
        {
            "variant_description": [NC_CODE],
            "genome_build": "GRCh38",
            "select_transcripts": ["mane_select"],
        }
    ]


def test_get_validated_variant_wraps_request_errors(call_api):
    call_api.side_effect = requests.ReadTimeout("slow")

    with pytest.raises(validator.VariantValidatorError, match=r"\(ReadTimeout\)"):
        validator.get_validated_variant(NC_CODE)


def test_get_validated_variant_reports_http_status(call_api):
    response = requests.Response()
    response.status_code = 503
    call_api.side_effect = requests.HTTPError(response=response)

    with pytest.raises(validator.VariantValidatorError, match="HTTP 503"):
        validator.get_validated_variant(NC_CODE)


@pytest.mark.parametrize("bad", ["", "   ", None, 123])
def test_get_validated_variant_rejects_empty_or_non_string(bad):
    with pytest.raises(ValueError):
        validator.get_validated_variant(bad)


# get_validated_variants


def test_get_validated_variants_dedupes_and_keys_by_code(
    call_api, col1a1_response, expected_col1a1
):
    call_api.return_value = col1a1_response

    results = validator.get_validated_variants([NC_CODE, NC_CODE])

    assert results == {NC_CODE: expected_col1a1}
    assert call_api.call_count == 1


def test_get_validated_variants_stops_calling_api_after_failure(
    call_api, col1a1_response, caplog
):
    cache_response("A", col1a1_response)
    cache_response("D", col1a1_response)
    call_api.side_effect = requests.ReadTimeout("slow")

    with caplog.at_level(logging.WARNING):
        results = validator.get_validated_variants(["A", "B", "C", "D"])

    assert list(results) == ["A", "B", "C", "D"]
    assert results["A"]["hgvs_transcript_variant"] == "NM_000088.4:c.589G>T"
    assert results["B"] is None
    assert results["C"] is None
    assert results["D"]["submitted_variant"] == "D"
    assert call_api.call_count == 1  # only B; C is never sent
    assert "unavailable at B" in caplog.text


def test_get_validated_variants_rejects_a_single_string():
    with pytest.raises(ValueError, match="list"):
        validator.get_validated_variants(NC_CODE)


def test_get_validated_variants_validates_all_codes_before_calling_api(call_api):
    with pytest.raises(ValueError):
        validator.get_validated_variants([NC_CODE, ""])

    call_api.assert_not_called()
