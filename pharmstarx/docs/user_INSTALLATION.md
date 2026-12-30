# Installing and Running Pharmstarx

## Introduction

This installation guide walks through how to install the Pharmstarx PGX
search app on your device.
Once installation is complete, you are able to run Pharmstarx on the webserver
link that looks like http://localhost:8000

This guide covers:
- Installation using Conda environment on your terminal
- Installation and running using Docker

For technical guide of the application, please refer to the link-tech manual
For user guide of the application, please refer to the link-user manual

## Before you begin

### Installation types and System requirements

For Windows users, it is recommended to install and run the app using Docker
Installation.
For MacOS and Linux users, both installation methods are acceptable.

To install and run this application, ensure your system meets the following
minimum requirements (These details are available in your Settings):
- OS: Windows 10+, macOS 12+, or Ubuntu 20.04+
- Hardware: 4 GB RAM (8 GB recommended), 1–2 GB free disk space
- Network: Internet connection required for API access

### Additional software download 

Several other applications are needed to run the Pharmstarx PGX search app.
Please ensure that these softwares are installed before going into the
Installation steps:

- Git: This is needed to clone the app repository into your local device.
  Follow instructions from https://github.com/git-guides/install-git

- If you are installing and running using Docker: please follow the Docker
  Desktop installation guide https://docs.docker.com/desktop/

- If you are installing and running using Conda: please follow the Conda
  installation guide. Download Miniconda.
  https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html

### PharmVar and Variant Validator environment variables

As the application uses API calls to obtain information from PharmVar and
Variant Validator, user needs to have:
- PharmVar API token
- Variant Validator account (email and password)
These details are necessary for the application to run successfully. Please
note that you would need to add these details into the env file in the
application project folder (explained in the Installation Steps)

#### How to get PharmVar API token

- Create an account https://www.pharmvar.org/login

- Upon successful login, go to account settings and Generate API Key. Save the
  API key information.

#### How to get Variant Validator access

- Register an account with https://products.terracipher.com/marketplace

- Ensure that you have tokens available.

- For this application you would need your email and password



## Installation and running using Docker

Docker is a platform that lets users run applications inside a pre-built
environment container that works the same on every machine. These containers
or self-contained packages include everything the app needs: the code,
runtime, libraries, database. This allows for a simple and predictable
installation process for users. User only needs to install Docker desktop,
run a test code to check application is working correctly and a code to run
the application.

Firstly, open your command-line terminal
(Command Prompt, PowerShell, Terminal).
Ensure that you have Docker Desktop and Git installed  by running 

```bash 
docker --version
```

and

 ```bash
 git --version 
 ```
 
 on your terminal. If the version is shown, it means you have Docker and Git
 installed in your device.


Next, navigate into your documents folder through the terminal:

```bash
cd ~/Documents
```

This will allow ease of navigation through File explorer for later use.
Clone the application repository by running on your teminal:

```bash
git clone https://github.com/stp-soft-eng-group2/pharmstar-x.git
```

This will copy the application project files and folders into the Documents
folder in your local device. You can refer to the link-tech manual to see the
complete project structure of this application and locate the different files
and folders.

Navigate into the repo folder by running:

``` bash
cd pharmstar-x/pharmstarx
```

This will ensure that you are in the application directory when running the
app.

Before running the Docker installation, you need to make changes in the
.env.example file to add the environment variables for API access.

On your device, go into File explorer > Documents > Pharmstar-x > pharmstarx.
Open the .env.example file using a text editor such as Notepad (Windows),
TextEdit (macOS), or VS Code. Add the required API credentials, then save the
file as .env in the same directory. Add in your PharmVar token and your
ValiantValidator username and password. Save and rename file as ".env". You
can now return to your terminal tab.


For Docker installation, a dockerfile is needed to instruct the build of the
docker container. This application already has a dockerfile and it is located
in ./pharmstarx/dockerfile


To create the Docker container, run:

``` bash
docker build -t pharmstarx .
```

#### Run application

To run the application with Docker:

```bash
docker run --env-file .env -p 8000:8000 pharmstarx
```

A successful startup will display the following on your terminal:
" Watching for file changes with StatReloader"

The application will be available at:

http://localhost:8000


#### Run testing

```bash
docker run --rm --env-file .env pharmstarx python manage.py test
```


To use the application, please follow user guide link-usermanual


#### Exiting application

To exit application with Docker, on your terminal:

```bash
Ctrl + C 
```

### Rebuilding the Docker image

If a new version of PharmStar-X is released or changes are made to the
application, you may need to rebuild the Docker image to include the latest
changes.

Firstly, stop the running application by pressing Ctrl + C in the terminal.

Next, navigate to the main directory and pull the latest repo by running:

```bash
cd ..
```

```bash
git pull
```

Follow the Installation and running using Docker again. 

Note: Rebuilding the Docker image replaces the image associated with the
pharmstarx tag, but it does not automatically replace an existing container.
You need to stop the old container and start a new one. Recreating the
container could result in data loss.


## Installation and running using Conda 

A virtual environment is a separate workspace that contains the Python version
and packages needed to run an application. It helps prevent conflicts with
other applications that may require different versions of Python or packages.
Conda is a tool that allows users to create and manage these environments,
making it easier to install and run PharmStar-X with the required dependencies
specific to this application


Firstly, open your command-line terminal
(Command Prompt, PowerShell, Terminal).
Ensure that you have Conda and Git installed by running:

```bash 
conda --version
```
and 

 ```bash
 git --version 
 ```
 on your terminal. If the version is shown, it means you have Conda and Git
 installed in your device.


Next, navigate into your documents folder through the terminal:

```bash
cd ~/Documents
```

This will allow ease of navigation through File explorer for later use.
Clone the application repository by running on your teminal:

```bash
git clone https://github.com/stp-soft-eng-group2/pharmstar-x.git
```

This will copy the application project files and folders into the Documents
folder in your local device. You can refer to the link-tech manual to see the
complete project structure of this application and locate the different files
and folders.

Navigate into the repo folder by running:

``` bash
cd pharmstar-x/pharmstarx
```

This will ensure that you are in the application directory when running the
app.

#### Edit the .env and rename file

Before running the Conda installation, you need to make changes in the
.env.example file to add the environment variables for API access.

On your device, go into File explorer > Documents > Pharmstar-x > pharmstarx.
Open the .env.example file using a text editor such as Notepad (Windows),
TextEdit (macOS), or VS Code. Add the required API credentials, then save the
file as .env in the same directory. Add in your PharmVar token and your
ValiantValidator username and password. Save and rename file as ".env". You
can now return to your terminal tab.

#### Create the conda environment

This step will use the environment.yml file to create a specific environment
for this application. Run the code below:

```bash
conda env create -f environment.yml
```
Next is to activate the enviroment: 

```bash
conda activate pharmstarx
```

You will see an additional ```bash (pharmstarx)``` before your user account
name. Next step is to install the app and the dependencies:

```bash
pip install .
```
To ensure that the application runs smoothly, it is good practice to run
tests. Pytest runs the root-level `tests/` suite and enforces at least 81%
coverage of application source code. Run:


#### Run testing


```bash
python -m pytest
```

#### Initialising the app

This step will warm cache output for ClinPGX and VariantValidator as API calling is
needed to run this app, initialising at the start before running the application will
ensure the app works smoothly. This step may take awhile but it only need to be run once.

Note: Cache is only valid for 30 days, which means after that you would need to run the
code below again

```bash
python manage.py warm_clinpgx_cache --all-core
```


#### Run the application

```bash
python manage.py runserver
```

The application will be available on: http://localhost:8000

To use the application, please follow user guide link-usermanual


#### To exit the application:

```bash
Ctrl + C 
```

To deactivate the environment:

```bash
conda deactivate
```


### Reinstalling application

If you experience issues with your installation or if a new version of
PharmStar-X is released, you can reinstall the application by removing the
existing repository and recreating its Conda environment.


Firstly, ensure you uninstall the application and deactivate the existing
environment:

To uninstall the application:
```bash
pip uninstall pharmstarx
```

```bash
conda deactivate
```

Then remove the existing remove environment:

```bash
conda env remove -n pharmstarx
```

This permanently removes the Conda environment and its installed packages.

Next, delete the existing repository. Locate the PharmStar-X folder using
File Explorer (Windows) or Finder (macOS), and delete the entire folder.

Warning: Deleting the repository permanently removes any locally stored files,
configurations and uncommitted changes within it. Back up any important
files, including your .env configuration, before proceeding. This does not
remove data stored outside the repository.

Finally, clone the repository again and follow the steps outlined in the
"Installation and running using Conda" section to complete the installation.



