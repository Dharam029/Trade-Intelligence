"""Importer-reported HS6 comparisons. A period set is never shortened to fill holes."""

import json
from datetime import date
from pathlib import Path

import pandas as pd

from trade_intel.analytics import compute_growth_pct
from trade_intel.constants import ECONOMY_NAMES, MIN_YEAR
from trade_intel.transform import normalise_comtrade_records

ROOT = Path(__file__).parent
SUPPLIERS = {
    int(k): v
    for k, v in json.loads(
        (ROOT / "supplier_codes.json").read_text(encoding="utf-8-sig")
    ).items()
}
TEA = json.loads((ROOT / "tea_snapshot.json").read_text(encoding="utf-8-sig"))
TEA_CODES = ("090230", "090240")


def named(code, importer):
    """Keep grouped origins in World and HHI, never in named rankings."""
    return code in SUPPLIERS and code not in (0, importer, 490, 492, 536, 830, 849)


def window(kind, year, month=1, today=None):
    today = today or date.today()
    if year < MIN_YEAR or year > today.year:
        raise ValueError("Year out of range")
    if kind == "Annual":
        if year >= today.year:
            raise ValueError("Only completed calendar years are eligible")
        return (year,), (year - 1,)
    if (
        kind not in ("Monthly", "YTD")
        or not 1 <= month <= 12
        or (year, month) > (today.year, today.month)
    ):
        raise ValueError("Invalid month")
    months = range(1, month + 1) if kind == "YTD" else [month]
    periods = tuple(year * 100 + m for m in months)
    return periods, tuple(p - 100 for p in periods)


def saved_batches(hs):
    """The saved extract retains the exact published values needed for this comparison."""
    return {
        (market, period): {
            "values": {int(code): value for code, value in vals.items()},
            "kg": {
                int(k): v
                for k, v in TEA["verified_net_kg_2025"][hs][str(market)].items()
            }
            if period == 2025
            else {},
            "count": count,
            "retrieved": TEA["retrieved"],
            "released": None,
        }
        for product, market, period, count, vals in TEA["records"]
        if product == hs
    }


def batch(result, released=None):
    df = normalise_comtrade_records(
        result["records"], retrieved_at=result["retrieved_at"]
    )
    values = {
        int(row.partner_code): float(row.trade_value_usd)
        for row in df.itertuples()
        if pd.notna(row.trade_value_usd)
    }
    return {
        "values": values,
        "kg": {
            int(r["partnerCode"]): r["netWgt"]
            for r in result["records"]
            if r.get("isNetWgtEstimated") is False
            and r.get("netWgt")
            and r.get("partnerCode") is not None
        },
        "count": len(df),
        "retrieved": result["retrieved_at"],
        "released": released,
    }


def compare(batches, markets, exporter, current, previous):
    if len(markets) != 2 or len({*markets, exporter}) != 3:
        raise ValueError("Choose three different economies")
    return market_metrics(batches, markets, exporter, current, previous)


def market_metrics(batches, markets, exporter, current, previous):
    """Use identical calculations for rankings and the two-market comparison."""
    if (
        not current
        or len(current) != len(set(current))
        or len(current) != len(previous)
    ):
        raise ValueError("Mismatched periods")
    step = 1 if current[0] < 10000 else 100
    if any(
        a - b != step or len(str(a)) != len(str(current[0]))
        for a, b in zip(current, previous)
    ):
        raise ValueError("Mismatched year-on-year periods")
    output = []
    for market in markets:

        def observations(periods, market=market):
            return [batches.get((market, p), {}).get("values", {}) for p in periods]

        now, prior = observations(current), observations(previous)

        def total(rows, code):
            if not all(pd.notna(r.get(code)) for r in rows):
                return None
            return sum(r[code] for r in rows)

        world, origin = total(now, 0), total(now, exporter)
        base, prior_origin = total(prior, 0), total(prior, exporter)
        candidates = {
            code
            for code in set().union(*(r.keys() for r in now))
            if named(code, market)
        }
        eligible = [(c, total(now, c)) for c in candidates]
        ranked = sorted(
            ((c, v) for c, v in eligible if v is not None),
            key=lambda item: (-item[1], item[0]),
        )
        output.append(
            {
                "market": market,
                "world": world,
                "origin": origin,
                "base": base,
                "prior_origin": prior_origin,
                "share": 100 * origin / world
                if world is not None and world > 0 and origin is not None
                else None,
                "growth": compute_growth_pct(world, base),
                "origin_growth": compute_growth_pct(origin, prior_origin),
                "world_n": sum(pd.notna(r.get(0)) for r in now),
                "origin_n": sum(pd.notna(r.get(exporter)) for r in now),
                "prior_n": sum(pd.notna(r.get(0)) for r in prior),
                "prior_origin_n": sum(pd.notna(r.get(exporter)) for r in prior),
                "top": ranked[:5],
                "eligible": len(ranked),
                "seen": len(candidates),
            }
        )
    return output


def dependency(result, n):
    world = result["world"]
    ranked = result["top"]
    if world is None or world <= 0 or len(ranked) < n:
        return None
    return 100 * sum(value for _, value in ranked[:n]) / world


def comparison_csv(results, batches, exporter, hs, kind, current, previous, source):
    records = []
    for result in results:
        market = result["market"]
        row = {
            "source": source,
            "hs_code": hs,
            "frequency": kind,
            "exporter": ECONOMY_NAMES[exporter],
            "market_name": ECONOMY_NAMES[market],
            "periods": "|".join(map(str, current)),
            "prior_periods": "|".join(map(str, previous)),
            "currency": "USD",
            "top_supplier_share_pct": dependency(result, 1),
            "top_three_share_pct": dependency(result, 3),
            **{k: v for k, v in result.items() if k != "top"},
        }
        for rank, (code, value) in enumerate(result["top"], 1):
            row[f"supplier_{rank}"] = SUPPLIERS[code]
            row[f"supplier_{rank}_usd"] = value
        for period in (*current, *previous):
            rec = batches.get((market, period), {})
            for key in ("released", "retrieved", "count"):
                row[f"{period}_{key}"] = rec.get(key)
            row[f"{period}_world"] = rec.get("values", {}).get(0)
            row[f"{period}_exporter"] = rec.get("values", {}).get(exporter)
        records.append(row)
    return pd.DataFrame(records).to_csv(index=False).encode("utf-8-sig")
