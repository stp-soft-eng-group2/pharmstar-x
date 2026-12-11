import json
import logging

from pgx_search_app import pharmvar_parser as pv
from pgx_search_app.clinpgx.clinpgx_service import get_clinpgx_data
from pgx_search_app.services.variant_validator import (  # update path to your validator module
    VariantValidatorError,
    get_validated_variants,
)

logger = logging.getLogger(__name__)


pharmvar_data = pv.data_load("data/pharmvar_dataset.json")


def connect_outputs(allele):

    """Connect PharmVar, ClinPGx, and VariantValidator outputs into final_output."""

    final_output = {}

    allele_data = pv.search_star(pharmvar_data, allele)

    final_output["pharmvar"] = pv.filter(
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

    final_output["variants"] = pv.variant_filtered(final_output["pharmvar"])

    final_output["clinpgx"] = get_clinpgx_data(allele)

    validator_vars = json.loads(pv.validator_connector(final_output["variants"]))

    try:

        validated_variants = get_validated_variants(validator_vars)
        final_output["validated_variants"] = validated_variants

    except VariantValidatorError as err:

        logger.error("VariantValidator error for '%s': %s", allele, err, exc_info=True)
        final_output["validated_variants"] = "Currently un-accessible"
        final_output["validator_error"] = str(err)
    
    logger.info("Completed pipeline outputs")

    return final_output