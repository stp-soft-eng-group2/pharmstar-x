"""
Fetches relationship between gene and drug.

input: gene and drug name and,

output: the relevant IDs and type of evidence.

The drug/chemical ID is used to find guideline information and link.
"""

import logging
import csv
from .tsv_loader import load_tsv

logger = logging.getLogger(__name__)

# The last records list indexed and its index; see _relationship_index.
_index_cache = {"records": None, "index": {}}


def _relationship_index(relationship_records):
    """
    Group relationship records by lowercase gene and drug names.

    Parameters
    ----------
    relationship_records : list of dict
        Records loaded from "relationships.tsv".

    Returns
    -------
    dict
        Records grouped by the normalized "(gene, drug)" tuple.

    Notes
    -----
    The index is rebuilt only when the supplied record list changes.

    """
    if _index_cache["records"] is not relationship_records:
        index = {}
        for record in relationship_records:
            # normalise TSV names remove capitalization and surrounding spaces
            key = (
                record["Entity1_name"].strip().lower(),
                record["Entity2_name"].strip().lower(),
            )
            index.setdefault(key, []).append(record)
        _index_cache["records"] = relationship_records
        _index_cache["index"] = index
    return _index_cache["index"]


def get_relationship(drug_name, gene_name):
    """
    Get guideline relationship records for a drug and gene.

    Parameters
    ----------
    drug_name : str
        Drug or chemical name.
    gene_name : str
        Gene name.

    Returns
    -------
    list of dict
        Guideline relationships containing gene and chemical identifiers.

    Raises
    ------
    csv.Error
        If "relationships.tsv" cannot be parsed.

    """
    logger.info("Obtaining relationship records of gene and chemical to get guideline records..")
    try:
        # opens the csv file and puts it into a dict to search using python
        relationship_records = load_tsv("relationships.tsv")
    except csv.Error:
        logger.error("Could not load relationships.tsv")
        raise

    if not relationship_records:
        logger.warning("relationships.tsv contains no records")
        return []

    relationship_list = []
    # look up the records for this gene and drug, and add each one to the list
    matches = _relationship_index(relationship_records).get(
        (gene_name.lower(), drug_name.lower()), []
    )
    for record in matches:
        relationship_list.append(
            {
                "Gene_id": record["Entity1_id"],
                "Gene_name": record["Entity1_name"],
                "Chemical_id": record["Entity2_id"],
                "Chemical_name": record["Entity2_name"],
                "Evidence": record["Evidence"],
            }
        )
    # filters evidence record for guideline only
    guideline_list = []
    for record in relationship_list:
        if "Guideline".lower() in record["Evidence"].lower():
            guideline_list.append(record)

    logger.info("Successfully created list of gene and chemical IDs needed to obtain guidelines")
    return guideline_list
