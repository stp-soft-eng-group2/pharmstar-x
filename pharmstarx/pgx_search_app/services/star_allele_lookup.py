"""Find the star allele record shown on the search page.

The view only calls find_allele(). It returns one flat record per allele, built
from the local PharmVar dataset; the view does not need to change when the data
source does (for example when the data moves into Django models).

Record fields the template uses today:
    gene, allele, allele_name, function, evidence, activity_score,
    allele_type, core_allele, hgvs, pharmvar_url, variants

Each entry in "variants" has: hgvs, rs_id, impact, reference, url.

These are a starting set, not the final list of fields to display. ClinPGx
drug information and VariantValidator results will add more. Adding a field
should only need a change here and in the template, not to the view.
"""

import re

from pgx_search_app import pharmvar_parser as pv
from pgx_search_app.connect import get_pharmvar_data

# Until any gene is supported: accepts "*2", "*17A" or "CYP2C19 *2",
# case insensitive.
GENE = "CYP2C19"
ALLELE_PATTERN = re.compile(r"(?:CYP2C19\s*)?(\*\d+[A-Za-z]?)", re.IGNORECASE)

EMPTY_QUERY_MESSAGE = "Enter a CYP2C19 star allele to search."
INVALID_QUERY_MESSAGE = "Enter an allele such as *2 or CYP2C19 *17."

# Field order expected by pharmvar_parser.variant_filtered, which reads
# "variants" at index 5 of the filtered list.
PHARMVAR_FIELDS = (
    "alleleName",
    "geneSymbol",
    "pvId",
    "function",
    "hgvs",
    "variants",
    "url",
    "references",
)

# PharmVar evidence level codes. Core alleles mostly have "0", with evidence
# given on their sub-alleles instead.
PHARMVAR_EVIDENCE_LEVELS = {
    "D": "Definitive",
    "M": "Moderate",
    "L": "Limited",
    "0": "Not assigned",
}

NOT_AVAILABLE = "Not available"


def parse_allele_query(query):
    """Return the star allele from the search text (e.g. "*2"), or None."""
    match = ALLELE_PATTERN.fullmatch(query.strip())
    return match.group(1) if match else None


def build_record(allele):
    """Turn a PharmVar allele dict into a flat record for the ui."""
    gene = allele["geneSymbol"]
    name = allele["alleleName"]
    evidence = allele.get("evidenceLevel")
    filtered = pv.filter(allele, *PHARMVAR_FIELDS)

    return {
        "gene": gene,
        "allele": name.removeprefix(gene),
        "allele_name": name,
        "function": (allele.get("function") or NOT_AVAILABLE).capitalize(),
        "evidence": PHARMVAR_EVIDENCE_LEVELS.get(evidence, evidence or NOT_AVAILABLE),
        "activity_score": allele.get("activityScore"),
        "allele_type": allele.get("alleleType") or NOT_AVAILABLE,
        "core_allele": allele.get("coreAllele"),
        "hgvs": allele.get("hgvs") or NOT_AVAILABLE,
        "pharmvar_url": allele.get("url"),
        "variants": [
            {
                "hgvs": variant["hgvs"],
                "rs_id": variant["rsId"],
                "impact": variant["impact"],
                "reference": ", ".join(variant["referenceCollections"] or []),
                "url": variant["url"],
            }
            for variant in pv.variant_filtered(filtered)
        ],
    }


def find_allele(query):
    """Look up the allele typed into the search box.

    Returns (record, message). Record is a dict of display fields (see the
    module docstring) or None; message explains why there is no record and is
    empty when one is found.
    """
    if not query.strip():
        return None, EMPTY_QUERY_MESSAGE

    allele = parse_allele_query(query)
    if allele is None:
        return None, INVALID_QUERY_MESSAGE

    found = pv.search_star(get_pharmvar_data(), f"{GENE}{allele}")
    if found == "Un_available":
        return None, f"No PharmVar record found for {GENE} {allele}."
    return build_record(found), ""
