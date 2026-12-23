"""Supplier exposure from importer-reported H6 values in current USD."""

import json
from dataclasses import dataclass
from math import fsum, isfinite
from pathlib import Path

from trade_intel.comtrade_client import ComtradeResponseError
from trade_intel.market import named

__all__ = [
    "SAMPLE",
    "Exposure",
    "changes",
    "disruption",
    "exposure",
    "named",
    "parse",
    "saved",
]

SAMPLE = json.loads(
    Path(__file__).with_name("electronics.json").read_text(encoding="utf-8-sig")
)


def saved():
    return {
        int(p): {"values": dict(rows), "retrieved": SAMPLE["retrieved"], "excluded": 0}
        for p, rows in SAMPLE["periods"].items()
    }


def parse(raw, importer, hs, period, released=None):
    values = {}
    excluded = 0
    for row in raw["records"]:
        if (
            str(row.get("period")) != str(period)
            or row.get("freqCode") != ("A" if period < 10000 else "M")
            or str(row.get("reporterCode")) != str(importer)
            or str(row.get("cmdCode")).zfill(6) != hs
            or row.get("flowCode") != "M"
            or str(row.get("partner2Code")) != "0"
            or row.get("customsCode") != "C00"
            or str(row.get("motCode")) != "0"
        ):
            raise ComtradeResponseError("Unexpected import dimensions")
        if row.get("classificationCode") != "H6":
            excluded += 1
            continue
        code = int(row["partnerCode"])
        if code in values:
            raise ComtradeResponseError("Duplicate origin")
        value = row.get("primaryValue")
        values[code] = (
            value
            if isinstance(value, (float, int)) and isfinite(value) and value >= 0
            else None
        )
    return {
        "values": values,
        "excluded": excluded,
        "retrieved": raw["retrieved_at"],
        "released": released,
    }


@dataclass
class Exposure:
    world: float | None
    values: dict
    shares: dict
    counts: dict
    hhi: float | None


def exposure(batches, periods):
    if (
        not periods
        or len({len(str(p)) for p in periods}) != 1
        or len(set(periods)) != len(periods)
    ):
        raise ValueError("Expected distinct periods at one frequency")
    rows = [batches.get(p, {}).get("values", {}) for p in periods]
    codes = set().union(*rows, {0})
    counts = {c: sum(r.get(c) is not None for r in rows) for c in codes}
    totals = {
        c: fsum(r[c] for r in rows) if counts[c] == len(rows) else None for c in codes
    }
    world = totals.pop(0)
    shares = {
        c: 100 * v / world if world and v is not None and v <= world else None
        for c, v in totals.items()
    }
    balanced = all(
        r.get(0) is not None
        and None not in r.values()
        and abs(fsum(v for c, v in r.items() if c) - r[0]) <= 0.001 * len(r)
        and not batches[p].get("excluded")
        for p, r in zip(periods, rows)
    )
    hhi = (
        fsum(s * s for s in shares.values())
        if balanced and world and shares and None not in shares.values()
        else None
    )
    return Exposure(world, totals, shares, counts, hhi)


def disruption(base, code, percent):
    if not 0 <= percent <= 100 or base.shares.get(code) is None:
        raise ValueError("A valid share and reduction are required")
    return base.values[code] * percent / 100, base.shares[code] * percent / 100


def changes(now, prior):
    for c in sorted(
        now.values.keys() | prior.values.keys(),
        key=lambda c: (
            -(now.values.get(c) if now.values.get(c) is not None else -1),
            c,
        ),
    ):
        a, b = now.shares.get(c), prior.shares.get(c)
        yield c, a, b, a - b if None not in (a, b) else None
