import io
import json

import pytest

from pgx_search_app import pharmvar_parser

# Field order expected by variant_filtered, which reads "variants" at index 5.
ALLELE_FIELDS = (
    "alleleName",
    "geneSymbol",
    "pvId",
    "function",
    "hgvs",
    "variants",
    "url",
    "references",
)


@pytest.fixture(scope="module")
def dataset():
    return pharmvar_parser.data_load("data/pharmvar_dataset.json")


@pytest.fixture
def pharmvar_api(monkeypatch, settings):
    """Stand-in for the PharmVar API, with the fallback switched on.

    Returns the list of recorded calls and the list of alleles the fake API
    serves. Set "error" on the calls list to make the request fail.
    """

    class FakeResponse:
        def __init__(self, alleles):
            self.alleles = alleles

        def raise_for_status(self):
            pass

        def json(self):
            return self.alleles

    class Calls(list):
        error = None

    calls = Calls()
    alleles = []

    def fake_get(url, **kwargs):
        calls.append({"url": url, **kwargs})
        if calls.error:
            raise calls.error
        return FakeResponse(alleles)

    settings.PHARMVAR_API_FALLBACK = True
    settings.PHARMVAR_API_KEY = "test-key"
    monkeypatch.setattr(pharmvar_parser.requests, "get", fake_get)
    return calls, alleles


def make_variant(variant_id, hgvs, position="", reference_collections=()):
    return {
        "hgvs": hgvs,
        "variantId": variant_id,
        "rsId": f"rs{variant_id}",
        "position": position,
        "impact": "splice defect",
        "variantFrequency": None,
        "referenceCollections": list(reference_collections),
        "url": f"https://www.pharmvar.org/variant/{variant_id}",
        "extra": "dropped by variant_filtered",
    }


def make_allele(variants):
    return {
        "alleleName": "CYP2C19*2",
        "geneSymbol": "CYP2C19",
        "pvId": "PV00001",
        "function": "no function",
        "hgvs": "NC_000010.11:g.94781859G>A",
        "variants": variants,
        "url": "https://www.pharmvar.org/haplotype/1",
        "references": [],
    }


# data_load


def test_data_load_reads_project_dataset(dataset):
    assert isinstance(dataset, list)
    assert len(dataset) > 0


def test_data_load_propagates_missing_file():
    with pytest.raises(FileNotFoundError):
        pharmvar_parser.data_load("missing.json")


def test_data_load_propagates_invalid_json(monkeypatch):
    monkeypatch.setattr("builtins.open", lambda *args, **kwargs: io.StringIO("not json"))

    with pytest.raises(json.JSONDecodeError):
        pharmvar_parser.data_load("invalid.json")


@pytest.mark.parametrize("content", ["", "   \n", "[]"])
def test_data_load_rejects_empty_dataset(monkeypatch, content):
    monkeypatch.setattr("builtins.open", lambda *args, **kwargs: io.StringIO(content))

    with pytest.raises(pharmvar_parser.EmptyDatasetError):
        pharmvar_parser.data_load("empty.json")


# search_star


def test_search_star_finds_case_insensitive_input(pharmvar_api):
    dataset = [{"alleleName": "CYP2C19*1"}, {"alleleName": "CYP2C19*2"}]

    assert pharmvar_parser.search_star(dataset, "cyp2c19*2") == dataset[1]
    assert pharmvar_api[0] == []


def test_search_star_finds_allele_in_project_dataset(dataset):
    result = pharmvar_parser.search_star(dataset, "CYP2C19*2")

    assert result["alleleName"] == "CYP2C19*2"
    assert result["geneSymbol"] == "CYP2C19"


def test_search_star_returns_unavailable_for_no_match(pharmvar_api):
    calls, _ = pharmvar_api

    assert (
        pharmvar_parser.search_star([{"alleleName": "CYP2C19*2"}], "CYP2C19*99") == "Un_available"
    )
    assert pharmvar_parser.search_star([], "CYP2C19*99") == "Un_available"
    # The second search uses the cached download.
    assert len(calls) == 1


def test_search_star_finds_allele_from_api_fallback(pharmvar_api):
    calls, api_alleles = pharmvar_api
    api_alleles.append({"alleleName": "CYP2C19*99"})

    assert pharmvar_parser.search_star([{"alleleName": "CYP2C19*2"}], "cyp2c19*99") == {
        "alleleName": "CYP2C19*99"
    }
    assert calls[0]["url"] == pharmvar_parser.PHARMVAR_ALLELES_API_URL
    assert calls[0]["headers"] == {"Api-Key": "test-key"}


def test_api_fallback_is_off_by_default(pharmvar_api, settings):
    calls, _ = pharmvar_api
    settings.PHARMVAR_API_FALLBACK = False

    assert pharmvar_parser.search_star([], "CYP2C19*99") == "Un_available"
    assert calls == []


def test_api_fallback_is_skipped_without_api_key(pharmvar_api, settings):
    calls, _ = pharmvar_api
    settings.PHARMVAR_API_KEY = None

    assert pharmvar_parser.search_star([], "CYP2C19*99") == "Un_available"
    assert calls == []


def test_api_fallback_passes_timeout(pharmvar_api, settings):
    calls, _ = pharmvar_api
    settings.PHARMVAR_API_CONNECT_TIMEOUT = 3
    settings.PHARMVAR_API_READ_TIMEOUT = 20

    pharmvar_parser.search_pharmvar_api("CYP2C19*99")

    assert calls[0]["timeout"] == (3, 20)


@pytest.mark.parametrize(
    "error",
    [
        pharmvar_parser.requests.Timeout("too slow"),
        pharmvar_parser.requests.HTTPError("401 Unauthorized"),
        ValueError("not JSON"),
    ],
)
def test_api_fallback_errors_return_unavailable(pharmvar_api, error):
    calls, _ = pharmvar_api
    calls.error = error

    assert pharmvar_parser.search_pharmvar_api("CYP2C19*99") == "Un_available"
    assert len(calls) == 1
    assert pharmvar_parser.pharmvar_api_down() is True


def test_api_download_is_cached_and_keeps_only_new_alleles(pharmvar_api):
    calls, api_alleles = pharmvar_api
    local = [{"alleleName": "CYP2C19*2"}]
    api_alleles.extend(
        [
            {"alleleName": "CYP2C19*2"},
            {"alleleName": "CYP2C19*98"},
            {"alleleName": "CYP2C19*99"},
        ]
    )

    assert pharmvar_parser.search_star(local, "CYP2C19*98") == {"alleleName": "CYP2C19*98"}
    assert pharmvar_parser.search_star(local, "CYP2C19*99") == {"alleleName": "CYP2C19*99"}
    assert pharmvar_parser.search_star(local, "CYP2C19*97") == "Un_available"
    assert len(calls) == 1
    assert set(pharmvar_parser.cache.get(pharmvar_parser.PHARMVAR_API_CACHE_KEY)) == {
        "CYP2C19*98",
        "CYP2C19*99",
    }


def test_api_download_uses_cache_ttl(pharmvar_api, settings, monkeypatch):
    settings.PHARMVAR_API_CACHE_TTL = 123
    stored = {}

    class FakeCache:
        def get(self, key):
            return None

        def set(self, key, value, timeout):
            stored[key] = timeout

    monkeypatch.setattr(pharmvar_parser, "cache", FakeCache())

    pharmvar_parser.fetch_new_pharmvar_alleles()

    assert stored == {pharmvar_parser.PHARMVAR_API_CACHE_KEY: 123}


def test_api_is_not_retried_soon_after_a_failure(pharmvar_api, settings):
    calls, api_alleles = pharmvar_api
    calls.error = pharmvar_parser.requests.ConnectionError("down")

    assert pharmvar_parser.search_pharmvar_api("CYP2C19*99") == "Un_available"
    calls.error = None
    api_alleles.append({"alleleName": "CYP2C19*99"})
    assert pharmvar_parser.search_pharmvar_api("CYP2C19*99") == "Un_available"
    assert len(calls) == 1

    # Once the retry window has passed, PharmVar is asked again.
    pharmvar_parser.cache.delete(pharmvar_parser.PHARMVAR_API_DOWN_KEY)
    assert pharmvar_parser.search_pharmvar_api("CYP2C19*99") == {"alleleName": "CYP2C19*99"}
    assert len(calls) == 2


@pytest.mark.parametrize(
    "fallback, key, expected",
    [(True, "test-key", True), (True, None, False), (False, "test-key", False)],
)
def test_pharmvar_api_enabled(settings, fallback, key, expected):
    settings.PHARMVAR_API_FALLBACK = fallback
    settings.PHARMVAR_API_KEY = key

    assert pharmvar_parser.pharmvar_api_enabled() is expected


# filter


def test_filter_returns_requested_fields():
    record = {"alleleName": "CYP2C19*2", "geneSymbol": "CYP2C19"}

    assert pharmvar_parser.filter(record, "alleleName", "geneSymbol") == [
        {"alleleName": "CYP2C19*2"},
        {"geneSymbol": "CYP2C19"},
    ]


def test_filter_propagates_missing_field():
    with pytest.raises(KeyError):
        pharmvar_parser.filter({"alleleName": "CYP2C19*2"}, "geneSymbol")


def test_filter_passes_unavailable_through():
    assert pharmvar_parser.filter("Un_available", "alleleName") == "Un_available"


# variant_filtered


def test_variant_filtered_dedupes_and_orders_by_reference_quality():
    grch38 = make_variant(1, "NC_000010.11:g.1A>G", reference_collections=["GRCh38"])
    grch37_duplicate = make_variant(1, "NC_000010.10:g.1A>G", reference_collections=["GRCh37"])
    positioned = make_variant(2, "NG_008384.3:g.2A>G", position="NC_000010.11:g.2A>G")
    positioned_duplicate = make_variant(2, "NM_000769.4:c.2A>G", position="NC_000010.11:g.2A>G")
    unplaced = make_variant(3, "NM_000769.4:c.3A>G")
    unplaced_duplicate = make_variant(3, "NM_000769.4:c.3A>G")
    filtered = pharmvar_parser.filter(
        make_allele(
            [
                grch38,
                grch37_duplicate,
                positioned,
                positioned_duplicate,
                unplaced,
                unplaced_duplicate,
            ]
        ),
        *ALLELE_FIELDS,
    )

    variants = pharmvar_parser.variant_filtered(filtered)

    # GRCh37/38 first, then variants with no NC_ ref, then with an NC_ position.
    assert [variant["variantId"] for variant in variants] == [1, 3, 2]
    assert variants[0]["hgvs"] == "NC_000010.11:g.1A>G"
    assert "extra" not in variants[0]


def test_variant_filtered_passes_unavailable_through():
    assert pharmvar_parser.variant_filtered("Un_available") == "Un-available"


# validator_connector


def test_validator_connector_prefers_nc_hgvs_then_nc_position():
    variants = [
        make_variant(1, "NC_000010.11:g.1A>G"),
        make_variant(2, "NG_008384.3:g.2A>G", position="NC_000010.11:g.2A>G"),
        make_variant(3, "NM_000769.4:c.3A>G"),
    ]

    assert json.loads(pharmvar_parser.validator_connector(variants)) == [
        "NC_000010.11:g.1A>G",
        "NC_000010.11:g.2A>G",
        "NM_000769.4:c.3A>G",
    ]


def test_validator_connector_passes_unavailable_through():
    assert pharmvar_parser.validator_connector("Un-available") == "Un-available"


# Whole parser pipeline on the real dataset


def test_pipeline_returns_validator_input_for_real_allele(dataset):
    allele = pharmvar_parser.search_star(dataset, "CYP2C19*2")
    filtered = pharmvar_parser.filter(allele, *ALLELE_FIELDS)
    variants = pharmvar_parser.variant_filtered(filtered)
    payload = json.loads(pharmvar_parser.validator_connector(variants))

    assert len(filtered) == len(ALLELE_FIELDS)
    assert len(variants) == 3
    assert all(hgvs.startswith("NC_") for hgvs in payload)
