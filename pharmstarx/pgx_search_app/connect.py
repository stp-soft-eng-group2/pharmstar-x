import json
import logging
from functools import cache

import pgx_search_app.pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.services.variant_validator import (
    VariantValidatorError,
    get_validated_variants,
)

logger = logging.getLogger(__name__)

PHARMVAR_DATASET_PATH = "data/pharmvar_dataset.json"


@cache
def get_pharmvar_data():
    """Load the PharmVar dataset on first use and keep it for the process.

    Loading takes about a second and 200+ MB, so it is not done at import
    time. Callers must not modify the returned list.
    """
    return pv.data_load(PHARMVAR_DATASET_PATH)


def connect_outputs(allele):

    """Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output."""

    final_output = {}

    allele_data = pv.search_star(get_pharmvar_data(), allele)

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

    final_output["Allele Metadata"] = filter[0:5] 

    final_output["Variants"] = pv.variant_filtered(filter)

    final_output["ClinPGx info"] = get_clinpgx_data(allele)

    validator_vars = json.loads(pv.validator_connector(final_output["Variants"]))

    try:

        final_output["validated_variants"] = get_validated_variants(validator_vars)

    except VariantValidatorError as err:

        logger.error("VariantValidator error for '%s': %s", allele, err, exc_info=True)
        final_output["validated_variants"] = "Currently un-accessible"
        final_output["validator_error"] = str(err)
    

    final_output["pharmvar_sources"] = filter[6:]

    logger.info("Completed pipeline outputs")

    return final_output
