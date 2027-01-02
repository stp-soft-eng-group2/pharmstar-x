import csv
import logging
from functools import cache
from pathlib import Path

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent / "clinpgx_data"


@cache
def load_tsv(filename):
    """
    Load a ClinPGX TSV file as dictionaries.

    Parameters
    ----------
    filename : str
        TSV filename relative to the ClinPGX data directory.

    Returns
    -------
    list of dict
        Parsed rows from the TSV file.

    Raises
    ------
    ValueError
        If the TSV file is empty.
    FileNotFoundError
        If "filename" does not exist in the ClinPGX data directory.

    Notes
    -----
    Each file is read once per process. The same list is returned on later
    calls, so callers must not modify the list or its rows. Use
    "load_tsv.cache_clear()" to read the file again.

    """
    logger.info("loading %s TSV file..", filename)
    with open(DATA_DIR / filename, encoding="utf-8") as f:
        # DictReader maps each TSV header to a key in every returned row.
        reader = csv.DictReader(f, delimiter="\t")
        records = list(reader)
        logger.info("%s records successfully parsed", filename)

    if not records:
        raise ValueError(f"TSV file is empty: {filename}")

    return records
