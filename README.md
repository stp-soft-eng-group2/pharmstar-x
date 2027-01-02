# Pharmstarx

## Description
PharmStar-X is a web-based pharmacogenomics star-allele search tool
designed to help clinical scientists and researchers retrieve relevant
star-allele variant information and pharmacogenomic annotations.

The application allows users to search using a standard star-allele
format, such as CYP2C19*2, and presents information from pharmacogenomic
resources, including PharmVar and ClinPGx.

The tool provides:

- Star-allele information: Gene, allele function, allele type
and haplotype information.
- Defining variants: Variant information, including genomic coordinates,
HGVS nomenclature, predicted impact and population allele frequencies.
- Drug annotations: Relevant drug associations, pharmacogenomic evidence
levels and links to available clinical guidelines.


Repository of application is available at https://github.com/stp-soft-eng-group2/pharmstar-x

## Features

- **Simple star-allele search**: Search for pharmacogenomic star alleles using standard
notation, such as CYP2C19*2.

- **Star-allele annotations**: Retrieve allele function, allele type, PharmVar evidence
and haplotype information.

- **Defining variant information**: View defining variants with GRCh38 genomic coordinates,
HGVS nomenclature, MANE transcript annotations, predicted variant impact and gnomAD
allele frequencies.

- **Pharmacogenomic drug annotations**: Explore drug-related annotations, evidence levels and
associated diseases or phenotypes from ClinPGx.

- **Clinical guideline references**: Access links to relevant pharmacogenomic guidelines and
drug labels, where available.

- **External resource links**: Navigate directly to supporting records and annotations from
resources such as PharmVar and ClinPGx.


## Current limitation and future development

Note: Pharmstarx is a developing tool with plans for future improvements. This first iteration
primarily supports searches for CYP2C19 star alleles using standard formatting
(e.g., CYP2C19*1 rather than CYP2C19*1.004). We also intend to introduce an internal database
to improve search efficiency and reduce reliance on external data sources.

Developers interested in contributing to or modifying the codebase can refer to the 
detailed Pharmstarx documentation at [documentation link].

---

# Table of contents

## Prerequisites
## How to Install
## How to Use the app
## Technical info of project
## Development and Testing
## License

# Installation

## Prerequisites

Before running the application, ensure the following software is installed:
- Git
- Docker Desktop
- Conda
- OS; Windows 10+, macOS 12+, or Ubuntu 20.04+
- Variant Validator account
- PharmVar API token

**You also need to update the .env.example file**


There are two ways to install the application
- Installation with Conda : requires Conda installed
- Installation with Docker : requires Docker installed


Installation guide can be found here:
- user installation
- developer installation


## Running the application

It is best interest to run the test first before running the application.
This ensures the app is working correctly.

There is an initialisation step when you first install the app. This step is called
cache-warming  to prepopulate its local database-backed cache with pharmacogenomic 
data, helping reduce repeated requests to external data sources and improve search performance.

This only need to be done once every 30 days. Other circumstances where initialisation
need to be run again is if there is a change in folder/location of the app. This step
can take some time.

The app can now run properly. The application will be available at:

http://localhost:8000

Full testing, intialising and running guide is available in the Installation manuals


### How to use the application





---
# Anything below here seems like it should belong in detailed documentation in the Mkdocs. I have transferred some of it into dev_installation.md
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
