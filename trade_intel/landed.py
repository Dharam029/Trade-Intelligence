"""Hypothetical shipment economics, all monetary inputs in USD."""

from decimal import Decimal
from math import isfinite


def estimate(units, product, freight, insurance, duty_pct, fees, price):
    inputs = {
        "units": units,
        "product": product,
        "freight": freight,
        "insurance": insurance,
        "duty_pct": duty_pct,
        "fees": fees,
        "price": price,
    }
    if any(x is not None and (not isfinite(x) or x < 0) for x in inputs.values()):
        raise ValueError("Use finite nonnegative values")
    if units is not None and (units < 1 or int(units) != units):
        raise ValueError("Expected positive whole units")
    n, c, f, i, r, o, p = [
        None if x is None else Decimal(str(x)) for x in inputs.values()
    ]
    base = n * c + f + i if None not in (n, c, f, i) else None
    duty = base * r / 100 if None not in (base, r) else None
    total = base + duty + o if None not in (duty, o) else None
    landed = total / n if total is not None else None
    margin = (p - landed) * 100 / p if p and landed is not None else None
    return {
        **inputs,
        "base_usd": base,
        "duty_usd": duty,
        "shipment_usd": total,
        "landed_unit_usd": landed,
        "break_even_usd": landed,
        "gross_margin_pct": margin,
    }
