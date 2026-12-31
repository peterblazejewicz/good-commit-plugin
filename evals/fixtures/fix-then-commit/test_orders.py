import unittest
from decimal import Decimal

from orders import Line, Order, format_line, order_total


class OrderTests(unittest.TestCase):
    def test_total_without_discount(self):
        order = Order([Line("Pen", 3, Decimal("1.20")), Line("Pad", 1, Decimal("4.50"))])
        self.assertEqual(order_total(order), Decimal("8.10"))

    def test_format_line(self):
        self.assertEqual(format_line(Line("Pen", 3, Decimal("1.20"))), "3 x Pen: 3.60 EUR")


if __name__ == "__main__":
    unittest.main()
