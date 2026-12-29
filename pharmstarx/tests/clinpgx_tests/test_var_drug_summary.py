import csv

import pytest

from pgx_search_app.clinpgx import var_drug_summary
from pgx_search_app.clinpgx.var_drug_summary import (
    get_summary_annotation,
    get_allele_summary,
    search_summary_annotations,
)

# need to use monkeypatch to mock the dependencies in this case the load.tsv
# use fixture as mock dataset


@pytest.fixture
def sample_summary_dataset():
    return [
        {
            "Gene": "ABC",
            "Drug(s)": "clopidogrel",
            "Level of Evidence": "1A",
            "Phenotype Category": "Toxicity",
            "Variant/Haplotypes": "ABC*1",
            "Summary Annotation ID": "123",
            "Allele Matches": [],
        },
        {
            "Gene": "ABC",
            "Drug(s)": "paracetamol",
            "Level of Evidence": "3",
            "Phenotype Category": "Metabolism",
            "Variant/Haplotypes": "ABC*1 , ABC*2, ABC*23",
            "Summary Annotation ID": "456",
            "Allele Matches": [],
        },
        {
            "Gene": "ABC",
            "Drug(s)": "omeprazole",
            "Level of Evidence": "3",
            "Phenotype Category": "Metabolism",
            "Variant/Haplotypes": "ABC*2 , ABC*23",
            "Summary Annotation ID": "789",
            "Allele Matches": [],
        },
    ]


@pytest.fixture
def sample_allele_dataset():
    return [
        {
            "Summary Annotation ID": "123",
            "Genotype/Allele": "*1",
            "Annotation Text": "Reduced function",
        },
        {
            "Summary Annotation ID": "123",
            "Genotype/Allele": "*11",
            "Annotation Text": "Increased function",
        },
        {
            "Summary Annotation ID": "456",
            "Genotype/Allele": "*1",
            "Annotation Text": "Reduced function",
        },
    ]


# use monkeypatch to mock load_tsvin get_summary_annotation function
def test_return_summary_valid_allele(monkeypatch, sample_summary_dataset):

    monkeypatch.setattr(
        # fucntion to replace, pythonfile.function, sample dataset
        "pgx_search_app.clinpgx.var_drug_summary.load_tsv",
        # lambda used to substitute load_tsv function to use dataset
        lambda _: sample_summary_dataset,
    )

    test_result = get_summary_annotation("ABC*1")

    assert len(test_result) == 2
    assert test_result[0]["Drug(s)"] == "clopidogrel"
    assert test_result[1]["Drug(s)"] == "paracetamol"


def test_return_empty_if_not_allele(monkeypatch, sample_summary_dataset):

    monkeypatch.setattr(
        # fucntion to replace, pythonfile.function, sample dataset
        "pgx_search_app.clinpgx.var_drug_summary.load_tsv",
        # lambda used to substitute load_tsv function to use dataset
        lambda _: sample_summary_dataset,
    )

    test_result = get_summary_annotation("ABC*5")

    assert test_result == []


def test_matching_summary_annotation_id(
    monkeypatch, sample_summary_dataset, sample_allele_dataset
):

    monkeypatch.setattr(
        # function to replace, pythonfile.function, sample dataset
        "pgx_search_app.clinpgx.var_drug_summary.load_tsv",
        # lambda used to substitute load_tsv function to use dataset
        lambda _: sample_allele_dataset,
    )

    test_result = get_allele_summary(sample_summary_dataset, "*1")

    assert test_result[0]["Summary Annotation ID"] == "123"
    assert len(test_result[0]["Allele Matches"]) == 1


def test_exact_allele_match_only(monkeypatch, sample_summary_dataset, sample_allele_dataset):

    monkeypatch.setattr(
        # function to replace, pythonfile.function, sample dataset
        "pgx_search_app.clinpgx.var_drug_summary.load_tsv",
        # lambda used to substitute load_tsv function to use dataset
        lambda _: sample_allele_dataset,
    )

    test_result = get_allele_summary(sample_summary_dataset, "*1")

    assert test_result[0]["Allele Matches"][0]["Genotype/Allele"] == "*1"
    assert test_result[0]["Summary Annotation ID"] == "123"
    assert len(test_result[0]["Allele Matches"]) == 1


def test_functions_happy_path():
    # uses real dataset
    result = search_summary_annotations("CYP2C19*5")

    assert len(result) > 0


def test_correct_final_output():
    # uses real dataset
    result = search_summary_annotations("CYP2C19*5")

    assert "Gene" in result[0]
    assert "Drug(s)" in result[0]
    assert "Allele Matches" in result[0]


def test_invalid_input_format():

    with pytest.raises(ValueError):
        search_summary_annotations("ABC")  # valueError?


def test_empty_string_input():

    with pytest.raises(ValueError):
        search_summary_annotations("")


def test_summary_without_allele_record_returns_empty(monkeypatch):
    summary_record = {
        "Gene": "ABC",
        "Drug(s)": "clopidogrel",
        "Level of Evidence": "1A",
        "Phenotype Category": "Toxicity",
        "Variant/Haplotypes": "ABC*1",
        "Summary Annotation ID": "123",
        "Allele Matches": [],
    }
    allele_record = {
        "Summary Annotation ID": "123",
        "Genotype/Allele": "*2",
        "Annotation Text": "Normal function",
    }
    monkeypatch.setattr(
        var_drug_summary,
        "load_tsv",
        lambda filename: (
            [summary_record] if filename == "summary_annotations.tsv" else [allele_record]
        ),
    )

    assert search_summary_annotations("ABC*1") == []


def test_summary_loader_csv_error_is_propagated(monkeypatch):
    def fail_to_load(_):
        raise csv.Error("invalid TSV")

    monkeypatch.setattr(var_drug_summary, "load_tsv", fail_to_load)

    with pytest.raises(csv.Error, match="invalid TSV"):
        get_summary_annotation("ABC*1")


def test_allele_loader_csv_error_is_propagated(monkeypatch):
    def fail_to_load(_):
        raise csv.Error("invalid TSV")

    monkeypatch.setattr(var_drug_summary, "load_tsv", fail_to_load)

    with pytest.raises(csv.Error, match="invalid TSV"):
        get_allele_summary([{"Summary Annotation ID": "123"}], "*1")


def test_summary_annotation_keeps_phenotypes_and_url(monkeypatch):
    record = {
        "Gene": "ABC",
        "Drug(s)": "clobazam",
        "Level of Evidence": "3",
        "Phenotype Category": "Dosage",
        "Variant/Haplotypes": "ABC*2",
        "Summary Annotation ID": "1",
        "Phenotype(s)": "Epilepsy",
        "URL": "https://www.clinpgx.org/summaryAnnotation/1",
    }
    monkeypatch.setattr(var_drug_summary, "load_tsv", lambda _: [record])

    result = get_summary_annotation("ABC*2")

    assert result[0]["Phenotype(s)"] == "Epilepsy"
    assert result[0]["URL"] == "https://www.clinpgx.org/summaryAnnotation/1"
