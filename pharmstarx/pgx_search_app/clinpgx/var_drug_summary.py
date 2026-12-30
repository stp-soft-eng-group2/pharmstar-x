"""
Extracts the summaries of pharmacogenomic annotations for query star allele from
ClinPGX database. It uses summary annotation id to link all relevant information such as:
    - Gene
    - Drug
    - Level of evidence
    - Phenotype Category
    - Allele Matches:
        - Allele combinations
        - Drug
        - Function and metabolism.

Input = Star Allele

Output =  summary of annotation in dictinary format

"""

import csv
import logging
from .tsv_loader import load_tsv

logger = logging.getLogger(__name__)


def get_summary_annotation(star_allele):
    """
    Get summary annotations matching a star allele.

    Parameters
    ----------
    star_allele : str
        Star allele in normalized form, for example "CYP2C19*3".

    Returns
    -------
    list of dict
        Matching summary annotation records.

    Raises
    ------
    csv.Error
        If "summary_annotations.tsv" cannot be parsed.

    """
    try:
        # load list of dataset
        annotation_records = load_tsv("summary_annotations.tsv")
    except csv.Error:
        logger.error("Could not load summary_annotations.tsv")
        raise

        # empty list to load dict with relevant information
    summary_annotation_list = []

    # list record that can have more than one haplotype
    for record in annotation_records:
        # TSV values can contain comma-separated haplotypes, so compare each as a separate allele.
        haplotypes = [h.strip() for h in record["Variant/Haplotypes"].split(",")]

        # to get exact allele match
        if star_allele in haplotypes:
            # adds match record into list
            summary_annotation_list.append(
                {
                    "Gene": record["Gene"],
                    "Drug(s)": record["Drug(s)"],
                    "Level of Evidence": record["Level of Evidence"],
                    "Phenotype Category": record["Phenotype Category"],
                    "Variant/Haplotypes": record["Variant/Haplotypes"],
                    "Summary Annotation ID": record["Summary Annotation ID"],
                    # the disease or condition studied, e.g. "Epilepsy"
                    "Phenotype(s)": record.get("Phenotype(s)", ""),
                    "URL": record.get("URL", ""),
                    # this creates an empty list for star allele summary function
                    "Allele Matches": [],
                }
            )

    return summary_annotation_list


def get_allele_summary(summary_annotation_list, allele_star):
    """
    Attach allele summary text to matching annotation records.

    Parameters
    ----------
    summary_annotation_list : list of dict
        Summary annotation records that require allele summary text.
    allele_star : str
        Star allele comparison value, including the leading asterisk.

    Returns
    -------
    list of dict
        Annotation records that have at least one matching allele summary.

    Raises
    ------
    csv.Error
        If "summary_ann_alleles.tsv" cannot be parsed.

    """
    # got  Copilot AI to help solve issue of output of allele_summary
    #  into Allele Matches. if more than 1 summary annotation id
    summaries_by_id = {}

    for record in summary_annotation_list:
        annotation_id = record["Summary Annotation ID"].strip()
        summaries_by_id[annotation_id] = record

    try:
        # load list of dataset
        allele_summary_records = load_tsv("summary_ann_alleles.tsv")
    except csv.Error:
        logger.error("Could not load summary_ann_alleles.tsv")
        raise

    for record in allele_summary_records:
        annotation_id = record["Summary Annotation ID"].strip()
        genotype = record["Genotype/Allele"]

        # filter record if annotation id matches and allele star present in record
        if annotation_id in summaries_by_id and allele_star == genotype:
            # only include relevant info
            summaries_by_id[annotation_id]["Allele Matches"].append(
                {
                    "Genotype/Allele": record["Genotype/Allele"],
                    "Annotation Text": record["Annotation Text"],
                }
            )

    return [record for record in summary_annotation_list if record["Allele Matches"]]


def search_summary_annotations(star_allele):
    """
    Search and combine summary annotations for a star allele.

    Parameters
    ----------
    star_allele : str
        Star allele to search, for example "CYP2C19*3".

    Returns
    -------
    list of dict
        Matching summary annotation records with allele summary text.

    Raises
    ------
    ValueError
        If `star_allele` is not in a valid gene-star allele format.

    """
    logger.info("Starting search for summary annotation..")
    # remove whitespaces and normalises star allele capitalisation
    clean_allele = "".join(star_allele.split()).upper()

    # separates * to use as inout in get_allele_summary function
    gene, separator, star = clean_allele.partition("*")
    allele_star = separator + star

    if not separator or not gene.strip() or not star.strip() or "*" in star:
        raise ValueError("wrong allele format: GENE*ALLELE")

    summary_list = get_summary_annotation(clean_allele)
    if not summary_list:
        return []

    matches = get_allele_summary(summary_list, allele_star)
    if not matches:
        logger.warning("No summary allele annotation for: %s", star_allele)
        return []

    logger.info("Summary Annotations successfully obtained for %s", star_allele)
    return matches
