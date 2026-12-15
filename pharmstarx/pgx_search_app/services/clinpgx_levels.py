"""ClinPGx evidence levels, in order from strongest to weakest.

Each summary annotation has a level of evidence from 1A to 4. ClinPGx groups
them as High (1A, 1B), Moderate (2A, 2B), Low (3) and Unsupported (4).
"""

EVIDENCE_GROUPS = {
    "1A": "High",
    "1B": "High",
    "2A": "Moderate",
    "2B": "Moderate",
    "3": "Low",
    "4": "Unsupported",
}

# Levels shown straight away; weaker ones are shown on request.
MAIN_EVIDENCE_LEVELS = {"1A", "1B", "2A", "2B"}

UNKNOWN_GROUP = "Unknown"

# Drug label PGx levels, from strongest to weakest. A blank level in the data
# is shown as NO_PGX_LEVEL until we know how ClinPGx means it to be read.
PGX_LEVELS = (
    "Testing Required",
    "Testing Recommended",
    "Actionable PGx",
    "Informative PGx",
    "No Clinical PGx",
    "Criteria Not Met",
)
NO_PGX_LEVEL = "Not stated"

LABEL_URL = "https://www.clinpgx.org/labelAnnotation/{label_id}"


def evidence_group(level):
    """Return the group for a level ("1A" gives "High"), or "Unknown"."""
    return EVIDENCE_GROUPS.get(level, UNKNOWN_GROUP)


def pgx_level(level):
    """The label's PGx level as shown, with a blank level as "Not stated"."""
    return level.strip() or NO_PGX_LEVEL


def pgx_level_rank(level):
    """Sort key for drug labels: strongest PGx level first, unknown last."""
    return PGX_LEVELS.index(level) if level in PGX_LEVELS else len(PGX_LEVELS)


def evidence_rank(level):
    """Sort key: 0 for 1A, rising as evidence gets weaker; unknown levels last."""
    levels = list(EVIDENCE_GROUPS)
    return levels.index(level) if level in EVIDENCE_GROUPS else len(levels)
