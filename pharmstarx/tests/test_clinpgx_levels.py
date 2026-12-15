import pytest

from pgx_search_app.services import clinpgx_levels as levels


@pytest.mark.parametrize(
    "level, group",
    [("1A", "High"), ("1B", "High"), ("2A", "Moderate"), ("2B", "Moderate"),
     ("3", "Low"), ("4", "Unsupported"), ("", "Unknown"), ("5", "Unknown")],
)
def test_evidence_group(level, group):
    assert levels.evidence_group(level) == group


def test_evidence_rank_orders_strongest_first_and_unknown_last():
    shuffled = ["3", "", "1B", "4", "2A", "1A", "2B"]

    assert sorted(shuffled, key=levels.evidence_rank) == ["1A", "1B", "2A", "2B", "3", "4", ""]


@pytest.mark.parametrize(
    "level, shown", [("Actionable PGx", "Actionable PGx"), ("", "Not stated"), ("  ", "Not stated")]
)
def test_pgx_level_shows_blank_as_not_stated(level, shown):
    assert levels.pgx_level(level) == shown


def test_pgx_level_rank_orders_strongest_first_and_unknown_last():
    shuffled = ["Not stated", "Informative PGx", "Testing Required", "Actionable PGx"]

    assert sorted(shuffled, key=levels.pgx_level_rank) == [
        "Testing Required", "Actionable PGx", "Informative PGx", "Not stated",
    ]
