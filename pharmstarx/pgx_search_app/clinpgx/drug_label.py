"""
Extract the drug label annotations for query star allele from
ClinPGX database.

It uses inputs of chemical name and gene name.
It outputs a summary of:
                'PharmGKB ID': record['PharmGKB ID'],
                'Name': record['Name'],
                'Source': record['Source'],
                'Testing Level': record['Testing Level'],
                'Chemicals': record['Chemicals'],
                'Genes': record['Genes'],
                'Variants/Haplotypes': record['Variants/Haplotypes']
"""

import csv
import logging
from .tsv_loader import load_tsv

logger = logging.getLogger(__name__)


def get_drug_label_information(drug_name, gene_name):
    """
    Et drug label annotations for a drug and gene.

    Parameters
    ----------
    drug_name : str
        Drug or chemical name.
    gene_name : str
        Gene name.

    Returns
    -------
    list of dict
        Matching drug label records with testing and prescribing guidance fields.

    Raises
    ------
    csv.Error
        If "drugLabels.tsv" cannot be parsed.

    """
    logger.info("Obtaining drug label info from drugLabels.tsv..")
    try:
        # opens the csv file and puts it into a dict to search using python
        drug_label_records = load_tsv("drugLabels.tsv")
    except csv.Error:
        logger.error("Could not load summary_annotations.tsv")
        raise

    drug_label_list = []

    # search through the dictionary for search input. if true, adds result into the list
    for record in drug_label_records:
        if (
            drug_name.lower() in record["Chemicals"].strip().lower()
            and gene_name.lower() in record["Genes"].lower()
        ):
            drug_label_list.append(
                {
                    "Drug Label ID": record["PharmGKB ID"],
                    "Name": record["Name"],
                    "Source": record["Source"],
                    "Testing Level": record["Testing Level"],
                    "Chemicals": record["Chemicals"],
                    "Genes": record["Genes"],
                    "Variants/Haplotypes": record["Variants/Haplotypes"],
                    # each is the flag name when set, e.g. "Dosing Info", else ""
                    "Has Dosing Info": record.get("Has Dosing Info", ""),
                    "Has Alternate Drug": record.get("Has Alternate Drug", ""),
                    "Has Other Prescribing Guidance": record.get(
                        "Has Other Prescribing Guidance", ""
                    ),
                }
            )

    logger.info("Successfully created druglabel records list")

    return drug_label_list
