import json
import pytest

from pgx_search_app import pharmvar_parser as pv


def test_data_load_happy_path():
    result = pv.data_load("data/pharmvar_dataset.json")
    assert len(result) > 0
    assert isinstance(result, list)


def test_file_not_found():
    with pytest.raises(FileNotFoundError):
        pv.data_load("data/missing_file.json")

def test_no_match_found():
    data = pv.data_load("data/pharmvar_dataset.json")
    result = pv.search_star(data, "ABC*2")
    assert result == "Un_available"


def test_pipeline_return_correct_output():
    data = pv.data_load("data/pharmvar_dataset.json")
    allele = pv.search_star(data, "CYP2C19*5")
    filtered = pv.filter(
        allele,
        "alleleName",
        "geneSymbol",
        "pvId",
        "function",
        "hgvs",
        "variants",
        "url",
        "references",
    )
    variants = pv.variant_filtered(filtered)
    payload = json.loads(pv.validator_connector(variants))

    assert len(filtered) == 8
    assert isinstance(variants, list)
    assert len(payload) > 0