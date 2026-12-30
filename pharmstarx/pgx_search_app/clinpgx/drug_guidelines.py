"""
Use ClinPGX guidelineAnnotation API to extract guideline pdf file related
to the drug and the gene.

Input: chemical/drug ID and Gene ID obtained from
var_drug_relationship.py
and outputs:
        'guideline_id'
        'name'
        'literature'
        'source'
        'relatedChemicals'
        'relatedGenes'.

"""

import requests
import logging

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

GUIDELINE_CACHE_KEY = "clinpgx:guidelines:{chemical_id}:{gene_id}"


def get_guidelines(chemical_id, gene_id):
    """
    Retrieve CPIC and DPWG guidelines for a chemical-gene pair.

    Parameters
    ----------
    chemical_id : str
        ClinPGX chemical or drug accession identifier.
    gene_id : str
        ClinPGX gene accession identifier.

    Returns
    -------
    list of dict
        Guideline records or an empty list when no CPIC or DPWG guideline matches.

    Raises
    ------
    requests.RequestException
        If a guideline API request fails or returns an unsuccessful HTTP status.

    Notes
    -----
    Results, including empty results, are cached for
    "settings.CLINPGX_GUIDELINE_CACHE_TTL" seconds. Failed requests are not
    cached.

    """
    cache_key = GUIDELINE_CACHE_KEY.format(chemical_id=chemical_id, gene_id=gene_id)
    cached = cache.get(cache_key)
    if cached is not None:
        # Include empty cached lists so a known "no guideline" result is reused too
        logger.info("Using cached guidelines for %s and %s", chemical_id, gene_id)
        return cached

    logger.info("calling ClinPGX API request for guideline info...")
    guideline_list = []

    url = "https://api.clinpgx.org/v1/data/guidelineAnnotation"

    sources = ["cpic", "dpwg"]

    # loops through each source
    for source in sources:
        params = {
            "source": source,
            "relatedChemicals.accessionId": chemical_id,
            "relatedGenes.accessionId": gene_id,
            "view": "base",
        }

        headers = {"accept": "*/*"}

        try:
            response = requests.get(url=url, params=params, headers=headers, timeout=30)
            # this logs info level if no match response from a source
            # but wont raise error and stop process
            if response.status_code == 404:
                logger.info(
                    "No %s guidelines match chemical %s and gene %s",
                    source.upper(),
                    chemical_id,
                    gene_id,
                )
                continue

            response.raise_for_status()

            data = response.json()

        # this raises except for other errors than 404
        except requests.RequestException:
            logger.exception(
                "ClinPGx guideline request failed for: %s and %s", chemical_id, gene_id
            )
            raise

        # had Copilot Fusion AI fix an error if file returns empty url,
        # added a loop, if not return[]
        for record in data["data"]:
            literature_file = next(
                (
                    literature.get("_sameAs")
                    for literature in (record.get("literature") or [])
                    if literature.get("_sameAs")
                ),
                None,
            )
            guideline_list.append(
                {
                    "source": source,
                    "guideline_id": record["id"],
                    "guideline_title": record["name"],
                    "literature_file": literature_file,
                    "related_drug": record["relatedChemicals"],
                    "related_gene": record["relatedGenes"],
                }
            )

    if guideline_list:
        logger.info("API request successfully obtained guideline records")
    else:
        # logs as error if no source provided guideline, return []
        logger.warning(
            "No CPIC or DPWG guidelines found for chemical %s and gene %s",
            chemical_id,
            gene_id,
        )

    cache.set(cache_key, guideline_list, settings.CLINPGX_GUIDELINE_CACHE_TTL)
    return guideline_list
