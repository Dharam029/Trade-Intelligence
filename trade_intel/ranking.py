"""HS 2022 product labels and matched-market coverage for the Finder."""

import json
from math import isfinite
from pathlib import Path

from trade_intel.comtrade_client import ComtradeResponseError
from trade_intel.constants import ECONOMY_NAMES
from trade_intel.market import batch, market_metrics, saved_batches

ROOT = Path(__file__).parent
CATALOG = json.loads((ROOT / "hs2022.json").read_text(encoding="utf-8-sig"))
SAMPLES = json.loads((ROOT / "ranking_samples.json").read_text(encoding="utf-8-sig"))
# Keep official English descriptions intact. These are optional local search aliases.
ALIASES = {
    "tea": "茶",
    "coffee": "咖啡",
    "rice": "大米 稻米",
    "smartphones": "智能手机 智慧型手機",
    "cotton": "棉",
    "rubber": "橡胶 橡膠",
    "sugar": "糖",
    "wheat": "小麦 小麥",
    "pepper": "胡椒",
    "silk": "丝绸 絲綢",
    "milk": "牛奶",
    "batteries": "电池 電池",
    "semiconductor": "半导体 半導體",
}


def product_label(code):
    name = CATALOG[code]
    words = set(name.lower().replace(";", " ").replace(",", " ").split())
    aliases = " ".join(label for word, label in ALIASES.items() if word in words)
    return f"{code} · {name}" + (f" · {aliases}" if aliases else "")


OPTIONS = {k: product_label(k) for k in sorted(CATALOG)}


def destinations(exporter):
    return tuple(code for code in ECONOMY_NAMES if code != exporter)


def saved_ranking(hs, current, previous):
    out = {}
    supplement = saved_batches(hs)
    for p in (*current, *previous):
        rows = {m: (world, origin) for m, world, origin in SAMPLES[hs][str(p)]}
        for m in destinations(699):
            world, origin = rows.get(m, (None, None))
            vals = {c: v for c, v in [(0, world), (699, origin)] if v is not None}
            out[m, p] = {
                "values": vals,
                "count": len(vals),
                "retrieved": SAMPLES["retrieved"],
                "released": None,
                "excluded": 0,
                "has_suppliers": False,
            }
            if (m, p) in supplement:
                out[m, p].update(supplement[m, p], has_suppliers=True)
    return out


def classified_batch(raw, released=None):
    records = [r for r in raw["records"] if r.get("classificationCode") == "H6"]
    result = batch({**raw, "records": records}, released)
    result["excluded"] = len(raw["records"]) - len(records)
    return result


def split_period(raw, markets, period, dates):
    by_market = {m: [] for m in markets}
    for row in raw["records"]:
        if (
            str(row["period"]) != str(period)
            or int(row["reporterCode"]) not in by_market
        ):
            raise ComtradeResponseError("Unexpected period or reporter.")
        by_market[int(row["reporterCode"])].append(row)
    return {
        (m, period): classified_batch({**raw, "records": rows}, dates.get((m, period)))
        for m, rows in by_market.items()
    }


def ranked(batches, exporter, current, previous, metric="world", ascending=False):
    if metric not in ("world", "growth", "share"):
        raise ValueError("Invalid metric")
    results = market_metrics(
        batches, destinations(exporter), exporter, current, previous
    )
    for r in results:
        m = r["market"]
        r["excluded"] = sum(
            batches[m, p].get("excluded", 0) for p in (*current, *previous)
        )
        r["gaps"] = {
            code: [
                p
                for p in (*current, *previous)
                if batches[m, p]["values"].get(code) is None
            ]
            for code in (0, exporter)
        }

    def missing(row):
        return row[metric] is None or not isfinite(row[metric])

    results.sort(
        key=lambda r: (
            missing(r),
            0 if missing(r) else r[metric] * (1 if ascending else -1),
            r["market"],
        )
    )
    for i, r in enumerate(results):
        r["rank"] = (
            None
            if missing(r)
            else (
                results[i - 1]["rank"]
                if i and results[i - 1][metric] == r[metric]
                else i + 1
            )
        )
    return results
