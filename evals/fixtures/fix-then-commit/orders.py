"""Order totals for the shop."""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


@dataclass
class Line:
    name: str
    quantity: int
    price: Decimal
    discount_percent: Decimal = Decimal(0)


@dataclass
class Order:
    lines: list[Line] = field(default_factory=list)


def line_amount(line: Line) -> Decimal:
    amount = line.price * line.quantity * (100 - line.discount_percent) / 100
    return amount.quantize(CENT, ROUND_HALF_UP)


def order_total(order: Order) -> Decimal:
    return sum((line_amount(line) for line in order.lines), Decimal(0))


def format_line(line: Line) -> str:
    return f"{line.quantity} x {line.name}: {line_amount(line)} EUR"
