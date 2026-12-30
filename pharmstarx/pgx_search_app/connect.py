"""
Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output.

Notes
-----
Alleles missing from the local JSON dataset are searched in the PharmVar
REST API only when PHARMVAR_API_FALLBACK is true and PHARM_VAR_API_KEY is
set (see pharmvar_parser.search_pharmvar_api). VariantValidator credentials
are required in the environment to validate variants.

"""

import json
import logging
from functools import cache

import pgx_search_app.pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.services.variant_validator import get_validated_variants

logger = logging.getLogger(__name__)

PHARMVAR_DATASET_PATH = "data/pharmvar_dataset.json"


@cache
def get_pharmvar_data():
    """
    Load the PharmVar dataset on first use and keep it for the process.

    Returns
    -------
    list of dict
        The PharmVar alleles from data_load(). Callers must not modify it.

    Notes
    -----
    Loading takes about a second and 200+ MB, so it is not done at import
    time.

    """
    return pv.data_load(PHARMVAR_DATASET_PATH)


def connect_outputs(allele):
    """
    Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output.

    An allele not found in PharmVar returns every section as "Un_available"
    without calling ClinPGx or VariantValidator. In "validated_variants", a
    variant VariantValidator could not check maps to None.

    Parameters
    ----------
    allele : object
        The star allele being searched for.

    Returns
    -------
    final_output : dict
        Dictionary containing the final_output entries for allele metadata,
        variants, ClinPGx info, variant validator info, and references.

    """
    # empty dict for information to be added to
    final_output = {}

    allele_data = pv.search_star(get_pharmvar_data(), allele)

    if allele_data == "Un_available":
        logger.warning("Allele '%s' not found; skipping ClinPGx and VariantValidator", allele)
        return {
            "Allele Metadata": "Un_available",
            "Variants": "Un_available",
            "ClinPGx info": "Un_available",
            "validated_variants": {},
            "pharmvar_sources": "Un_available",
        }

    # filters allele data for information of interest
    filter = pv.filter(
        allele_data,
        "alleleName",
        "geneSymbol",
        "pvId",
        "function",
        "hgvs",
        "variants",
        "url",
        "references",
    )
    # adds the general pharm_var allele data to final output
    final_output["Allele Metadata"] = filter[0:5]
    # adds filtered pharm_var variant information to final output
    final_output["Variants"] = pv.variant_filtered(filter)

    try:
        final_output["ClinPGx info"] = get_clinpgx_data(allele)
    except ValueError:
        # get_clinpgx_data has already logged the invalid allele name.
        final_output["ClinPGx info"] = "Un_available"

    validator_vars = json.loads(pv.validator_connector(final_output["Variants"]))

    # get_validated_variants handles API failures itself (None per variant),
    # but rejects empty descriptions, so drop any variant with no HGVS.
    validator_vars = [hgvs for hgvs in validator_vars if hgvs and hgvs.strip()]
    final_output["validated_variants"] = get_validated_variants(validator_vars)

    final_output["pharmvar_sources"] = filter[6:]

    logger.info("Completed pipeline outputs")

    return final_output
