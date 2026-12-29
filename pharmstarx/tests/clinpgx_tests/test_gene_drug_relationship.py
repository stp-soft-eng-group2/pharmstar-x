import csv

import pytest
from pgx_search_app.clinpgx import gene_drug_relationship
from pgx_search_app.clinpgx.gene_drug_relationship import get_relationship


# using monkeypatch to replace load_tsv function with fixture dataset
@pytest.fixture
def sample_relationship_dataset():
    return [
        {
            "Entity2_id": "PA123",
            "Entity2_name": "omeprazole",
            "Entity1_id": "PA001",
            "Entity1_name": "ABC",
            "Evidence": "VariantAnnotation,Guideline,SummaryAnnotation",
        },
        {
            "Entity2_id": "PA456",
            "Entity2_name": "clopidogrel",
            "Entity1_id": "PA001",
            "Entity1_name": "ABC",
            "Evidence": "VariantAnnotation,Guideline,SummaryAnnotation",
        },
        {
            "Entity2_id": "PA456",
            "Entity2_name": "paracetamol",
            "Entity1_id": "PA001",
            "Entity1_name": "ABC",
            "Evidence": "VariantAnnotation,SummaryAnnotation",
        },
    ]


def test_happy_path(monkeypatch, sample_relationship_dataset):
    # act in place of load_tsv function
    monkeypatch.setattr(
        "pgx_search_app.clinpgx.gene_drug_relationship.load_tsv",
        lambda _: sample_relationship_dataset,
    )

    test_result = get_relationship("clopidogrel", "ABC")
    print(test_result)

    assert test_result[0]["Gene_id"] == "PA001"
    assert test_result[0]["Chemical_id"] == "PA456"
    assert test_result[0]["Evidence"] == "VariantAnnotation,Guideline,SummaryAnnotation"


def test_no_match_results(monkeypatch, sample_relationship_dataset):

    monkeypatch.setattr(
        "pgx_search_app.clinpgx.gene_drug_relationship.load_tsv",
        lambda _: sample_relationship_dataset,
    )
    # drug does not match gene
    test_result = get_relationship("warfarin", "ABC")
    # gene does not match drug
    test_result_2 = get_relationship("clopidogrel", "DEF")

    assert test_result == []
    assert test_result_2 == []


def test_case_insensitive(monkeypatch, sample_relationship_dataset):

    monkeypatch.setattr(
        "pgx_search_app.clinpgx.gene_drug_relationship.load_tsv",
        lambda _: sample_relationship_dataset,
    )

    test_result = get_relationship("ClopidoGrel", "AbC")
    print(test_result)

    assert test_result[0]["Gene_id"] == "PA001"


def test_no_guideline(monkeypatch, sample_relationship_dataset):

    # match successful but no guideline
    monkeypatch.setattr(
        "pgx_search_app.clinpgx.gene_drug_relationship.load_tsv",
        lambda _: sample_relationship_dataset,
    )

    test_result = get_relationship("paracetamol", "ABC")

    assert test_result == []


def test_empty_relationship_file_returns_empty(monkeypatch):
    monkeypatch.setattr(gene_drug_relationship, "load_tsv", lambda _: [])

    assert get_relationship("clopidogrel", "ABC") == []


def test_csv_error_is_propagated(monkeypatch):
    def fail_to_load(_):
        raise csv.Error("invalid TSV")

    monkeypatch.setattr(gene_drug_relationship, "load_tsv", fail_to_load)

    with pytest.raises(csv.Error, match="invalid TSV"):
        get_relationship("clopidogrel", "ABC")


def test_output_structure(monkeypatch, sample_relationship_dataset):

    monkeypatch.setattr(
        "pgx_search_app.clinpgx.gene_drug_relationship.load_tsv",
        lambda _: sample_relationship_dataset,
    )

    test_result = get_relationship("Clopidogrel", "ABC")

    print(test_result)

    assert "Gene_id" in test_result[0]
    assert "Gene_name" in test_result[0]
    assert "Chemical_id" in test_result[0]
    assert "Chemical_name" in test_result[0]
    assert "Evidence" in test_result[0]


# the index is built once per records list and rebuilt when the list changes
def test_relationship_index_is_reused_and_rebuilt(monkeypatch, sample_relationship_dataset):
    records = sample_relationship_dataset
    monkeypatch.setattr(gene_drug_relationship, "load_tsv", lambda _: records)

    first = gene_drug_relationship._relationship_index(records)
    assert gene_drug_relationship._relationship_index(records) is first
    assert len(get_relationship(" Clopidogrel", "abc")) == 0  # input is not stripped, as before
    assert len(get_relationship("CLOPIDOGREL", "abc")) == 1

    records = [dict(sample_relationship_dataset[0], Entity2_name=" Codeine ")]

    assert gene_drug_relationship._relationship_index(records) is not first
    assert get_relationship("codeine", "ABC")[0]["Chemical_name"] == " Codeine "
    assert get_relationship("clopidogrel", "ABC") == []
