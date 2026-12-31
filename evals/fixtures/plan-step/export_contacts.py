"""Exports contacts to a CSV file."""
import csv
import sys


def export(contacts, out):
    writer = csv.writer(out)
    writer.writerow(["name", "email"])
    for contact in contacts:
        if not contact.get("email"):
            raise ValueError(f"contact {contact['name']} has no email address")
        writer.writerow([contact["name"], contact["email"]])


if __name__ == "__main__":
    export([{"name": "Ada", "email": "ada@example.com"}], sys.stdout)
