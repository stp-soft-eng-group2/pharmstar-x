# Pharmstarx

## Description
Pharmstarx is a pharmagenomics starallele search tool. It is a web-based application
to help clinical scientist and researchers to query a star-allele and obtain
relevant star-allele variant information and pharmacogenomics information.

This tool only requires an input of a star-allele format such as "CYP2C19*2"
This tool will output:
- 


Repository of application is available at https://github.com/stp-soft-eng-group2/pharmstar-x

## Features



Note:  Pharmstarx is a developing tool with future plans to improve its service. This first iteration
of the tool allows for standard star-allele formatting of "CYP2C19*1" and not "CYP2C19*1.004". We also
intend to add an internal database to _____________ . Developers who are interested in collaboration and
modify codebase can view detailed Pharmstarx documentation at ____

---

# Table of contents

## Prerequisites
## How to Install
## How to Use the app
## Technical info of project
## Development and Testing
## License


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

PharmStar X is a single-page app. The star allele search is the home page, at http://localhost:8000/ when running locally. CYP2C19 is the gene the tool must cover first, so the sample searches are CYP2C19 alleles, but any star allele in the PharmVar dataset can be searched (15 genes).

| Part | File |
|---|---|
| Page | `pgx_search_app/templates/pgx_search_app/star_allele_search.html`, with `_drug_annotation_table.html` and `_level_legend.html` |
| Styles | `pgx_search_app/static/pgx_search_app/style.css` |
| View | `pgx_search_app/views.py` (`star_allele_search`) |
| Lookup | `pgx_search_app/services/star_allele_lookup.py` (`find_allele`) |
| ClinPGx level wording | `pgx_search_app/services/clinpgx_levels.py` |
| Cache warm-up | `pgx_search_app/management/commands/warm_clinpgx_cache.py` |

The view only calls `find_allele(query)`, which returns `(record, message)`: one flat record per allele, or a message saying why there is none. The module docstring in `star_allele_lookup.py` lists every field. A new field only needs changes there and in the template, not in the view.

### What a search shows and where it comes from

| Section | Fields | Source |
|---|---|---|
| Allele | gene, HGNC ID, star allele, function, PharmVar evidence, activity score, allele type (core or sub-allele), haplotype HGVS, link to PharmVar | Local PharmVar dataset; HGNC ID from VariantValidator |
| Defining variants | PharmVar HGVS and build, GRCh38 HGVS, MANE Select transcript HGVS (linked to NCBI), impact, gnomAD frequency | PharmVar; GRCh38 and transcript from VariantValidator |
| Drug annotations | drug, ClinPGx level of evidence, phenotype category and phenotypes, annotation text, link to ClinPGx | ClinPGx summary annotations (TSV files in `pgx_search_app/clinpgx/clinpgx_data/`) |
| Per drug | drug labels (source, PGx level, dosing, alternative drug and other guidance flags) and CPIC/DPWG guidelines | ClinPGx drug labels TSV; guidelines from the ClinPGx API |

Annotations at Levels 1A to 2B are shown first; Levels 3, 4 and unknown are collapsed under a "lower-evidence annotations" heading. A legend explains the evidence levels and PGx levels, and the badges have tooltips.

### How searches stay fast

Each source is slow the first time, so the page relies on caches (the persistent cache in `.cache/django`, see [VariantValidator service](#variantvalidator-service)):

- **PharmVar and ClinPGx files** are read once per process. The first search after starting the server takes about 2 to 3 seconds; later ones well under a second.
- **ClinPGx guidelines** come from the ClinPGx API, one request per drug, and are cached for 7 days (`CLINPGX_GUIDELINE_CACHE_TTL`). The first search for an allele with many drugs can take 10 to 20 seconds. If the API does not respond, the drug shows "Some guidelines could not be checked".
- **VariantValidator** takes 5 to 40 seconds per uncached variant, so the page **never calls it**: it only reads cached results. Variants not yet validated show "Not checked yet", and the HGNC ID shows "-" until one variant of the allele is validated. A variant outside the transcript, such as the CYP2C19*17 promoter variant, shows its GRCh38 position and "Outside the transcript"; one VariantValidator could not interpret shows "VariantValidator returned a warning" (hover for the reason).

Warm the caches after deploying or clearing them:

```bash
cd pharmstarx

# ClinPGx guidelines for the sample alleles
python manage.py warm_clinpgx_cache

# Also validate their defining variants with VariantValidator
python manage.py warm_clinpgx_cache --variants

# Named alleles, or every core allele (831; slow the first time)
python manage.py warm_clinpgx_cache CYP2C19*3 CYP2D6*10 --variants
python manage.py warm_clinpgx_cache --all-core
```

Sub-alleles can have many variants (CYP2D6*4.001 has 37), so `--all-core --variants` runs for hours. It can be stopped and run again: what is already cached is not fetched again.

### Known limitations

- **DPYD cannot be searched.** PharmVar names its 468 DPYD alleles by rsID (e.g. `rs3918290`), not `GENE*N`, and the search box only accepts star alleles.
- **Legacy names are not recognised.** Names such as `CYP2D6*2A` or `DPYD*2A` are not PharmVar allele names, so they are rejected as invalid input.
- **ClinPGx annotates core alleles.** A sub-allele such as `CYP2D6*4.001` usually has no drug annotations; the page suggests searching the core allele.
- **The local PharmVar file is a snapshot.** Newer alleles are only found with the [PharmVar live search](#pharmvar-live-search) switched on.
- **gnomAD frequency** is PharmVar's copy: one overall figure, with no population breakdown or gnomAD version.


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

Both functions send each description with the build of its chromosome accession (for example `NC_000010.10` is GRCh37, `NC_000010.11` is GRCh38; see `genome_build_for` in `variant_summary.py`) and return the GRCh38 locus and the MANE Select transcript. Sending a GRCh37 accession as GRCh38 makes VariantValidator reject variants outside a transcript. The record's `flag` is VariantValidator's result type: `gene_variant`, `intergenic` or `warning`.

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

`validate_variants` prints the full API response as JSON. It uses the same cache as the views when given the same build as `genome_build_for` (GRCh37 for `NC_0000NN` GRCh37 accessions, otherwise GRCh38).

```bash
cd pharmstarx

# One variant
python manage.py validate_variants --variant "NC_000017.10:g.48275363C>A" --genome-build GRCh37

# Several variants from a JSON list of {"description": ..., "genome_build": ...}
python manage.py validate_variants --input variants.json
```

To warm the cache with every HGVS genomic (NC_) description in the PharmVar dataset (about 3,800), write them to a file and pass it to the command. Do not commit the file.

```bash
python -c "import json; from pgx_search_app.services.variant_summary import genome_build_for; d=json.load(open('pgx_search_app/data/pharmvar_dataset.json')); descriptions=sorted({v['hgvs'] for a in d for v in (a.get('variants') or []) if (v.get('hgvs') or '').startswith('NC_')}); json.dump([{'description': c, 'genome_build': genome_build_for(c)} for c in descriptions], open('pharmvar_hgvs_genomic.json', 'w'), indent=2)"
python manage.py validate_variants --input pharmvar_hgvs_genomic.json > /dev/null
```

For the variants of particular alleles, `warm_clinpgx_cache --variants` (see [How searches stay fast](#how-searches-stay-fast)) is simpler.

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

## Next: store the data in Django models

The page reads the source files directly: `pharmvar_parser.data_load()` reads the 49 MB PharmVar JSON and `load_tsv()` reads the ClinPGx TSVs, including the 31 MB `relationships.tsv`. Both are cached in memory per process, and the gene-drug relationships are indexed, so searches are fast once the server has started.

The data is relational, though. It holds 15 genes, 831 core alleles, 3,044 alleles in all and 9,155 unique variants, with about 141,000 links between alleles and variants, because many variants are shared. Loading it once into Django models in the existing SQLite database (`db.sqlite3`) would turn each search into a few indexed queries, document the schema in migrations, let Django admin browse the data, and give VariantValidator results a permanent home instead of the cache.

**Proposed schema** (to agree as a team before building):

| Model | Key fields | Notes |
|---|---|---|
| `Gene` | `symbol` (unique), `hgnc_id` | e.g. `CYP2C19`, `HGNC:2621` |
| `StarAllele` | `gene` → Gene, `allele_name` (unique, e.g. `CYP2C19*2.001`), `core_allele` (indexed), `pv_id` (unique), `allele_type`, `function`, `evidence_level`, `activity_score`, `hgvs`, `url`, `raw` (JSONField) | One row per PharmVar allele |
| `Variant` | `hgvs` (unique), `reference_collections`, `rs_id`, `impact`, `gnomad_frequency`, `url`; VariantValidator columns (nullable): `hgvs_genomic_grch38`, `hgvs_transcript_variant`, `transcript_url`, `valid`, `warnings`, `validated_at` | Shared between alleles |
| `StarAllele.variants` | ManyToMany → Variant | The ~141,000 links |
| `DrugAnnotation` | `gene` → Gene, `allele_name` (indexed text), `drug`, `level_of_evidence`, `phenotype_category`, `phenotypes`, `annotation_text`, `url`, `raw` | From ClinPGx summary annotations. The allele is text, because not every ClinPGx allele is in PharmVar. |
| `DrugLabel` | `gene` → Gene, `drug`, `label_id`, `source`, `name`, `pgx_level`, `dosing_info`, `alternate_drug`, `other_guidance` | Joined to annotations on gene and drug |
| `Guideline` | `gene` → Gene, `drug`, `source`, `title`, `url`, `fetched_at` | CPIC/DPWG from the ClinPGx API; joined on gene and drug |
| `DataImport` | `source` (PharmVar, ClinPGx), `source_version`, `imported_at`, row counts | Shows which data release is loaded |

Design notes:
- **Only model what is searched, joined or displayed.** Keep each full PharmVar and ClinPGx record in a `raw` JSONField, so a new display field can be read from `raw` before it earns its own column.
- **The database is generated, not hand-edited.** Fill it with re-runnable management commands (`import_pharmvar`, `import_clinpgx`) that replace one source's data inside a transaction and record a `DataImport` row. `db.sqlite3` is git-ignored, so Docker must run `migrate` and the imports at build time or on start.
- **`find_allele` keeps its shape.** It would query the models instead of the files and return the same record, so the view, template and most tests stay as they are.

### Steps

1. **Models:** add the models above to `pgx_search_app/models.py`, run `makemigrations`, register them in `admin.py`.
2. **Import:** write `import_pharmvar` and `import_clinpgx`, reusing `pharmvar_parser` and the ClinPGx modules, tested against small fixture files.
3. **VariantValidator:** a command (e.g. `warm_clinpgx_cache --variants --save`) that stores results on `Variant`, so validation is a one-off rather than relying on the 30-day cache.
4. **Lookup:** change `find_allele` to read the models, with `select_related`/`prefetch_related` to avoid one query per row. Tests that use the PharmVar and ClinPGx fakes move to model rows (`@pytest.mark.django_db`).
5. **Before going live:** run the imports and the VariantValidator warm-up.

## Guide on using the application
