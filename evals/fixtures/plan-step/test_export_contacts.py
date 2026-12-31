import io
import unittest

from export_contacts import export


class ExportTests(unittest.TestCase):
    def test_writes_one_row_per_contact(self):
        out = io.StringIO()
        export([{"name": "Ada", "email": "ada@example.com"}], out)
        self.assertEqual(out.getvalue().splitlines(), ["name,email", "Ada,ada@example.com"])


if __name__ == "__main__":
    unittest.main()
