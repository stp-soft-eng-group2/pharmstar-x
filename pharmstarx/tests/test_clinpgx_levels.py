import pytest

from pgx_search_app.services import clinpgx_levels as levels


@pytest.mark.parametrize(
    "level, group",
    [
        ("1A", "High"),
        ("1B", "High"),
        ("2A", "Moderate"),
        ("2B", "Moderate"),
        ("3", "Low"),
        ("4", "Unsupported"),
        ("", "Unknown"),
        ("5", "Unknown"),
    ],
)
def test_evidence_group(level, group):
    assert levels.evidence_group(level) == group


def test_evidence_rank_orders_strongest_first_and_unknown_last():
    shuffled = ["3", "", "1B", "4", "2A", "1A", "2B"]

    assert sorted(shuffled, key=levels.evidence_rank) == [
        "1A",
        "1B",
        "2A",
        "2B",
        "3",
        "4",
        "",
    ]


@pytest.mark.parametrize(
    "level, shown",
    [("Actionable PGx", "Actionable PGx"), ("", "Not stated"), ("  ", "Not stated")],
)
def test_pgx_level_shows_blank_as_not_stated(level, shown):
    assert levels.pgx_level(level) == shown


def test_pgx_level_rank_orders_strongest_first_and_unknown_last():
    shuffled = ["Not stated", "Informative PGx", "Testing Required", "Actionable PGx"]

    assert sorted(shuffled, key=levels.pgx_level_rank) == [
        "Testing Required",
        "Actionable PGx",
        "Informative PGx",
        "Not stated",
    ]


def test_every_pgx_level_has_a_description():
    for level in (*levels.PGX_LEVELS, levels.NO_PGX_LEVEL):
        assert levels.pgx_level_description(level)

    assert levels.pgx_level_description("Something new") == ""


def test_evidence_legend_groups_levels_strongest_first():
    assert levels.evidence_legend() == [
        {"group": "High", "levels": ["1A", "1B"]},
        {"group": "Moderate", "levels": ["2A", "2B"]},
        {"group": "Low", "levels": ["3"]},
        {"group": "Unsupported", "levels": ["4"]},
    ]


def test_pgx_legend_lists_every_level_then_not_stated():
    legend = levels.pgx_legend()

    assert [item["level"] for item in legend] == [*levels.PGX_LEVELS, "Not stated"]
    assert legend[0]["description"].startswith("Gene, protein or chromosomal testing")
