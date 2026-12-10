"""Find the star allele record shown on the search page.

The view only calls find_allele(). To move from demo data to real data, change
how find_allele() builds its record; the view does not need to change.

Record fields the template uses today:
    gene, allele, variant, function, phenotype, evidence

These are a starting set taken from the demo data, not the final list of
fields to display. Real data (PharmVar, VariantValidator, ClinPGX) will add
more, for example several defining variants or drug information. Adding a
field should only need a change to the data source and the template, not to
the lookup or view logic.
"""

import re

from pgx_search_app.services.star_allele_demo_data import DEMO_ALLELES

# Demo only: accepts "*2", "*17A" or "CYP2C19 *2", case insensitive.
ALLELE_PATTERN = re.compile(r"(?:CYP2C19\s*)?(\*\d+[A-Za-z]?)", re.IGNORECASE)

EMPTY_QUERY_MESSAGE = "Enter a CYP2C19 star allele to search."
INVALID_QUERY_MESSAGE = "Enter an allele such as *2 or CYP2C19 *17."


def parse_allele_query(query):
    """Return the star allele from the search text (e.g. "*2"), or None."""
    match = ALLELE_PATTERN.fullmatch(query.strip())
    return match.group(1) if match else None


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

    record = DEMO_ALLELES.get(allele.lower())
    if record is None:
        return None, f"No demo result found for CYP2C19 {allele}."
    return dict(record), ""
