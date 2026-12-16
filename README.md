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

## User interface

PharmStar X is a single-page app. The star allele search is the home page, at http://localhost:8000/ when running locally. There is one template and one stylesheet.

| Part | File |
|---|---|
| Page | `pgx_search_app/templates/pgx_search_app/star_allele_search.html` |
| Styles | `pgx_search_app/static/pgx_search_app/style.css` |
| View | `pgx_search_app/views.py` (`star_allele_search`) |
| Lookup | `pgx_search_app/services/star_allele_lookup.py` (`find_allele`) |
| Demo data | `pgx_search_app/services/star_allele_demo_data.py` |

The page currently shows **demo data** for CYP2C19 `*1`, `*2` and `*17` only. The view only calls `find_allele(query)`, which returns `(record, message)`. Moving to real data means changing what `find_allele` returns; the view and page layout stay the same. See [TODO: replace demo data with real data](#todo-replace-demo-data-with-real-data).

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

## PharmVar live search

Searches use the local PharmVar dataset (`pgx_search_app/data/pharmvar_dataset.json`). An allele added to PharmVar after that file was downloaded is only found if the live PharmVar search is switched on. It is off by default.

When it is on and an allele is not in the local file, the app downloads every allele from the PharmVar API. The first such search can take up to a minute. The download is cached for a day, so later searches for any missing allele are instant. If PharmVar fails, it is not tried again for 5 minutes, so searches do not each wait for a timeout.

The search page says which case applies: live search switched off, live search not working, or not found locally or live.

Put these in `pharmstarx/.env`:

| Variable | Default | Purpose |
|---|---|---|
| `PHARMVAR_API_FALLBACK` | `false` | `true` to search PharmVar live for alleles missing from the local file |
| `PHARM_VAR_API_KEY` | none | PharmVar API key; live search stays off without it |
| `PHARMVAR_API_CONNECT_TIMEOUT` | `5` | Seconds to wait for a connection |
| `PHARMVAR_API_READ_TIMEOUT` | `60` | Seconds to wait for the download |
| `PHARMVAR_API_CACHE_TTL` | `86400` (1 day) | How long the download is kept |
| `PHARMVAR_API_RETRY_AFTER` | `300` (5 minutes) | How long to wait after a failure before asking PharmVar again |

## TODO: replace demo data with real data

> **The current fields are a starting set, not the final design.** The demo record has six fields because that was enough to build the page. Real data will add more (several defining variants, transcript HGVS, drug information, guideline links), and the page will grow to show them. Adding a field should only need changes to the data source and the template, **not** to the lookup or view logic. Keep the six existing fields so current tests and layout keep working.

### Where each field will come from

| Field | Demo value | Real source (proposed) |
|---|---|---|
| `gene` | `CYP2C19` | PharmVar `geneSymbol` |
| `allele` | `*2` | PharmVar `coreAllele` / `alleleName` (e.g. `CYP2C9*49`, `CYP2C9*49.001`) |
| `variant` | one HGVS string | PharmVar `variants[].hgvs`, enriched by `get_validated_variants()` (transcript HGVS, GRCh38 HGVS, HGNC ID). Will become a list. |
| `function` | `No function` | PharmVar `function` |
| `phenotype` | example text | To decide. PharmVar has no phenotype per allele, only an `activityScore` for some genes; ClinPGX gives a `phenotype_category` per drug. |
| `evidence` | `Illustrative content` | PharmVar `evidenceLevel`, and ClinPGX `level_of_evidence` per drug |
| *(new)* drugs | none | `get_clinpgx_data("CYP2C19*2")`: drug, level of evidence, phenotype category, summary, drug labels, guidelines |

### Store the data in Django models (SQLite)

At the moment every lookup re-reads the source files:
- `pharmvar_parser.data_load()` reads the 49 MB PharmVar JSON.
- `load_tsv()` reads the ClinPGX TSVs, including the 31 MB `relationships.tsv`.

The data is also relational. It holds 15 genes, 722 core alleles, 3,044 sub-alleles and 9,155 unique variants, with about 141,000 links between alleles and variants, because many variants are shared. Loading it once into Django models in the existing SQLite database (`db.sqlite3`) turns each search into a few indexed queries. The migrations then document the schema, and Django admin can be used to browse the data.

**Proposed schema** (to agree as a team before building):

| Model | Key fields | Notes |
|---|---|---|
| `Gene` | `symbol` (unique), `hgnc_id` | e.g. `CYP2C19` |
| `StarAllele` | `gene` → Gene, `core_allele` (indexed, e.g. `CYP2C19*2`), `allele_name` (unique, e.g. `CYP2C19*2.001`), `pv_id` (unique), `function`, `evidence_level`, `activity_score`, `url`, `raw` (JSONField) | One row per PharmVar sub-allele; search by `core_allele` |
| `Variant` | `hgvs` (unique), `reference_sequence`, `rs_id`, `impact`; VariantValidator columns (nullable): `hgvs_transcript_variant`, `hgvs_genomic_grch38`, `mane_select`, `validated_at` | Shared between alleles |
| `StarAllele.variants` | ManyToMany → Variant | The ~141,000 links |
| `DrugAnnotation` | `gene` → Gene, `core_allele` (indexed text), `drug`, `level_of_evidence`, `phenotype_category`, `summary`, `raw` | From ClinPGX summary annotations. The allele is stored as text, because not every ClinPGX allele is in PharmVar. |
| `DrugLabel` | `gene` → Gene, `drug`, `source`, `pgx_level` | Joined to annotations on gene + drug |
| `Guideline` | `gene` → Gene, `drug`, `source`, `title`, `link` | CPIC/DPWG; joined on gene + drug |
| `DataImport` | `source` (PharmVar / ClinPGX), `source_version`, `imported_at`, row counts | Shows which data release is loaded |

Design notes:
- **Only model what is searched, joined or displayed.** Keep each full source record in a `raw` JSONField (SQLite supports it). A new display field can then be read from `raw` before it earns its own column, which fits the "fields will grow" note above.
- **The database is generated, not hand-edited.** Fill it with re-runnable management commands (`import_pharmvar`, `import_clinpgx`) that replace data for a source inside one transaction and record a `DataImport` row. `db.sqlite3` is already git-ignored. Docker must run `migrate` and the import commands at build time or on start.
- **VariantValidator results can be saved on `Variant`.** A command such as `validate_variants --save` would fill those columns, so warm-up is a one-off rather than relying on the 30-day cache. The cache still serves live lookups.

### Steps

1. **Models and import:** add the models above to `pgx_search_app/models.py`, run `makemigrations`, and write the `import_pharmvar` and `import_clinpgx` management commands. Register the models in `admin.py`.
2. **Real lookup:** change `find_allele` in `services/star_allele_lookup.py` to query the models instead of `DEMO_ALLELES`.
   - Replace the CYP2C19-only `ALLELE_PATTERN` with one that accepts any gene, e.g. `CYP2D6*4`.
   - Match on `core_allele`, and decide how to show sub-alleles (`.001`, `.002`).
   - Use `prefetch_related` for variants and drug data to avoid one query per row.
   - Remove the fixed `CYP2C19` prefix in the search box.
3. **Variants:** show the VariantValidator columns saved on `Variant`. Where they are empty, fall back to `get_validated_variants()` (see [VariantValidator service](#variantvalidator-service)). Where that returns `None` (API unavailable or not cached), show the PharmVar HGVS only.
4. **Drugs:** read `DrugAnnotation`, `DrugLabel` and `Guideline` for the gene and core allele. The ClinPGX modules (`get_clinpgx_data()` and its helpers) become the import code rather than being called on each search.
5. **Page:** extend `star_allele_search.html` and `style.css` for the new fields: a list of variants and a drugs table with guideline links. Keep the existing six rows.
6. **Remove demo wording:** the `DEMO DATA` tag, `MOCK RECORD`, the sample-allele buttons, "This demo includes…", the footer note and "Illustrative content only…". Then delete `services/star_allele_demo_data.py`.
7. **Tests:**
   - Test the import commands against small PharmVar/ClinPGX fixture files.
   - Replace the demo data in `tests/test_views.py` and `tests/test_star_allele_lookup.py` with model rows created in the tests (these need `@pytest.mark.django_db`), and mock `get_validated_variants`.
   - The test that checks each record has the template's fields should list any new required fields.
8. **Before going live:** run the imports, then fill the VariantValidator columns or warm the cache (see [cache warm-up](#management-command-and-cache-warm-up)), so searches do not wait on the API.

## Guide on using the application
