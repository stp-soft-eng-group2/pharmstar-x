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
