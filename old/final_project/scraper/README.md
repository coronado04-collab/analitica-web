## Description

This program scraps the [Semantic Scholar](https://www.semanticscholar.org/) website to get the information of the papers that are published. It works by searching for a list of paper titles and then extracting the information of the papers that are found. It will recursively search for the papers in the references of the papers that are found and add them to the database.

## Database

We will use a SQLite database to store the information. Check the [parent README](../README.md) for more information.

## Installation

To install the dependencies, run the following command:

```bash
make install
```

Note, make sure you have `make` and `python3` installed. Preferably, Python 3.12 but it should work with any Python 3 version.

If you don't have `make` installed, you can run the following command:

```bash
sudo apt-get install -y make
```

## Usage

To initialize the database, run the following command:

```bash
make init
```

This will create the database file `dev.db` in the `db` directory.

To run the program, run the following command:

```bash
make run
```

Note, the program will run indefinitely until you stop it. You can stop it by pressing `Ctrl + C`.



