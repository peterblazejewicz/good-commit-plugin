import tempfile
import unittest
from pathlib import Path

from contacts import read_contacts


class ReadContactsTests(unittest.TestCase):
    def test_quoted_field(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "contacts.csv"
            path.write_text('name;email\n"Lovelace; Ada";ada@example.com\n', encoding="utf-8")
            self.assertEqual(read_contacts(path)[0]["name"], "Lovelace; Ada")
