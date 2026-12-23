import pytest
import requests

from pgx_search_app.clinpgx import clinpgx_service
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data


def test_clinpgx_happy_path(monkeypatch):
    summaries = [
        {
            "Gene": "CYP2C19",
            "Drug(s)": "clopidogrel",
            "Level of Evidence": "1A",
            "Phenotype Category": "Toxicity",
            "Allele Matches": [{"Genotype/Allele": "*2"}],
        }
    ]
    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: summaries)
    monkeypatch.setattr(
        clinpgx_service,
        "get_drug_label_information",
        lambda *_: [
            {
                "Source": "FDA",
                "Testing Level": "Actionable PGX",
            }
        ],
    )
    monkeypatch.setattr(
        clinpgx_service,
        "get_relationship",
        lambda *_: [
            {
                "Chemical_id": "PA450704",
                "Gene_id": "PA124",
            }
        ],
    )
    monkeypatch.setattr(
        clinpgx_service,
        "get_guidelines",
        lambda *_: [
            {
                "source": "cpic",
                "guideline_title": "Clopidogrel and CYP2C19",
                "literature_file": "https://example.test/guideline.pdf",
            }
        ],
    )

    result = get_clinpgx_data("CYP2C19*2")

    assert result["star_allele"] == "CYP2C19*2"
    assert result["variant_summary"] == [
        {
            "drug": "clopidogrel",
            "level_of_evidence": "1A",
            "phenotype_category": "Toxicity",
            "phenotypes": "",
            "url": "",
            "summary_annotation": [{"Genotype/Allele": "*2"}],
            "drug_labels": [
                {
                    "source": "FDA",
                    "PGX Level": "Actionable PGX",
                    "label_id": "",
                    "name": "",
                    "dosing_info": False,
                    "alternate_drug": False,
                    "other_guidance": False,
                }
            ],
            "guidelines": [
                {
                    "source": "cpic",
                    "title": "Clopidogrel and CYP2C19",
                    "literature_link": "https://example.test/guideline.pdf",
                }
            ],
            "guidelines_unavailable": False,
        }
    ]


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
    assert result["variant_summary"][0]["guidelines_unavailable"] is False


def test_guideline_api_failure_does_not_fail_search(monkeypatch):
    records = [
        {
            "Gene": "CYP2C19",
            "Drug(s)": drug,
            "Level of Evidence": "1A",
            "Phenotype Category": "Toxicity",
            "Allele Matches": [],
        }
        for drug in ["clopidogrel", "citalopram"]
    ]

    def guidelines(chemical_id, gene_id):
        if chemical_id == "clopidogrel":
            raise requests.Timeout("request timed out")
        return [
            {
                "source": "cpic",
                "guideline_title": "Citalopram and CYP2C19",
                "literature_file": None,
            }
        ]

    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: records)
    monkeypatch.setattr(clinpgx_service, "get_drug_label_information", lambda *_: [])
    monkeypatch.setattr(
        clinpgx_service,
        "get_relationship",
        lambda drug, gene: [
            {
                "Chemical_id": drug,
                "Gene_id": "PA124",
            }
        ],
    )
    monkeypatch.setattr(clinpgx_service, "get_guidelines", guidelines)

    clopidogrel, citalopram = get_clinpgx_data("CYP2C19*2")["variant_summary"]

    assert clopidogrel["guidelines"] == []
    assert clopidogrel["guidelines_unavailable"] is True
    assert citalopram["guidelines"][0]["title"] == "Citalopram and CYP2C19"
    assert citalopram["guidelines_unavailable"] is False


def test_without_guidelines_skips_relationships_and_api(monkeypatch):
    record = {
        "Gene": "CYP2C19",
        "Drug(s)": "clopidogrel",
        "Level of Evidence": "1A",
        "Phenotype Category": "Efficacy",
        "Phenotype(s)": "Acute coronary syndrome",
        "URL": "https://www.clinpgx.org/summaryAnnotation/1",
        "Allele Matches": [],
    }

    def must_not_run(*args):
        raise AssertionError("should not be called without guidelines")

    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: [record])
    monkeypatch.setattr(clinpgx_service, "get_drug_label_information", lambda *_: [])
    monkeypatch.setattr(clinpgx_service, "get_relationship", must_not_run)
    monkeypatch.setattr(clinpgx_service, "get_guidelines", must_not_run)

    summary = get_clinpgx_data("CYP2C19*2", include_guidelines=False)["variant_summary"][0]

    assert summary["guidelines"] is None
    assert summary["phenotypes"] == "Acute coronary syndrome"
    assert summary["url"] == "https://www.clinpgx.org/summaryAnnotation/1"


def test_drug_label_details_are_kept(monkeypatch):
    record = {
        "Gene": "CYP2C19",
        "Drug(s)": "clopidogrel",
        "Level of Evidence": "1A",
        "Phenotype Category": "Efficacy",
        "Allele Matches": [],
    }
    monkeypatch.setattr(clinpgx_service, "search_summary_annotations", lambda _: [record])
    monkeypatch.setattr(
        clinpgx_service,
        "get_drug_label_information",
        lambda *_: [
            {
                "Drug Label ID": "PA166104948",
                "Name": "Annotation of FDA Label for clopidogrel and CYP2C19",
                "Source": "FDA",
                "Testing Level": "Actionable PGx",
                "Has Dosing Info": "",
                "Has Alternate Drug": "Alternate Drug",
                "Has Other Prescribing Guidance": "",
            }
        ],
    )
    monkeypatch.setattr(clinpgx_service, "get_relationship", lambda *_: [])

    label = get_clinpgx_data("CYP2C19*2")["variant_summary"][0]["drug_labels"][0]

    assert label["label_id"] == "PA166104948"
    assert label["name"] == "Annotation of FDA Label for clopidogrel and CYP2C19"
    assert (label["dosing_info"], label["alternate_drug"], label["other_guidance"]) == (
        False,
        True,
        False,
    )
