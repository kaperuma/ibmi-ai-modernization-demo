"""Order pricing rules R1-R7, modernized from legacy RPG IV program ORDPRCR.

Pure functions only: no AWS or I/O dependencies, so the logic can be
validated against legacy outputs in isolation. Rule IDs refer to
spec/rules.yaml.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

CUTOFF = time(14, 0, 0)
RUSH_WAREHOUSE = "P2"
TWO_PLACES = Decimal("0.01")


@dataclass(frozen=True)
class Customer:
    number: str
    name: str
    credit_limit: Decimal
    balance_due: Decimal
    hold_flag: str          # 'H' = on credit hold, '' = active
    default_warehouse: str


@dataclass(frozen=True)
class OrderRequest:
    customer_number: str
    unit_price: Decimal
    quantity: int
    priority: str           # 'R' = rush
    order_date: date
    order_time: time


@dataclass(frozen=True)
class PricingResult:
    status: str             # A accepted, H held, R rejected
    reason: str
    net_value: Decimal
    warehouse: Optional[str]
    ship_date: Optional[date]


def volume_discount(quantity: int) -> Decimal:
    """R2: tiered volume discount, evaluated top-down like the RPG SELECT."""
    if quantity >= 500:
        return Decimal("0.08")
    if quantity >= 100:
        return Decimal("0.05")
    return Decimal("0")


def net_value(quantity: int, unit_price: Decimal, discount: Decimal) -> Decimal:
    """R3: EVAL(H) rounds half up; Python's default would round half to even."""
    gross = Decimal(quantity) * unit_price
    return (gross * (1 - discount)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def credit_decision(customer: Customer, net: Decimal) -> tuple[str, str]:
    """R4 then R5. Hold flag wins; the limit check is strictly greater-than."""
    if customer.hold_flag == "H":
        return "H", "CUST_HOLD"
    if customer.balance_due + net > customer.credit_limit:
        return "H", "CREDIT_LIMIT"
    return "A", ""


def route_warehouse(priority: str, customer: Customer) -> str:
    """R6: rush orders ship from Plant 2."""
    return RUSH_WAREHOUSE if priority == "R" else customer.default_warehouse


def ship_date(order_date: date, order_time: time) -> date:
    """R7: after-cutoff orders move a day; weekends roll to Monday."""
    d = order_date + timedelta(days=1) if order_time > CUTOFF else order_date
    while d.weekday() >= 5:  # 5 = Saturday, 6 = Sunday
        d += timedelta(days=1)
    return d


def price_order(req: OrderRequest, customer: Optional[Customer]) -> PricingResult:
    """Apply R1-R7 in the same order as the legacy program."""
    if customer is None:  # R1
        return PricingResult("R", "CUSTOMER_NOT_FOUND", Decimal("0.00"), None, None)

    net = net_value(req.quantity, req.unit_price, volume_discount(req.quantity))
    status, reason = credit_decision(customer, net)
    return PricingResult(
        status=status,
        reason=reason,
        net_value=net,
        warehouse=route_warehouse(req.priority, customer),
        ship_date=ship_date(req.order_date, req.order_time),
    )
