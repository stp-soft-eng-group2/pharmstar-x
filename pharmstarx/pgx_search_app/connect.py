"""Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output.

Notes
-----
Local JSON lookups fall back to the PharmVar REST API upon failure 
to find a star-allele locallyand expect PHARM_VAR_API_KEY in the 
environment when API access is needed. Variant Validator credentials
are also required in the environment to access services.
"""
import json
import logging

import pgx_search_app.pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.services.variant_validator import (
    VariantValidatorError,
    get_validated_variants,
)

logger = logging.getLogger(__name__)

# loads the pharmvar dataset into connect.py
pharmvar_data = pv.data_load("data/pharmvar_dataset.json")


def connect_outputs(allele):

    """Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output.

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
    #empty dict for information to be added to
    final_output = {}

    # variable containing the unfiltered pharm_var allele data
    allele_data = pv.search_star(pharmvar_data, allele)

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
    # adds filtered clinpgx_data to the final output
    final_output["ClinPGx info"] = get_clinpgx_data(allele)
    # makes a variable containing ordered json list of variant hgvs codes
    validator_vars = json.loads(pv.validator_connector(final_output["Variants"]))

    try:
        # tries to recieve validated variant data from variant validator API
        final_output["validated_variants"] = get_validated_variants(validator_vars)
    # if fails makes a variant validator exception
    except VariantValidatorError as err:
        # logs the exception in the error level
        logger.error("VariantValidator error for '%s': %s", allele, err, exc_info=True)
        # makes clear in the final output that variant validator is unavailable and why
        final_output["validated_variants"] = "Currently un-accessible"
        final_output["validator_error"] = str(err)
    
    # adds sources to the final output
    final_output["pharmvar_sources"] = filter[6:]

    logger.info("Completed pipeline outputs")

    return final_output