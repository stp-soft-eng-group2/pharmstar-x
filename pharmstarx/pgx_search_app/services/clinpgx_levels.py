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


def evidence_group(level):
    """Return the group for a level ("1A" gives "High"), or "Unknown"."""
    return EVIDENCE_GROUPS.get(level, UNKNOWN_GROUP)


def evidence_rank(level):
    """Sort key: 0 for 1A, rising as evidence gets weaker; unknown levels last."""
    levels = list(EVIDENCE_GROUPS)
    return levels.index(level) if level in EVIDENCE_GROUPS else len(levels)
