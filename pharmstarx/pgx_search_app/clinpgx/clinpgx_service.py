"""
Extract the summaries of pharmacogenomic annotations from ClinPGX database.

It uses input from PharmVar output and link different ClinPGX resources
- Drug-Variant-Chemical relationship
- Drug Label Annotation
- Summary Annotation
- Drug Guidelines
link relevant information into a single JSON output.

Input:
- Star Allele from PharmVar dataset output

Output:
A summary annotation for input variant and drug associated information such as:

    - Gene name
    - Haplotype/Variant
    - Drug/Chemical name
        - PGX level (glossary)(sorted)
        - Phenotype Category
        - Level of evidence (sorted descending)(glossary)
        - Summary of annotation
        - Guideline Link for CPIC and DPWG(pdf file link)

"""

from .gene_drug_relationship import get_relationship
from .drug_label import get_drug_label_information
from .var_drug_summary import search_summary_annotations
from .drug_guidelines import get_guidelines
import logging

import requests

logger = logging.getLogger(__name__)


def get_clinpgx_data(star_allele, include_guidelines=True):
    """
    Collect ClinPGX information for a star allele.

    Parameters
    ----------
    star_allele : str
        Star allele to search, for example "CYP2C19*3".
    include_guidelines : bool, optional
        Whether to include relationship and guideline API results. When false,
        guideline data are omitted and relationship/API calls are skipped.

    Returns
    -------
    dict
        ClinPGX summary data containing the star allele and variant summaries.

    Raises
    ------
    ValueError
        If star_allele is not in a valid gene-star allele format.

    """
    logger.info("Creating ClinPGX dictionary..")
    # creates the dictionary output format
    output = {
        "star_allele": star_allele,
        "variant_summary": [],
    }

    try:
        variant_summary_records = search_summary_annotations(star_allele)
    except ValueError:
        logger.exception("Invalid star allele: %s", star_allele)
        raise

    for record in variant_summary_records:
        logger.info("Obtaining drug variant info...")
        # Keep the API-facing summary separate from raw TSV field names.
        clean_summary = {
            "drug": record["Drug(s)"],
            "level_of_evidence": record["Level of Evidence"],
            "phenotype_category": record["Phenotype Category"],
            "phenotypes": record.get("Phenotype(s)", ""),
            "url": record.get("URL", ""),
            "summary_annotation": record["Allele Matches"],
            "drug_labels": [],
            "guidelines": [] if include_guidelines else None,
            # True when the guideline API could not be reached for this drug,
            # so "no guidelines" and "could not check" can be told apart.
            "guidelines_unavailable": False,
        }
        # combine variant summary and extract drug and gene record
        output["variant_summary"].append(clean_summary)

        gene_name = record["Gene"]
        drug_name = record["Drug(s)"]

        drug_label_record = get_drug_label_information(drug_name, gene_name)
        # combines drug label record using durg and gene record from variant summary
        for record in drug_label_record:
            logger.info("Obtaining drug label info...")
            clean_summary["drug_labels"].append(
                {
                    "source": record["Source"],
                    "PGX Level": record["Testing Level"],
                    "label_id": record.get("Drug Label ID", ""),
                    "name": record.get("Name", ""),
                    "dosing_info": bool(record.get("Has Dosing Info")),
                    "alternate_drug": bool(record.get("Has Alternate Drug")),
                    "other_guidance": bool(record.get("Has Other Prescribing Guidance")),
                }
            )
        if not include_guidelines:
            continue

        # combine guidelines through relationship records
        relationships = get_relationship(drug_name, gene_name)

        for relationship in relationships:
            try:
                guidelines_record = get_guidelines(
                    relationship["Chemical_id"], relationship["Gene_id"]
                )
            except requests.RequestException:
                # get_guidelines has already logged the error; carry on with
                # the other drugs rather than failing the whole search.
                clean_summary["guidelines_unavailable"] = True
                continue

            for record in guidelines_record:
                logger.info("Obtaining guideline info...")
                clean_summary["guidelines"].append(
                    {
                        "source": record["source"],
                        "title": record["guideline_title"],
                        "literature_link": record["literature_file"],
                    }
                )

    logger.info(
        "Successfully created ClinPGX dictionary for star allele %s",
        star_allele,
    )

    return output
