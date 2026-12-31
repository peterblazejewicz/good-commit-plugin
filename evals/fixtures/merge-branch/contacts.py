"""Contacts of the address book."""


def load_contacts(path, separator=","):
    """Read contacts from a text file with one `name,email` pair per line."""
    with open(path, encoding="utf-8") as file:
        return [line.rstrip("\n").split(separator) for line in file if line.strip()]
