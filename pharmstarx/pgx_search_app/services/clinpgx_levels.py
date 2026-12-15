"""ClinPGx evidence levels and drug label PGx levels, with their meanings.

Each summary annotation has a level of evidence from 1A to 4. ClinPGx groups
them as High (1A, 1B), Moderate (2A, 2B), Low (3) and Unsupported (4).
Each drug label has a PGx level, from Testing Required to Criteria Not Met.

The descriptions are ClinPGx's definitions for the results page and are shown 
with a link to ClinPGx.
"""

# Where the definitions come from, linked from the legend on the page.
# TODO: point these at the exact ClinPGx pages for each legend.
CLINPGX_URL = "https://www.clinpgx.org/"
EVIDENCE_LEVELS_URL = CLINPGX_URL
PGX_LEVELS_URL = CLINPGX_URL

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

EVIDENCE_INTRO = (
    "Informed by the ClinPGx annotation scoring systems for summary annotations "
    "and for variant annotations."
)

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

PGX_LEVEL_DESCRIPTIONS = {
    "Testing Required": (
        "Gene, protein or chromosomal testing, including genetic testing, functional "
        "protein assays, cytogenetic studies, etc., should be conducted on the gene or "
        "gene product mentioned in the annotation before using this drug."
    ),
    "Testing Recommended": (
        "Gene, protein or chromosomal testing, including genetic testing, functional "
        "protein assays, cytogenetic studies, etc., is recommended to be carried out on "
        "the gene or gene product mentioned in the annotation before using this drug."
    ),
    "Actionable PGx": (
        "Dose adjustment, contraindication or alternate drug recommendation, or other "
        "guidance for patients with a particular genotype or metabolizer phenotype, if "
        "known. However, the label does not require or recommend genotype or phenotype "
        "testing before using the drug."
    ),
    "Informative PGx": (
        "Gene/protein/variant/phenotype which may affect drug metabolism or "
        "concentration, rate of side effects (e.g. carvedilol), or general risk to the "
        "patient (e.g. avatrombopag), with no further guidance as to what to do in this "
        "situation. A clinician may find this information actionable (e.g. by avoiding "
        "the drug in that patient population) but no action is provided on the drug label."
    ),
    "No Clinical PGx": (
        "Genes/proteins/variants or metabolizer phenotypes do not affect a drug's "
        "efficacy, dosage, metabolism or toxicity. Or, the label states that particular "
        "variants or phenotypes affect a drug's efficacy, dosage, metabolism or toxicity, "
        "but this effect is not \"clinically significant\"."
    ),
    "Criteria Not Met": "Does not meet the criteria for other PGx Levels.",
    NO_PGX_LEVEL: "ClinPGx gives no PGx level for this label.",
}

LABEL_URL = "https://www.clinpgx.org/labelAnnotation/{label_id}"


def evidence_group(level):
    """Return the group for a level ("1A" gives "High"), or "Unknown"."""
    return EVIDENCE_GROUPS.get(level, UNKNOWN_GROUP)


def pgx_level(level):
    """The label's PGx level as shown, with a blank level as "Not stated"."""
    return level.strip() or NO_PGX_LEVEL


def pgx_level_description(level):
    """What a PGx level means, or "" for a level we do not know."""
    return PGX_LEVEL_DESCRIPTIONS.get(level, "")


def evidence_legend():
    """Evidence groups for the legend, strongest first.

    Returns [{"group": "High", "levels": ["1A", "1B"]}, ...].
    """
    groups = {}
    for level, group in EVIDENCE_GROUPS.items():
        groups.setdefault(group, []).append(level)
    return [{"group": group, "levels": levels} for group, levels in groups.items()]


def pgx_legend():
    """PGx levels for the legend, strongest first, ending with "Not stated".

    Returns [{"level": "Testing Required", "description": "..."}, ...].
    """
    return [
        {"level": level, "description": PGX_LEVEL_DESCRIPTIONS[level]}
        for level in (*PGX_LEVELS, NO_PGX_LEVEL)
    ]


def pgx_level_rank(level):
    """Sort key for drug labels: strongest PGx level first, unknown last."""
    return PGX_LEVELS.index(level) if level in PGX_LEVELS else len(PGX_LEVELS)


def evidence_rank(level):
    """Sort key: 0 for 1A, rising as evidence gets weaker; unknown levels last."""
    levels = list(EVIDENCE_GROUPS)
    return levels.index(level) if level in EVIDENCE_GROUPS else len(levels)
