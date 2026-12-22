"""Load, search, filter, and format PharmVar allele and variant data.

Notes
-----
Local JSON lookups fall back to the PharmVar REST API upon failure 
to find a star-allele locallyand expect PHARM_VAR_API_KEY in the 
environment when API access is needed.
"""
import json
from pathlib import Path
import requests
from dotenv import load_dotenv
import os

import logging

# sets up the logger
logger = logging.getLogger(__name__)


class EmptyDatasetError(Exception):
    """Called when the dataset file is empty or contains no records."""


class RecordNotFoundError(Exception):
    """Called when no matching record is found from the gene query."""


def data_load(path_to_dataset):
    """Load the Pharmvar json database into memory.

    Parameters
    ----------
    path_to_dataset : str
        Path to the Pharmvar json dataset relative to the script directory.

    Returns
    -------
    data : object
        The data structure as the variable data.

    Raises
    ------
    EmptyDatasetError
        If the dataset file is empty or contains no records.
    FileNotFoundError
        If the dataset file is not found.
    json.JSONDecodeError
        If the dataset file contains invalid JSON.
    """
    
    # defaults the path to start from the script's directory
    file_path = Path(__file__).parent.joinpath(path_to_dataset)
    #logging the start of pharmvar data loading
    logger.info("Loading PharmVar dataset from %s", file_path)
    # tries to open the pharmvar dataset and fails ellegantly with clear reasoning.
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
    """Search the Pharmvar local json database and collate information.

    If the user cannot find their data in the local database, Pharmvar API is
    called.

    Parameters
    ----------
    data : list of dict
        The loaded Pharmvar output of the data_load() function.
    inp : object
        The star allele being searched for.

    Returns
    -------
    user_dataset : dict or str
        The allele found as a result of the search, or "Un_available" if
        no record is found.

    Raises
    ------
    requests.RequestException
        If fetching alleles from the PharmVar API fails.
    """
    n = 0 # sets the counter to 0
    
    # if the user inputs a a string, its made uppercase
    # otherwise it is made into a string and then made uppercase
    if type(inp) == str:
        inp = inp.upper()
    else:
        inp = str(inp).upper()

    logger.info("Searching for star allele: %s", inp)

    # iterates through the allele array to search alleles seperately as an object
    for object in data:
        # searches if the value corresponding to the alleleName key is equivilent to the input
        if object["alleleName"] == inp:
            # retrieves what was found and saves it to the variable user_dataset
            user_dataset = object
            logger.info("Found allele '%s' in local dataset", inp)
            # breaks the loop
            break
        else:
            # if the alleleName is not the same as the input, adds 1 to the counter
            n += 1
            continue # continues the loop to the next allele in the array.
    # if n and the length of the allele array are equal, the input was not found in the array 
    if n == len(data):
        logger.warning("Allele '%s' not found in local dataset; calling PharmVar API", inp)
        # loads the environment which contains the API key
        load_dotenv()
        #retrieves the API key
        api_key = os.environ.get("PHARM_VAR_API_KEY")
        # informs that the API was not successfully called
        if not api_key:
            logger.warning("PHARM_VAR_API_KEY environment variable is not set")
        
        headers = {"Api-Key": api_key}
        # tries to use the API key as a header for calling pharmvar
        try:
            response = requests.get(
                "https://www.pharmvar.org/api-service/alleles?exclude-sub-alleles=false&include-reference-variants=false&include-retired-alleles=true&include-retired-reference-sequences=true",
                headers=headers
            )
            #automatically raises an error if the status >400
            response.raise_for_status()
        except requests.RequestException:
            logger.error("Error fetching alleles from PharmVar API for '%s'", inp, exc_info=True)
            raise
        # if the API call succeeds without error, the data retrieved is saved as data instead.
        else:
            data = response.json()
        # starts at 0
        n = 0
        # searches if the value corresponding to the alleleName key is equivilent to the input
        for object in data:
            
            if object["alleleName"] == inp:
                # retrieves what was found and saves it to the variable user_dataset
                user_dataset = object
                logger.info("Found allele '%s' from PharmVar API", inp)
                break
            else:
                # if the alleleName is not the same as the input, adds 1 to the counter
                n += 1

        if n == len(data):
            logger.warning("No record found for allele '%s' in local dataset or PharmVar API", inp)
            user_dataset = "Un_available" # tells the user their input is unavailable

    return user_dataset

def filter(dataset, *keys):
    """Filter allele data to the data the user is interested in.

    Includes alleleName, geneSymbol, pvId, function, hgvs, variants,
    url, and references.

    Parameters
    ----------
    dataset : dict or str
        The primary use is to provide this function with the allele retrieved
        from the Pharmvar json dataset. However, the function is dynamic and
        can work with any object from a json structured dataset.
    *keys : str
        A comma seperated list of the keys from a json object that the user is
        interested in.

    Returns
    -------
    filtered_data : list of dict or str
        A filtered version of the allele information set in the form of a list
        of seperate dictionaries, each representing a field of interest.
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
    """Filter and deduplicate variant entries from filtered allele data.

    Parameters
    ----------
    filtered_data : list of dict or str
        Filtered allele data output from filter().

    Returns
    -------
    interesting_var_info : list of dict or str
        Selected variant dictionaries, or "Un-available" if
        filtered_data is unavailable.
    """

    def var_help(key, dict_list, value):
        """Helper function to help avoid double looping as each
           variant[key] in a raw variant list is compared to 
           each variant[key] in an extracted variant list.
        
        Parameters
        ----------
        key : str
            Contains the key to search for in extracted variant list
        dict_list : list of dict
            The extracted variant list
        value : str or int
            The value at variant[key] of the raw variant list
            in practice this is variantid which is an integer
            but the helper function could theoretically be used
            for other value types as-well

        Returns
        -------
        bool
            True if value matches any entry at dict_list[key], otherwise False.
        """
        # Loops through what was already found and test if they match at the key of intrest
        for each in dict_list:
            if value == each[key]:
                return True
            else:
                continue
        return False
    # informs the data is un-avaialble
    if filtered_data == "Un_available":
        logger.warning("Filtered data is unavailable; variant_filtered returning Un-available")
        interesting_var_info = "Un-available"
        return interesting_var_info

    else:
        # selects the variants from the filtered data
        raw_variants_list = filtered_data[5]["variants"]
        #three tiers of variants which will have unique variants to avoid duplication
        selected_variants_list = []
        temp_var = []
        worst_var = []

        for var_obj in raw_variants_list:
            # Uses the helper function to see if the variant id is already in top tier
            if var_help("variantId", selected_variants_list, var_obj["variantId"]) == False:
                #if the reference collections is grch37 or grch38 places variant in top tier
                if "GRCh37" in var_obj["referenceCollections"] or "GRCh38" in var_obj["referenceCollections"]:
                    selected_variants_list.append(var_obj)
                # if the variant id is in temp_var moves on to the next variant
                elif var_help("variantId", temp_var, var_obj["variantId"]):
                    continue
                # if "NC" code is present the unique variant is added to the secound tier
                elif "NC" in var_obj['hgvs'] or var_obj['position']:
                    temp_var.append(var_obj)
                # if all else fails, checks if in worst tier and if not appends the variant
                elif var_help("variantId", worst_var, var_obj["variantId"]):
                    continue
                else:
                    worst_var.append(var_obj)
            else:
                continue
        # for every variant in worst tier checks if equivilent is present in other tiers
        for var in worst_var:
            if var_help("variantId", selected_variants_list, var["variantId"]) or var_help("variantId", temp_var, var["variantId"]):
                continue
            else:
        # if not present in any other tier worst variant is added to the top tier
                selected_variants_list.append(var)
        # if a variant in secound tier is not in the first, the variant is added 
        for var in temp_var:
            if var_help("variantId", selected_variants_list, var["variantId"]):
                continue
            else:
                selected_variants_list.append(var)
        # filters unique variants in the first tier for information of interest
        interesting_var_info = []
        for var in selected_variants_list:
            # variable to contian the final variant information
            variant = {}
            #adds variant information of interest to the variant variable
            for var_data in [
                'hgvs', 'variantId', 'rsId', 'position', 'impact',
                'variantFrequency', 'referenceCollections', 'url'
            ]:
                variant[var_data] = var[var_data]
            # attaches relevent information for every unique variant to a final list
            interesting_var_info.append(variant)

        return interesting_var_info

def validator_connector(interesting_var_info):
    """Build a JSON-encoded list of variant identifiers for validation.

    Parameters
    ----------
    interesting_var_info : list of dict or str
        Variant dictionaries or an unavailable string

    Returns
    -------
    str
        JSON list of variant strings, or un-available if
        interesting_var_info is unavailable.
    """
    # returns un-available when a star allele is not found
    if interesting_var_info == "Un-available":
        logger.warning("Variant info is unavailable; validator_connector returning Un-available")
        return interesting_var_info
    else:
        #list to append hgvs codes into
        validator_search_vars = []
        # loops through each variant
        for var in interesting_var_info:
            #if NC codes present in hgvs or position they are added first
            if "NC" in var['hgvs']:
                validator_search_vars.append(var["hgvs"])
            elif "NC" in var["position"]:
                validator_search_vars.append(var["position"])
            # otherwise, the hgvs code whatever it is, is added 
            else:
                validator_search_vars.append(var["hgvs"])
        # returns the output in json format to be sent to variant validator
        return json.dumps(validator_search_vars)