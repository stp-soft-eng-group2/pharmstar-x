import pytest

from pgx_search_app import connect


def make_variant(variant_id, hgvs, position=""):
    return {
        "hgvs": hgvs,
        "variantId": variant_id,
        "rsId": f"rs{variant_id}",
        "position": position,
        "impact": "splice defect",
        "variantFrequency": None,
        "referenceCollections": ["GRCh38"],
        "url": f"https://www.pharmvar.org/variant/{variant_id}",
    }


ALLELE = {
    "alleleName": "CYP2C19*2",
    "geneSymbol": "CYP2C19",
    "pvId": "PV00001",
    "function": "no function",
    "hgvs": "NC_000010.11:g.94781859G>A",
    "variants": [
        make_variant(1, "NC_000010.11:g.94781859G>A"),
        make_variant(2, "NC_000010.11:g.94842866A>G"),
        make_variant(3, ""),  # no HGVS, so not sent to VariantValidator
    ],
    "url": "https://www.pharmvar.org/haplotype/1",
    "references": [{"pmid": "123"}],
}


@pytest.fixture
def sources(monkeypatch, settings):
    """Replace the dataset, ClinPGx and VariantValidator; record their calls."""
    settings.PHARMVAR_API_FALLBACK = False
    calls = {"clinpgx": [], "validator": []}

    def fake_clinpgx(allele):
        calls["clinpgx"].append(allele)
        return {"star_allele": allele, "variant_summary": []}

    def fake_validator(hgvs_list):
        calls["validator"].append(hgvs_list)
        return {hgvs: {"submitted_variant": hgvs} for hgvs in hgvs_list}

    monkeypatch.setattr(connect, "get_pharmvar_data", lambda: [ALLELE])
    monkeypatch.setattr(connect, "get_clinpgx_data", fake_clinpgx)
    monkeypatch.setattr(connect, "get_validated_variants", fake_validator)
    return calls


def test_connect_outputs_combines_all_sources(sources):
    result = connect.connect_outputs("cyp2c19*2")

    assert result["Allele Metadata"] == [
        {"alleleName": "CYP2C19*2"},
        {"geneSymbol": "CYP2C19"},
        {"pvId": "PV00001"},
        {"function": "no function"},
        {"hgvs": "NC_000010.11:g.94781859G>A"},
    ]
    assert [variant["variantId"] for variant in result["Variants"]] == [1, 2, 3]
    assert result["ClinPGx info"]["star_allele"] == "cyp2c19*2"
    assert sources["validator"] == [
        ["NC_000010.11:g.94781859G>A", "NC_000010.11:g.94842866A>G"]
    ]
    assert set(result["validated_variants"]) == {
        "NC_000010.11:g.94781859G>A",
        "NC_000010.11:g.94842866A>G",
    }
    assert result["pharmvar_sources"] == [
        {"url": "https://www.pharmvar.org/haplotype/1"},
        {"references": [{"pmid": "123"}]},
    ]


def test_connect_outputs_unknown_allele_skips_other_sources(sources):
    result = connect.connect_outputs("CYP2C19*999")

    assert result == {
        "Allele Metadata": "Un_available",
        "Variants": "Un_available",
        "ClinPGx info": "Un_available",
        "validated_variants": {},
        "pharmvar_sources": "Un_available",
    }
    assert sources == {"clinpgx": [], "validator": []}


def test_connect_outputs_handles_invalid_clinpgx_allele(sources, monkeypatch):
    def invalid_allele(allele):
        raise ValueError("bad star allele")

    monkeypatch.setattr(connect, "get_clinpgx_data", invalid_allele)

    result = connect.connect_outputs("CYP2C19*2")

    assert result["ClinPGx info"] == "Un_available"
    assert len(sources["validator"]) == 1


def test_connect_outputs_keeps_unvalidated_variants_as_none(sources, monkeypatch):
    monkeypatch.setattr(
        connect, "get_validated_variants", lambda hgvs_list: dict.fromkeys(hgvs_list)
    )

    result = connect.connect_outputs("CYP2C19*2")

    assert result["validated_variants"] == {
        "NC_000010.11:g.94781859G>A": None,
        "NC_000010.11:g.94842866A>G": None,
    }


def test_get_pharmvar_data_loads_once(monkeypatch):
    loads = []

    def fake_load(path):
        loads.append(path)
        return [ALLELE]

    monkeypatch.setattr(connect.pv, "data_load", fake_load)
    connect.get_pharmvar_data.cache_clear()
    try:
        first = connect.get_pharmvar_data()
        second = connect.get_pharmvar_data()
    finally:
        # Do not leave the fake dataset cached for other tests.
        connect.get_pharmvar_data.cache_clear()

    assert first is second
    assert loads == [connect.PHARMVAR_DATASET_PATH]
