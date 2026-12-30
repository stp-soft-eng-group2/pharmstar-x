# Developing and Running Pharmstarx

## Introduction

This installation guide is for developers who want to change, test, and
contribute to the Pharmstarx PGX search app on their own device. It follows
the same setup as the user installation, with extra steps for editable
development, testing, Django commands, Docker, and documentation.

Once installation is complete, you can run Pharmstarx locally at
http://localhost:8000

This guide covers:

- Installation using a Conda environment on your terminal
- Installation and running using Docker
- Editing the source code, running tests, and using Django development tools

For the technical guide of the application, please refer to the link-tech
manual. For the user guide of the application, please refer to the link-user
manual.

## Before you begin

### Installation types and system requirements

For Windows users, it is recommended to install and run the app using Docker.
For macOS and Linux users, both installation methods are acceptable.

To install and run this application, ensure your system meets the following
minimum requirements (these details are available in your Settings):

- OS: Windows 10+, macOS 12+, or Ubuntu 20.04+
- Hardware: 4 GB RAM (8 GB recommended), 1-2 GB free disk space
- Network: Internet connection required for API access

### Additional software download

Several other applications are needed to develop and run the Pharmstarx PGX
search app. Please ensure that these software packages are installed before
going into the installation steps:

- Git: This is needed to clone the app repository into your local device.
  Follow instructions from
  https://github.com/git-guides/install-git

- If you are installing and running using Docker, please follow the Docker
  Desktop installation guide:
  https://docs.docker.com/desktop/

- If you are installing and running using Conda, please follow the Conda
  installation guide. Download Miniconda:
  https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html

The project uses Python 3.13. The included Conda environment installs Python
3.13.12 and pip 26.2.2.

### PharmVar and Variant Validator environment variables

As the application uses API calls to obtain information from PharmVar and
Variant Validator, the developer needs to have:

- PharmVar API token
- Variant Validator account (email and password)

These details are necessary for the application to run successfully. Please
add these details to the `.env.example` file in the application project folder. The
instructions below explain where to add them.

#### How to get a PharmVar API token

- Create an account at https://www.pharmvar.org/login
- After successful login, go to account settings and generate an API key.
- Save the API key information in a secure location.

#### How to get Variant Validator access

- Register an account at
  https://products.terracipher.com/marketplace
- Ensure that you have tokens available.
- For this application, you will need your account email and password.

## Clone the application repository

Open your command-line terminal (Command Prompt, PowerShell, or Terminal).

Clone the repository:

```bash
git clone https://github.com/stp-soft-eng-group2/pharmstar-x.git
```

Navigate into the project directory:

```bash
cd pharmstar-x/pharmstarx
```

The remaining commands in this guide should be run from this directory, which
contains `manage.py`, `environment.yml`, `dockerfile`, and `pyproject.toml`.

If you plan to contribute changes, fork the repository on GitHub and clone
your fork instead. You can then configure the team repository as upstream:

```bash
git remote add upstream https://github.com/stp-soft-eng-group2/pharmstar-x.git
git remote -v
```

## Edit the `.env.example` file

Create a file named `.env` in the `pharmstarx` directory. This file is where
the application reads its API credentials and optional cache settings.

```dotenv
VARIANT_VALIDATOR_EMAIL=your_email@example.com
VARIANT_VALIDATOR_PASSWORD=your_password
PHARM_VAR_API_KEY=your_pharmvar_api_key
```

These values are not needed for every local test or for basic use of the
bundled PharmVar dataset. Variant Validator credentials are required when
validating variants. 

Never commit or share the `.env` file. The repository `.gitignore` excludes
it. Optional cache, timeout, and retry settings are described in the README
and in the user installation guide.

## Installation and running using Docker

Docker is a platform that lets developers run applications inside a
pre-built environment container that works the same on every machine. These
containers include the code, runtime, libraries, and database. Docker
provides a predictable setup and reduces the need to install Python directly
on your device.

Firstly, open your command-line terminal.
Ensure that Docker Desktop and Git are installed by running:

```bash
docker --version
```

and:

```bash
git --version
```

If the versions are shown, Docker and Git are installed on your device.

### Build the Docker container

A Dockerfile is needed to describe how the Docker container is built. This
application already has a Dockerfile, and it is located at `./dockerfile`.

Before building, ensure that the `.env` file is in the `pharmstarx`
directory.

To create the Docker container, run:

```bash
docker build -t pharmstarx .
```

### Run the application

To run the application with Docker:

```bash
docker run --rm --env-file .env -p 8000:8000 pharmstarx
```

For live source changes, mount the project directory into the container:

```bash
docker run --rm --env-file .env -p 8000:8000 -v "$PWD:/app" pharmstarx
```

On Windows PowerShell, use `${PWD}` for the source mount:

```powershell
docker run --rm --env-file .env -p 8000:8000 -v "${PWD}:/app" pharmstarx
```

A successful startup will display a message such as:

```text
Watching for file changes with StatReloader
```

The application will be available at:

http://localhost:8000

To stop the application, press `Ctrl+C`.

### Run testing

Run the test suite inside a disposable container:

```bash
docker run --rm --env-file .env -v "$PWD:/app" pharmstarx \
  python -m pytest
```

### Rebuilding the Docker image

If a new version of Pharmstarx is released or you change dependencies, you
may need to rebuild the Docker image.

First, stop the running application by pressing `Ctrl+C`. Then update the
repository:

```bash
cd ..
git pull
cd pharmstarx
```

Rebuild the image:

```bash
docker build -t pharmstarx .
```

Rebuilding the Docker image replaces the image associated with the
`pharmstarx` tag, but it does not automatically replace an existing
container. Stop and remove the old container before starting the updated one.

## Installation and running using Conda

A virtual environment is a separate workspace that contains the Python
version and packages needed to run an application. It helps prevent conflicts
with other applications that may require different versions of Python or
packages. Conda allows developers to create and manage environments that
contain the dependencies specific to this application.

Firstly, open your command-line terminal.
Ensure that Conda and Git are installed by running:

```bash
conda --version
```

and:

```bash
git --version
```

If the versions are shown, Conda and Git are installed on your device.

### Create the Conda environment

This step uses the `environment.yml` file to create a specific environment for
this application:

```bash
conda env create -f environment.yml
```

Activate the environment:

```bash
conda activate pharmstarx
```

You will see `(pharmstarx)` before your terminal prompt. Check the active
Python version:

```bash
python --version
```

If the environment already exists and needs to be recreated:

```bash
conda env remove -n pharmstarx
conda env create -f environment.yml
```

### Install the application

For normal use, install the app and its dependencies:

```bash
python -m pip install .
```

For development, install the package in editable mode so that source changes
are used immediately without reinstalling the package:

```bash
python -m pip install -e .
```

### Prepare the Django database

Apply migrations before the first run:

```bash
python manage.py migrate
```

Run Django's system check:

```bash
python manage.py check
```

### Run testing

It is good practice to run tests before and after making changes. Pytest runs
the root-level `tests/` suite and requires at least 81% coverage of application
source code.

Run the complete test suite:

```bash
python -m pytest
```

Run a specific test file while developing:

```bash
python -m pytest tests/test_views.py
```

Run a test with verbose output:

```bash
python -m pytest -v tests/test_star_allele_lookup.py
```

### Run the application

Start the Django development server:

```bash
python manage.py runserver
```

Django reloads the server when Python source files change. The application
will be available at:

http://localhost:8000

To stop the application, press `Ctrl+C`.

To deactivate the environment:

```bash
conda deactivate
```

## Django development commands

These commands are useful after changing models or working with application
data.

### Create and apply migrations

After changing Django models:

```bash
python manage.py makemigrations
python manage.py migrate
```

Review migration files before committing them. Do not edit migrations that
have already been released unless the team explicitly agrees to replace or
repair them.


### Warm development caches

Warm ClinPGx guideline cache entries for named alleles:

```bash
python manage.py warm_clinpgx_cache CYP2C19*3 CYP2D6*10
```

Include Variant Validator lookups for defining variants:

```bash
python manage.py warm_clinpgx_cache CYP2C19*3 CYP2D6*10 --variants
```

Clear the shared Django cache:

```bash
python manage.py shell -c "from django.core.cache import cache; cache.clear()"
```

## Documentation development

The documentation is built with MkDocs. Install MkDocs and the theme required
by `mkdocs.yml` if they are not already available:

```bash
python -m pip install mkdocs mkdocs-material
mkdocs serve
```

Open the local documentation address printed in the terminal. If Django is
already using port 8000, MkDocs will usually select another available port.

## Working with Git

Create a branch before making changes:

```bash
git switch -c feature/your-change
git --no-pager status
```

Before starting new work, update from the upstream repository:

```bash
git fetch upstream
git switch main
git merge upstream/main
git switch -
```

Before opening a pull request, run:

```bash
python manage.py check
python -m pytest
git --no-pager diff --check
```

Do not commit `.env`, caches, SQLite databases, coverage output, or locally
generated log files.

## Reinstalling application

If you experience issues with your installation or if a new version of
Pharmstarx is released, you can reinstall the application by removing the
existing repository and recreating its Conda environment.

Firstly, ensure that you uninstall the application and deactivate the existing
environment:

To uninstall the application:

```bash
python -m pip uninstall pharmstarx
```

To deactivate the environment:

```bash
conda deactivate
```

Then remove the existing environment:

```bash
conda env remove -n pharmstarx
```

This permanently removes the Conda environment and its installed packages.

Next, delete the existing repository. Locate the Pharmstarx folder using
File Explorer (Windows) or Finder (macOS), and delete the entire folder.

Warning: Deleting the repository permanently removes any locally stored files,
configurations, and uncommitted changes. Back up important files, including
your `.env` configuration, before proceeding. This does not remove data stored
outside the repository.

Finally, clone the repository again and follow the installation steps in this
guide.

## Troubleshooting

### Conda environment does not exist

Create it again:

```bash
conda env create -f environment.yml
```

If you changed `environment.yml`, remove and recreate the environment:

```bash
conda env remove -n pharmstarx
conda env create -f environment.yml
```

### Editable package is not found

Ensure that the environment is active and reinstall the source package:

```bash
conda activate pharmstarx
cd pharmstarx
python -m pip install -e .
```

### Django cannot find settings or manage.py

Run management commands from the Django project directory containing
`manage.py`:

```bash
cd pharmstarx
```

### External API calls fail

- Confirm the credential variable names and values in `.env`.
- Make sure `.env` is beside `manage.py`.
- Do not enable `PHARMVAR_API_FALLBACK` without a valid PharmVar API key.
- Check network access and the timeout settings in the project configuration.

### Docker reports that `.env` is missing

Create `.env` beside `manage.py`, or run the container with explicit
environment variables instead of `--env-file`.

### Port 8000 is already in use

Stop the existing server or run Django on another port:

```bash
python manage.py runserver 8001
```

For Docker, map host port 8001 to container port 8000:

```bash
docker run --rm --env-file .env -p 8001:8000 \
  -v "$PWD:/app" pharmstarx
```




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