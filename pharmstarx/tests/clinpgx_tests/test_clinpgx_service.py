import pytest

from pgx_search_app.clinpgx import clinpgx_service
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data


def test_clinpgx_happy_path(monkeypatch):
    summaries = [{
        "Gene": "CYP2C19",
        "Drug(s)": "clopidogrel",
        "Level of Evidence": "1A",
        "Phenotype Category": "Toxicity",
        "Allele Matches": [{"Genotype/Allele": "*2"}],
    }]
    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: summaries)
    monkeypatch.setattr(clinpgx_service, "get_drug_label_information", lambda *_: [{
        "Source": "FDA",
        "Testing Level": "Actionable PGX",
    }])
    monkeypatch.setattr(clinpgx_service, "get_relationship", lambda *_: [{
        "Chemical_id": "PA450704",
        "Gene_id": "PA124",
    }])
    monkeypatch.setattr(clinpgx_service, "get_guidelines", lambda *_: [{
        "source": "cpic",
        "guideline_title": "Clopidogrel and CYP2C19",
        "literature_file": "https://example.test/guideline.pdf",
    }])

    result = get_clinpgx_data("CYP2C19*2")

    assert result["star_allele"] == "CYP2C19*2"
    assert result["variant_summary"] == [{
        "drug": "clopidogrel",
        "level_of_evidence": "1A",
        "phenotype_category": "Toxicity",
        "summary_annotation": [{"Genotype/Allele": "*2"}],
        "drug_labels": [{"source": "FDA", "PGX Level": "Actionable PGX"}],
        "guidelines": [{
            "source": "cpic",
            "title": "Clopidogrel and CYP2C19",
            "literature_link": "https://example.test/guideline.pdf",
        }],
    }]


def test_empty_input():
    
    with pytest.raises(ValueError):
        get_clinpgx_data("")



def test_invalid_input():

    with pytest.raises(ValueError):
        get_clinpgx_data("$$$")


def test_no_match_found():
    result = get_clinpgx_data("ABC*2")

    assert result == {"star_allele": "ABC*2", "variant_summary": []}


def test_empty_related_records_are_supported(monkeypatch):
    record = {
        "Gene": "CYP2C19",
        "Drug(s)": "clopidogrel",
        "Level of Evidence": "1A",
        "Phenotype Category": "Toxicity",
        "Allele Matches": [],
    }
    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: [record])
    monkeypatch.setattr(clinpgx_service, "get_drug_label_information", lambda *_: [])
    monkeypatch.setattr(clinpgx_service, "get_relationship", lambda *_: [])

    result = get_clinpgx_data("CYP2C19*5")

    assert result["variant_summary"][0]["drug_labels"] == []
    assert result["variant_summary"][0]["guidelines"] == []