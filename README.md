# pharmstar-x
Pharmacogenomics Star Allele Search Tool for Clinical Scientist


## Prerequisites

Before running the application,ensure the following software is installed:
- Git
- Docker Desktop

Verify installation on your terminal:

```bash
git --version docker --version
```
#provide link to installation



To run the application as developer

pip install -e .


## Installation with Conda 

This project uses a fully controlled and reproducible Conda environment
Please install and initialise miniconda if you do not already have it in your computer/laptop.
Link to download: https://www.anaconda.com/download


### 1. Create the Conda environment
May require additional steps to accept term and conditions, follow terminal prompt

```bash
conda env create -f environment.yml
```

### 2. Activate the environment

```bash
conda activate pharmstarx
```

### 3. Install the project

```bash
pip install .
```

### Run tests

From the repository root, install the project and run the test suite from the Django project directory:

```bash
cd pharmstarx
python -m pip install -e .
python -m pytest
```

Pytest runs the root-level `tests/` suite and enforces at least 81% coverage of application source code.

### Exit Application

```bash
Ctrl + C 
```
### Deactivate Conda Environment

```bash
conda deactivate
```



## Running with Docker 

Alternatively, this project can be run using Docker Image. This method packages the application and its dependencies into a container,
without the need to create a controlled environement or install Python. After building and starting the container, the application can be accessed through a web browser at the provided local URL. Please follow the steps below accordingly.


### Build application Docker

From the repository root, on your command prompt terminal, run the code below to build the docker:

change into pharmstarx folder:

```bash
cd pharmstarx
```
then run:

```bash
docker build -t pharmstarx .
```

### Run application

To run the application with Docker, from the repository root:


```bash
docker run -p 8000:8000 pharmstarx
```

A successful startup will display the following on your terminal:
" Watching for file changes with StatReloader"

The application will be available at:

http://localhost:8000


### Run Tests

Run the following tests to ensure the application is running correctly:

```bash
docker run pharmstarx python -m pytest
```

Running tests ensure the application is running correctly. If you get any error, follow these steps. If not, please drop us an email at _____


### Exiting application

To exit application with Docker, on your teminal:

```bash
Ctrl + C 
```

## VariantValidator service

`pgx_search_app/services/variant_validator.py` validates HGVS genomic descriptions on RefSeq chromosome (NC_) references, such as `NC_000017.10:g.48275363C>A` from PharmVar, through the Shaipup-hosted [VariantValidator](https://variantvalidator.org) API. The full API response is cached, so each variant is only sent to the API once.

### Configuration

Put these in `pharmstarx/.env` (next to `manage.py`). Only the credentials are required.

| Setting | Default | Purpose |
|---|---|---|
| `VARIANT_VALIDATOR_EMAIL` | none | Shaipup account email |
| `VARIANT_VALIDATOR_PASSWORD` | none | Shaipup account password |
| `DJANGO_CACHE_DIR` | `pharmstarx/.cache/django` | Where the persistent cache is stored |
| `VARIANT_VALIDATOR_CACHE_TTL` | `2592000` (30 days) | How long a validated variant is kept |
| `VARIANT_VALIDATOR_MISSING_CACHE_TTL` | `600` (10 minutes) | How long an empty result is kept before asking again |
| `VARIANT_VALIDATOR_AUTH_CACHE_TTL` | `518400` (6 days) | How long login tokens are kept |
| `VARIANT_VALIDATOR_CONNECT_TIMEOUT` | `5` | Seconds to wait for a connection |
| `VARIANT_VALIDATOR_READ_TIMEOUT` | `45` | Seconds to wait for a response |
| `VARIANT_VALIDATOR_MAX_RETRIES` | `1` | Extra attempts after a timeout, connection error or HTTP 429/502/503/504 |
| `VARIANT_VALIDATOR_RETRY_BACKOFF` | `2` | Seconds before the first retry; doubles for each further retry |

The cache uses [diskcache](https://grantjenks.com/docs/diskcache/), so it is shared by the development server, workers and management commands on the same machine. Do not put `DJANGO_CACHE_DIR` on a network drive.

### Using it in a view

Both functions validate against GRCh38 and return the MANE Select transcript.

```python
from pgx_search_app.services.variant_validator import (
    VariantValidatorError,
    get_validated_variant,
    get_validated_variants,
)

# One variant
try:
    record = get_validated_variant("NC_000017.10:g.48275363C>A")
except VariantValidatorError:
    record = None  # API unavailable: show "validation unavailable"

# Several variants, e.g. to enrich PharmVar results: {hgvs_genomic: record or None}
records = get_validated_variants(["NC_000017.10:g.48275363C>A", "NC_000001.10:g.97544543G>A"])
```

`get_validated_variant` raises `VariantValidatorError` if the API cannot be reached after retries, and `ValueError` for an empty description.

Each record is a flat dictionary:

```python
{
    "submitted_variant": "NC_000017.10:g.48275363C>A",
    "selected_assembly": "GRCh38",
    "hgvs_transcript_variant": "NM_000088.4:c.589G>T",
    "hgvs_genomic_grch38": "NC_000017.11:g.50198002C>A",
    "hgnc_id": "HGNC:2197",
    "mane_select": True,
    "transcript_description": "Homo sapiens collagen type I alpha 1 chain (COL1A1), mRNA",
    "transcript_url": "https://www.ncbi.nlm.nih.gov/nuccore/NM_000088.4",
    "protein_url": "https://www.ncbi.nlm.nih.gov/nuccore/NP_000079.2",
    "valid": True,
    "warnings": [],
}
```

`valid` is `False` when VariantValidator could not map the variant to a transcript. The reason is in `warnings`, and fields it did not return are `None`.

### Management command and cache warm-up

`validate_variants` prints the full API response as JSON. It uses the same cache as the views, so running it with `--genome-build GRCh38` warms the cache for them.

```bash
cd pharmstarx

# One variant
python manage.py validate_variants --variant "NC_000017.10:g.48275363C>A" --genome-build GRCh38

# Several variants from a JSON list of {"description": ..., "genome_build": ...}
python manage.py validate_variants --input variants.json
```

To warm the cache with every HGVS genomic (NC_) description in the PharmVar dataset (about 3,800), write them to a file and pass it to the command. Do not commit the file.

```bash
python -c "import json; d=json.load(open('pgx_search_app/data/pharmvar_dataset.json')); descriptions=sorted({v['hgvs'] for a in d for v in (a.get('variants') or []) if (v.get('hgvs') or '').startswith('NC_')}); json.dump([{'description': c, 'genome_build': 'GRCh38'} for c in descriptions], open('pharmvar_hgvs_genomic.json', 'w'), indent=2)"
python manage.py validate_variants --input pharmvar_hgvs_genomic.json > /dev/null
```

An uncached variant can take up to 30 seconds, so a full warm-up runs for many hours. The command stops at the first error, but everything validated before it stays cached, so running it again carries on where it stopped.

To clear the cache (results and login tokens):

```bash
python manage.py shell -c "from django.core.cache import cache; cache.clear()"
```

## Guide on using the application
