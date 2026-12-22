"""Period boundaries and frequency-specific coverage calculations."""

from collections.abc import Iterable
from datetime import date

import pandas as pd

from trade_intel.analytics import compute_coverage_status, compute_period_summary
from trade_intel.comtrade_client import ComtradeResponseError
from trade_intel.constants import ECONOMY_NAMES, MIN_YEAR, STATUS_COMPLETE


def publication_index(records: Iterable[dict], frequency: str) -> dict[int, set[int]]:
    """A dataset release is evidence of publication, not bilateral coverage."""
    index = {code: set() for code in ECONOMY_NAMES}
    for row in records:
        try:
            code, period = int(row["reporterCode"]), int(row["period"])
        except (KeyError, ValueError, TypeError) as exc:
            raise ComtradeResponseError("Invalid publication metadata.") from exc
        if code not in index or row.get("typeCode", "C") != "C":
            continue
        if row.get("freqCode", frequency) != frequency:
            continue
        if (
            frequency == "A"
            and MIN_YEAR <= period <= 9999
            or frequency == "M"
            and MIN_YEAR <= period // 100 <= 9999
            and 1 <= period % 100 <= 12
        ):
            index[code].add(period)
    return index


def allowed_periods(today: date, frequency: str, expanded: bool = False) -> list[int]:
    if frequency == "A":
        return list(range(2026 if expanded else MIN_YEAR, today.year))
    if frequency != "M":
        raise ValueError("Unknown frequency")
    return [
        year * 100 + month
        for year in range(MIN_YEAR, today.year + 1)
        for month in range(1, 13)
        if (not expanded or year * 100 + month >= 202511)
        and year * 100 + month <= today.year * 100 + today.month
    ]


def published_periods(index, codes, eligible):
    listed = set().union(*(index.get(c, set()) for c in codes))
    return sorted(listed.intersection(eligible))


def monthly_summary(df, reporters, partners, periods):
    """Reuse pair logic on one calendar year. Integer period IDs stay intact."""
    if (
        not periods
        or len({p // 100 for p in periods}) != 1
        or any(len(str(p)) != 6 or not 1 <= p % 100 <= 12 for p in periods)
    ):
        raise ValueError("Monthly comparison requires YYYYMM within a single year.")
    if not df.empty and not df["year"].isin(periods).all():
        raise ValueError("Unexpected or mixed period in monthly observations.")
    # Within a calendar year, adjacent YYYYMM IDs represent adjacent months.
    result = compute_period_summary(df, reporters, partners, periods)
    return result.rename(
        columns={
            "year": "period",
            **{
                f"{name}_growth_pct": f"{name}_mom_pct"
                for name in ("export", "import", "total_trade")
            },
        }
    )


def year_to_date(summary: pd.DataFrame, through: int) -> dict:
    """Only sum fully covered months. Retain gaps and never annualise."""
    if not (100001 <= through <= 999912 and 1 <= through % 100 <= 12):
        raise ValueError("Invalid YTD end month.")
    if (
        summary.period.duplicated().any()
        or not (summary.period // 100 == through // 100).all()
    ):
        raise ValueError(
            "YTD requires distinct monthly rows from a single calendar year."
        )
    rows = summary.loc[summary.period <= through]
    complete = rows.loc[rows.overall_coverage_status == STATUS_COMPLETE]
    expected = through % 100
    status = compute_coverage_status(len(complete), expected)
    if complete.empty and rows[["exports_usd", "imports_usd"]].notna().any().any():
        status = "Partial coverage"
    result = {
        "through": through,
        "months": len(complete),
        "expected": expected,
        "status": status,
    }
    for field in ("exports_usd", "imports_usd", "total_trade_usd", "trade_balance_usd"):
        result[field] = complete[field].sum(min_count=1)
    return result
