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

## Guide on using the application