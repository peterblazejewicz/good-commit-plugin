"""Contacts of the address book."""
import csv


def read_contacts(path, separator=";"):
    """Read contacts from a CSV file. The first row holds the column names."""
    with open(path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter=separator))
