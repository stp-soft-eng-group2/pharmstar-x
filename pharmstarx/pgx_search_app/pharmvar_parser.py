import json
from pathlib import Path
import requests
from django.conf import settings
from django.core.cache import cache

import logging

logger = logging.getLogger(__name__)

PHARMVAR_ALLELES_API_URL = (
    "https://www.pharmvar.org/api-service/alleles?exclude-sub-alleles=false"
    "&include-reference-variants=false&include-retired-alleles=true"
    "&include-retired-reference-sequences=true"
)

# The API download, keeping only alleles missing from the local dataset.
PHARMVAR_API_CACHE_KEY = "pharmvar:api:new_alleles"
# Set for a few minutes after the API fails, so searches do not each wait on it.
PHARMVAR_API_DOWN_KEY = "pharmvar:api:down"


class EmptyDatasetError(Exception):
    """Called when the dataset file is empty or contains no records."""


class RecordNotFoundError(Exception):
    """Called when no matching record is found from the gene query."""


def data_load(path_to_dataset):
    """
    Load the Pharmvar json database into memory.

    Outputs the data structure as the variable data
    """
    # defaults the path to start from the script's directory
    file_path = Path(__file__).parent.joinpath(path_to_dataset)
    logger.info("Loading PharmVar dataset from %s", file_path)
    try:
        # opens and reads the database
        with open(file_path, "r") as file:
            raw_content = file.read()
            if not raw_content.strip():
                logger.error("Dataset file is empty: %s", file_path)
                raise EmptyDatasetError(f"Dataset file is empty: {file_path}")
            # loads the data in json format
            data = json.loads(raw_content)
            if not data:
                logger.error("Dataset contains no records: %s", file_path)
                raise EmptyDatasetError(f"Dataset contains no records: {file_path}")
            logger.info("Loaded %d records from %s", len(data), file_path.name)
            return data
    except EmptyDatasetError:
        raise
    except FileNotFoundError:
        logger.error("Dataset file not found: %s", file_path, exc_info=True)
        raise
    except json.JSONDecodeError:
        logger.error("Invalid JSON in dataset file: %s", file_path, exc_info=True)
        raise


def search_star(data, inp):
    """
    Search the Pharmvar local json database and collates information.
    If the allele is not in the local database, the Pharmvar API can be searched
    instead (see search_pharmvar_api; off by default).

    Input parameter "data" is the loaded Pharmvar output of the data_load() function

    Input parameter "inp" is the star allele being searched for.

    The output is the allele found as a result of the search
    """
    n = 0  # sets the counter to 0

    # if the user inputs a a string, its made uppercase
    # otherwise it is made into a string and then made uppercase
    if type(inp) is str:
        inp = inp.upper()
    else:
        inp = str(inp).upper()

    logger.info("Searching for star allele: %s", inp)

    # iterates through the allele array to search alleles seperately as an object
    for object in data:
        # searches if the value corresponding to the alleleName key is equivalent to the input
        if object["alleleName"] == inp:
            # retrieves what was found and saves it to the variable user_dataset
            user_dataset = object
            logger.info("Found allele '%s' in local dataset", inp)
            # breaks the loop
            break
        else:
            # if the alleleName is not the same as the input, adds 1 to the counter
            n += 1
            continue  # continues the loop to the next allele in the array.
    # if n and the length of the allele array are equal, the input was not found in the array
    if n == len(data):
        logger.warning("Allele '%s' not found in local dataset", inp)
        user_dataset = search_pharmvar_api(inp, data)

    return user_dataset


def pharmvar_api_enabled():
    """True when the PharmVar API fallback is switched on and has an API key."""
    return bool(settings.PHARMVAR_API_FALLBACK and settings.PHARMVAR_API_KEY)


def pharmvar_api_down():
    """True for a few minutes after a PharmVar API request failed."""
    return bool(cache.get(PHARMVAR_API_DOWN_KEY))


def fetch_new_pharmvar_alleles(local_data=()):
    """
    Download every allele from the Pharmvar API and keeps those missing from the
    local dataset, as {alleleName: allele}.

    The download is large and slow, so the result is cached for
    settings.PHARMVAR_API_CACHE_TTL (a day by default): only the first search for
    a missing allele waits on Pharmvar. After a failed request nothing is fetched
    for settings.PHARMVAR_API_RETRY_AFTER seconds.

    Input parameter "local_data" is the loaded local dataset.

    The output is the dict, or None if the API failed now or recently.
    """
    new_alleles = cache.get(PHARMVAR_API_CACHE_KEY)
    if new_alleles is not None:
        return new_alleles
    if pharmvar_api_down():
        logger.info("PharmVar API failed recently; not trying again yet")
        return None

    logger.info("Downloading alleles from PharmVar API")
    try:
        response = requests.get(
            PHARMVAR_ALLELES_API_URL,
            headers={"Api-Key": settings.PHARMVAR_API_KEY},
            timeout=(
                settings.PHARMVAR_API_CONNECT_TIMEOUT,
                settings.PHARMVAR_API_READ_TIMEOUT,
            ),
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError):
        # ValueError covers a response body that is not valid JSON.
        logger.error("Error fetching alleles from PharmVar API", exc_info=True)
        cache.set(PHARMVAR_API_DOWN_KEY, True, timeout=settings.PHARMVAR_API_RETRY_AFTER)
        return None

    local_names = {allele["alleleName"] for allele in local_data}
    new_alleles = {
        allele["alleleName"]: allele for allele in data if allele["alleleName"] not in local_names
    }
    logger.info("PharmVar API has %d alleles not in the local dataset", len(new_alleles))
    cache.set(PHARMVAR_API_CACHE_KEY, new_alleles, timeout=settings.PHARMVAR_API_CACHE_TTL)
    return new_alleles


def search_pharmvar_api(inp, local_data=()):
    """
    Search the Pharmvar API for an allele that is not in the local dataset.

    Only runs when settings.PHARMVAR_API_FALLBACK is true and PHARM_VAR_API_KEY is
    set. Uses fetch_new_pharmvar_alleles, so the download is cached and any
    request error is logged rather than raised: a search never fails because
    Pharmvar is slow or down.

    Input parameter "inp" is the uppercased star allele being searched for.

    Input parameter "local_data" is the loaded local dataset.

    The output is the allele record, or "Un_available" if it is not found or the
    API cannot be used.
    """
    if not settings.PHARMVAR_API_FALLBACK:
        logger.info("PharmVar API fallback is off; '%s' is unavailable", inp)
        return "Un_available"

    if not settings.PHARMVAR_API_KEY:
        logger.warning("PHARM_VAR_API_KEY is not set; skipping PharmVar API for '%s'", inp)
        return "Un_available"

    new_alleles = fetch_new_pharmvar_alleles(local_data)
    if new_alleles is None:
        return "Un_available"

    if inp in new_alleles:
        logger.info("Found allele '%s' from PharmVar API", inp)
        return new_alleles[inp]

    logger.warning("No record found for allele '%s' in local dataset or PharmVar API", inp)
    return "Un_available"


def filter(dataset, *keys):
    """
    Filter allele data to the data the user is interested in
    including alleleName, geneSymbol, pvId, function, hgvs, variants,
    url, and references.

    The input parameters are user_dataset, *keys:

    dataset = The primary use is to provide this function with the
    allele retrieved from the Pharmvar json dataset. However, the function is dynamic
    and can work with any object from a json structured dataset.

    *keys = a comma seperated list of the keys from a json object that the user is
    interested in.

    The output is a filtered version of the allele information set in the form of a
    list of seperate dictionaries, each representing a field of interest
    """
    if dataset == "Un_available":
        logger.warning("Dataset is unavailable; skipping filter")
        filtered_data = "Un_available"
    else:
        # An empty list to input dictionary fields that the user is interested in
        filtered_data = []

        # iterates through each outer key in the allele information set
        for dataset_key in keys:
            # appends the information the user is interested in onto the filtered dictionary array
            filtered_data.append({dataset_key: dataset[dataset_key]})
        logger.info("Filtered dataset with keys: %s", ", ".join(keys))

    return filtered_data


def variant_filtered(filtered_data):
    """Collate filtered data of variant."""

    def var_help(key, dict_list, value):
        for each in dict_list:
            if value == each[key]:
                return True
            else:
                continue

        return False

    if filtered_data == "Un_available":
        logger.warning("Filtered data is unavailable; variant_filtered returning Un-available")
        interesting_var_info = "Un-available"
        return interesting_var_info

    else:
        raw_variants_list = filtered_data[5]["variants"]

        selected_variants_list = []
        temp_var = []
        worst_var = []

        for var_obj in raw_variants_list:
            if not var_help("variantId", selected_variants_list, var_obj["variantId"]):
                if (
                    "GRCh37" in var_obj["referenceCollections"]
                    or "GRCh38" in var_obj["referenceCollections"]
                ):
                    selected_variants_list.append(var_obj)
                elif var_help("variantId", temp_var, var_obj["variantId"]):
                    continue
                elif "NC" in var_obj["hgvs"] or var_obj["position"]:
                    temp_var.append(var_obj)
                elif var_help("variantId", worst_var, var_obj["variantId"]):
                    continue
                else:
                    worst_var.append(var_obj)
            else:
                continue

        for var in worst_var:
            if var_help("variantId", selected_variants_list, var["variantId"]) or var_help(
                "variantId", temp_var, var["variantId"]
            ):
                continue
            else:
                selected_variants_list.append(var)

        for var in temp_var:
            if var_help("variantId", selected_variants_list, var["variantId"]):
                continue
            else:
                selected_variants_list.append(var)

        interesting_var_info = []
        for var in selected_variants_list:
            variant = {}
            for var_data in [
                "hgvs",
                "variantId",
                "rsId",
                "position",
                "impact",
                "variantFrequency",
                "referenceCollections",
                "url",
            ]:
                variant[var_data] = var[var_data]

            interesting_var_info.append(variant)

        return interesting_var_info


def validator_connector(interesting_var_info):
    """Add info of star allele from VV."""
    if interesting_var_info == "Un-available":
        logger.warning("Variant info is unavailable; validator_connector returning Un-available")
        return interesting_var_info
    else:
        validator_search_vars = []

        for var in interesting_var_info:
            if "NC" in var["hgvs"]:
                validator_search_vars.append(var["hgvs"])
            elif "NC" in var["position"]:
                validator_search_vars.append(var["position"])
            else:
                validator_search_vars.append(var["hgvs"])

        return json.dumps(validator_search_vars)
