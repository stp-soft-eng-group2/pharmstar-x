import pytest

from pgx_search_app.services import star_allele_lookup as lookup
from pgx_search_app.services.star_allele_demo_data import DEMO_ALLELES


@pytest.mark.parametrize(
    "query, expected",
    [
        ("*2", "*2"),
        ("  *17  ", "*17"),
        ("CYP2C19 *2", "*2"),
        ("cyp2c19*17", "*17"),
        ("*17A", "*17A"),
        ("2", None),
        ("CYP2D6 *4", None),
        ("not an allele", None),
    ],
)
def test_parse_allele_query(query, expected):
    assert lookup.parse_allele_query(query) == expected


@pytest.mark.parametrize("query", ["", "   "])
def test_find_allele_asks_for_input_when_empty(query):
    assert lookup.find_allele(query) == (None, lookup.EMPTY_QUERY_MESSAGE)


def test_find_allele_explains_invalid_format():
    assert lookup.find_allele("not an allele") == (None, lookup.INVALID_QUERY_MESSAGE)


def test_find_allele_returns_record_and_no_message():
    record, message = lookup.find_allele("CYP2C19 *2")

    assert message == ""
    assert record == DEMO_ALLELES["*2"]


def test_find_allele_returns_a_copy_of_the_record():
    record, _ = lookup.find_allele("*2")
    record["function"] = "changed"

    assert DEMO_ALLELES["*2"]["function"] == "No function"


def test_find_allele_reports_unknown_allele_as_typed():
    assert lookup.find_allele("*99Z") == (None, "No demo result found for CYP2C19 *99Z.")


def test_records_have_the_fields_the_template_uses():
    # Minimum fields for the page; real data may add more but must keep these.
    required = {"gene", "allele", "variant", "function", "phenotype", "evidence"}

    for record in DEMO_ALLELES.values():
        assert required <= record.keys()
