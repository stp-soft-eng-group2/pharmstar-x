import io
import json

import pytest

from pgx_search_app import pharmvar_parser


def test_data_load_reads_project_dataset():
    result = pharmvar_parser.data_load("data/pharmvar_dataset.json")

    assert result
    assert isinstance(result, list)


def test_data_load_propagates_missing_file():
    with pytest.raises(FileNotFoundError):
        pharmvar_parser.data_load("missing.json")


def test_data_load_propagates_invalid_json(monkeypatch):
    monkeypatch.setattr("builtins.open", lambda *args, **kwargs: io.StringIO("not json"))

    with pytest.raises(json.JSONDecodeError):
        pharmvar_parser.data_load("invalid.json")


def test_search_star_finds_case_insensitive_input(monkeypatch):
    dataset = [{"alleleName": "CYP2C19*2"}]
    monkeypatch.setattr("builtins.input", lambda _: "cyp2c19*2")

    assert pharmvar_parser.search_star(dataset) == dataset[0]


def test_search_star_returns_unavailable_for_no_match(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "CYP2C19*99")

    assert pharmvar_parser.search_star([{"alleleName": "CYP2C19*2"}]) == "Un_available"
    assert pharmvar_parser.search_star([]) == "Un_available"


def test_filter_returns_requested_fields():
    record = {"alleleName": "CYP2C19*2", "geneSymbol": "CYP2C19"}

    assert pharmvar_parser.filter(record, "alleleName", "geneSymbol") == [
        {"alleleName": "CYP2C19*2"},
        {"geneSymbol": "CYP2C19"},
    ]


def test_filter_propagates_missing_field():
    with pytest.raises(KeyError):
        pharmvar_parser.filter({"alleleName": "CYP2C19*2"}, "geneSymbol")


def test_main_prints_filtered_result(monkeypatch, capsys):
    expected = [{"alleleName": "CYP2C19*2"}]
    monkeypatch.setattr(pharmvar_parser, "data_load", lambda _: [])
    monkeypatch.setattr(pharmvar_parser, "search_star", lambda _: {})
    monkeypatch.setattr(pharmvar_parser, "filter", lambda *_: expected)

    pharmvar_parser.main()

    assert capsys.readouterr().out.strip() == str(expected)