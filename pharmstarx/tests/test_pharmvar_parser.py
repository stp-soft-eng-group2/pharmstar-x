import pytest

from pgx_search_app import pharmvar_parser


def test_search_star_finds_case_insensitive_input():
    dataset = [{"alleleName": "CYP2C19*2"}]

    assert pharmvar_parser.search_star(dataset, "cyp2c19*2") == dataset[0]


def test_filter_returns_requested_fields():
    record = {"alleleName": "CYP2C19*2", "geneSymbol": "CYP2C19"}

    assert pharmvar_parser.filter(record, "alleleName", "geneSymbol") == [
        {"alleleName": "CYP2C19*2"},
        {"geneSymbol": "CYP2C19"},
    ]


def test_filter_propagates_missing_field():
    with pytest.raises(KeyError):
        pharmvar_parser.filter({"alleleName": "CYP2C19*2"}, "geneSymbol")