"""Contacts of the address book."""
import csv


def load_contacts(path, separator=";"):
    """Read contacts from a text file with one `name;email` pair per line."""
    with open(path, encoding="utf-8") as file:
        return [line.rstrip("\n").split(separator) for line in file if line.strip()]


def read_contacts(path, separator=";"):
    """Read contacts from a CSV file. The first row holds the column names."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter=separator))
