"""Pure trade-analytics and coverage functions (no network calls, no Streamlit UI)."""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from trade_intel.constants import (
    DEFAULT_CMD_CODE,
    DEFAULT_FLOW_CODES,
    ECONOMY_NAMES,
    FLOW_LABELS,
    STATUS_COMPLETE,
    STATUS_NO_DATA,
    STATUS_PARTIAL,
)
from trade_intel.transform import filter_observations


def compute_coverage_status(observed_count: int, expected_count: int) -> str:
    """Classify coverage status for a reporter-partner-flow-year slice."""
    if expected_count <= 0 or observed_count <= 0:
        return STATUS_NO_DATA
    if observed_count >= expected_count:
        return STATUS_COMPLETE
    return STATUS_PARTIAL


def compute_growth_pct(current: float | None, previous: float | None) -> float:
    """Calculate percentage YoY growth only when both values are valid and previous > 0."""
    if current is None or previous is None:
        return float("nan")
    if pd.isna(current) or pd.isna(previous):
        return float("nan")
    if float(previous) <= 0.0:
        return float("nan")
    return ((float(current) / float(previous)) - 1.0) * 100.0


def _sum_if_observed(values: pd.Series) -> float:
    usable = values.dropna()
    if usable.empty:
        return float("nan")
    return float(usable.sum())


def _pair_keys(df: pd.DataFrame) -> frozenset[tuple[int, int]]:
    usable = df.loc[df["trade_value_usd"].notna()]
    return frozenset(
        (int(r), int(p))
        for r, p in zip(usable["reporter_code"].values, usable["partner_code"].values)
    )


def _missing_economy_names(
    expected_pairs: set[tuple[int, int]],
    observed_pairs: frozenset[tuple[int, int]],
    expected_reporters: Sequence[int],
    expected_partners: Sequence[int],
) -> list[str]:
    missing_pairs = expected_pairs - set(observed_pairs)
    if not missing_pairs:
        return []
    if len(expected_reporters) >= len(expected_partners):
        missing_codes = sorted({r for r, _ in missing_pairs})
    else:
        missing_codes = sorted({p for _, p in missing_pairs})
    return [ECONOMY_NAMES.get(code, f"Code {code}") for code in missing_codes]


def compute_annual_summary(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Annual entry point. Monthly identifiers cannot enter the annual report."""
    if any(len(str(period)) != 4 for period in years):
        raise ValueError("Annual calculations require YYYY periods.")
    return compute_period_summary(df, reporter_codes, partner_codes, years, cmd_code)


def compute_period_summary(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Aggregate single-frequency exports, imports, total trade, balance, growth, and coverage.

    Rules enforced:
    - Missing observations remain ``NaN`` and are never converted into zeros.
    - Total trade and trade balance require both exports and imports to be observed.
    - Growth requires contiguous periods (t and t-1), a positive prior value, and
      identical observed reporter-partner pair coverage across both years.
    """
    rep_list = sorted({int(c) for c in reporter_codes})
    par_list = sorted({int(c) for c in partner_codes})
    year_list = sorted({int(y) for y in years})

    if len({len(str(period)) for period in year_list}) > 1:
        raise ValueError("Annual and monthly records cannot be combined.")
    expected_reporters = len(rep_list)
    expected_pairs_set = {(r, p) for r in rep_list for p in par_list}
    expected_pairs = len(expected_pairs_set)

    filtered = filter_observations(
        df=df,
        reporter_codes=rep_list,
        partner_codes=par_list,
        years=year_list,
        flow_codes=DEFAULT_FLOW_CODES,
        cmd_code=cmd_code,
    )

    rows: list[dict[str, Any]] = []
    pair_sets_by_year: dict[int, tuple[frozenset[tuple[int, int]], frozenset[tuple[int, int]]]] = {}

    for year in year_list:
        year_df = filtered.loc[filtered["year"] == year]
        x_df = year_df.loc[year_df["flow_code"] == "X"]
        m_df = year_df.loc[year_df["flow_code"] == "M"]

        x_usable = x_df.loc[x_df["trade_value_usd"].notna()]
        m_usable = m_df.loc[m_df["trade_value_usd"].notna()]

        x_val = _sum_if_observed(x_df["trade_value_usd"])
        m_val = _sum_if_observed(m_df["trade_value_usd"])

        if pd.notna(x_val) and pd.notna(m_val):
            total_val = x_val + m_val
            balance_val = x_val - m_val
        else:
            total_val = float("nan")
            balance_val = float("nan")

        x_pairs = _pair_keys(x_df)
        m_pairs = _pair_keys(m_df)
        pair_sets_by_year[year] = (x_pairs, m_pairs)

        x_obs_reporters = int(x_usable["reporter_code"].nunique())
        m_obs_reporters = int(m_usable["reporter_code"].nunique())
        x_obs_pairs = len(x_pairs)
        m_obs_pairs = len(m_pairs)

        x_status = compute_coverage_status(x_obs_pairs, expected_pairs)
        m_status = compute_coverage_status(m_obs_pairs, expected_pairs)

        if x_status == STATUS_COMPLETE and m_status == STATUS_COMPLETE:
            overall_status = STATUS_COMPLETE
        elif x_status == STATUS_NO_DATA and m_status == STATUS_NO_DATA:
            overall_status = STATUS_NO_DATA
        else:
            overall_status = STATUS_PARTIAL

        rows.append(
            {
                "year": year,
                "exports_usd": x_val,
                "imports_usd": m_val,
                "total_trade_usd": total_val,
                "trade_balance_usd": balance_val,
                "export_growth_pct": float("nan"),
                "import_growth_pct": float("nan"),
                "total_trade_growth_pct": float("nan"),
                "growth_comparable": False,
                "expected_reporters": expected_reporters,
                "export_observed_reporters": x_obs_reporters,
                "import_observed_reporters": m_obs_reporters,
                "expected_pairs": expected_pairs,
                "export_observed_pairs": x_obs_pairs,
                "import_observed_pairs": m_obs_pairs,
                "export_coverage_status": x_status,
                "import_coverage_status": m_status,
                "overall_coverage_status": overall_status,
            }
        )

    summary = pd.DataFrame(rows)
    if summary.empty:
        return summary

    # Compute YoY growth only for contiguous, coverage-comparable periods.
    row_by_year = {int(row["year"]): idx for idx, row in summary.iterrows()}
    for idx, row in summary.iterrows():
        year = int(row["year"])
        prev_year = year - 1
        if prev_year not in row_by_year:
            continue
        prev_idx = row_by_year[prev_year]
        prev_row = summary.loc[prev_idx]

        curr_x_pairs, curr_m_pairs = pair_sets_by_year[year]
        prev_x_pairs, prev_m_pairs = pair_sets_by_year[prev_year]

        x_comparable = bool(curr_x_pairs) and (curr_x_pairs == prev_x_pairs)
        m_comparable = bool(curr_m_pairs) and (curr_m_pairs == prev_m_pairs)

        if x_comparable:
            summary.at[idx, "export_growth_pct"] = compute_growth_pct(
                row["exports_usd"], prev_row["exports_usd"]
            )
        if m_comparable:
            summary.at[idx, "import_growth_pct"] = compute_growth_pct(
                row["imports_usd"], prev_row["imports_usd"]
            )
        if x_comparable and m_comparable:
            summary.at[idx, "total_trade_growth_pct"] = compute_growth_pct(
                row["total_trade_usd"], prev_row["total_trade_usd"]
            )
            summary.at[idx, "growth_comparable"] = True

    return summary


def get_latest_kpis(annual_df: pd.DataFrame) -> dict[str, Any]:
    """Extract KPI values for the latest year with usable export or import data."""
    if annual_df.empty:
        return {
            "year": None,
            "exports_usd": float("nan"),
            "imports_usd": float("nan"),
            "total_trade_usd": float("nan"),
            "trade_balance_usd": float("nan"),
            "export_growth_pct": float("nan"),
            "import_growth_pct": float("nan"),
            "total_trade_growth_pct": float("nan"),
            "overall_coverage_status": STATUS_NO_DATA,
            "export_coverage_status": STATUS_NO_DATA,
            "import_coverage_status": STATUS_NO_DATA,
            "export_observed_pairs": 0,
            "import_observed_pairs": 0,
            "expected_pairs": 0,
            "export_observed_reporters": 0,
            "import_observed_reporters": 0,
            "expected_reporters": 0,
        }

    usable = annual_df.loc[
        annual_df["exports_usd"].notna() | annual_df["imports_usd"].notna()
    ]
    if usable.empty:
        row = annual_df.sort_values("year").iloc[-1]
    else:
        row = usable.sort_values("year").iloc[-1]

    return row.to_dict()


def compute_partner_breakdown(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    year: int,
    cmd_code: str = DEFAULT_CMD_CODE,
) -> tuple[pd.DataFrame, str]:
    """Return member-level exports, imports, balance, shares, and coverage for a year.

    Returns a tuple ``(breakdown_df, group_axis)`` where ``group_axis`` is either
    ``"reporter"`` (when multiple reporters, e.g., ASEAN-10 reports) or ``"partner"``
    (when a single reporter reports against multiple partners, e.g., India -> ASEAN-10).
    """
    rep_list = sorted({int(c) for c in reporter_codes})
    par_list = sorted({int(c) for c in partner_codes})

    filtered = filter_observations(
        df=df,
        reporter_codes=rep_list,
        partner_codes=par_list,
        years=[int(year)],
        flow_codes=DEFAULT_FLOW_CODES,
        cmd_code=cmd_code,
    )

    if len(rep_list) >= len(par_list):
        group_axis = "reporter"
        code_col = "reporter_code"
        members = rep_list
        expected_per_member = len(par_list)
    else:
        group_axis = "partner"
        code_col = "partner_code"
        members = par_list
        expected_per_member = len(rep_list)

    rows: list[dict[str, Any]] = []
    for member_code in members:
        member_df = filtered.loc[filtered[code_col] == member_code]
        x_df = member_df.loc[member_df["flow_code"] == "X"]
        m_df = member_df.loc[member_df["flow_code"] == "M"]

        x_val = _sum_if_observed(x_df["trade_value_usd"])
        m_val = _sum_if_observed(m_df["trade_value_usd"])
        x_obs = int(x_df["trade_value_usd"].notna().sum())
        m_obs = int(m_df["trade_value_usd"].notna().sum())

        x_status = compute_coverage_status(x_obs, expected_per_member)
        m_status = compute_coverage_status(m_obs, expected_per_member)

        if x_status == STATUS_COMPLETE and m_status == STATUS_COMPLETE:
            status = STATUS_COMPLETE
        elif x_status == STATUS_NO_DATA and m_status == STATUS_NO_DATA:
            status = STATUS_NO_DATA
        else:
            status = STATUS_PARTIAL

        total_val = (x_val + m_val) if (pd.notna(x_val) and pd.notna(m_val)) else float("nan")
        balance_val = (x_val - m_val) if (pd.notna(x_val) and pd.notna(m_val)) else float("nan")

        rows.append(
            {
                "economy_code": member_code,
                "economy_name": ECONOMY_NAMES.get(member_code, f"Code {member_code}"),
                "exports_usd": x_val,
                "imports_usd": m_val,
                "total_trade_usd": total_val,
                "trade_balance_usd": balance_val,
                "export_status": x_status,
                "import_status": m_status,
                "coverage_status": status,
            }
        )

    breakdown = pd.DataFrame(rows)
    if breakdown.empty:
        return breakdown, group_axis

    # Shares use the sum of observed values in the selected group as denominator.
    observed_x_total = breakdown["exports_usd"].sum(min_count=1)
    observed_m_total = breakdown["imports_usd"].sum(min_count=1)
    observed_total_sum = breakdown["total_trade_usd"].sum(min_count=1)

    breakdown["export_share_pct"] = (
        (breakdown["exports_usd"] / observed_x_total) * 100.0
        if observed_x_total > 0
        else np.nan
    )
    breakdown["import_share_pct"] = (
        (breakdown["imports_usd"] / observed_m_total) * 100.0
        if observed_m_total > 0
        else np.nan
    )
    breakdown["total_share_pct"] = (
        (breakdown["total_trade_usd"] / observed_total_sum) * 100.0
        if observed_total_sum > 0
        else np.nan
    )

    # Sort observed economies by total trade descending, then exports, keeping missing last.
    breakdown["_has_total"] = breakdown["total_trade_usd"].notna().astype(int)
    breakdown = (
        breakdown.sort_values(
            by=["_has_total", "total_trade_usd", "exports_usd", "economy_name"],
            ascending=[False, False, False, True],
            na_position="last",
        )
        .drop(columns=["_has_total"])
        .reset_index(drop=True)
    )
    return breakdown, group_axis


def compute_coverage_matrix(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Build a year-by-flow coverage summary including numerator/denominator and gaps."""
    rep_list = sorted({int(c) for c in reporter_codes})
    par_list = sorted({int(c) for c in partner_codes})
    year_list = sorted({int(y) for y in years})

    expected_pairs_set = {(r, p) for r in rep_list for p in par_list}
    expected_pairs = len(expected_pairs_set)
    expected_reporters = len(rep_list)

    filtered = filter_observations(
        df=df,
        reporter_codes=rep_list,
        partner_codes=par_list,
        years=year_list,
        flow_codes=DEFAULT_FLOW_CODES,
        cmd_code=cmd_code,
    )

    rows: list[dict[str, Any]] = []
    for year in year_list:
        for flow_code in DEFAULT_FLOW_CODES:
            slice_df = filtered.loc[
                (filtered["year"] == year) & (filtered["flow_code"] == flow_code)
            ]
            obs_pairs_set = _pair_keys(slice_df)
            obs_pairs = len(obs_pairs_set)
            obs_reporters = int(
                slice_df.loc[slice_df["trade_value_usd"].notna(), "reporter_code"].nunique()
            )
            status = compute_coverage_status(obs_pairs, expected_pairs)
            missing = _missing_economy_names(
                expected_pairs=expected_pairs_set,
                observed_pairs=obs_pairs_set,
                expected_reporters=rep_list,
                expected_partners=par_list,
            )
            rows.append(
                {
                    "year": year,
                    "flow_code": flow_code,
                    "flow_label": FLOW_LABELS[flow_code],
                    "observed_reporters": obs_reporters,
                    "expected_reporters": expected_reporters,
                    "observed_pairs": obs_pairs,
                    "expected_pairs": expected_pairs,
                    "coverage_ratio": (obs_pairs / expected_pairs) if expected_pairs else 0.0,
                    "coverage_label": f"{obs_pairs}/{expected_pairs}",
                    "status": status,
                    "missing_economies": ", ".join(missing) if missing else "None",
                }
            )
    return pd.DataFrame(rows)


def compute_member_coverage_grid(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Create a member x year availability table (X & M, X only, M only, Missing)."""
    rep_list = sorted({int(c) for c in reporter_codes})
    par_list = sorted({int(c) for c in partner_codes})
    year_list = sorted({int(y) for y in years})

    filtered = filter_observations(
        df=df,
        reporter_codes=rep_list,
        partner_codes=par_list,
        years=year_list,
        flow_codes=DEFAULT_FLOW_CODES,
        cmd_code=cmd_code,
    )

    if len(rep_list) >= len(par_list):
        code_col = "reporter_code"
        members = rep_list
    else:
        code_col = "partner_code"
        members = par_list

    rows: list[dict[str, Any]] = []
    for member_code in members:
        record: dict[str, Any] = {
            "Economy": ECONOMY_NAMES.get(member_code, f"Code {member_code}")
        }
        for year in year_list:
            slice_df = filtered.loc[
                (filtered[code_col] == member_code) & (filtered["year"] == year)
            ]
            has_x = bool(
                slice_df.loc[slice_df["flow_code"] == "X", "trade_value_usd"].notna().any()
            )
            has_m = bool(
                slice_df.loc[slice_df["flow_code"] == "M", "trade_value_usd"].notna().any()
            )
            if has_x and has_m:
                label = "X & M"
            elif has_x:
                label = "X only"
            elif has_m:
                label = "M only"
            else:
                label = "Missing"
            record[str(year)] = label
        rows.append(record)

    return pd.DataFrame(rows)


def format_usd_compact(value: float | None, signed: bool = False) -> str:
    """Format current USD figures concisely (e.g., $1.25B, -$30.0M, N/A)."""
    if value is None or pd.isna(value) or not math.isfinite(float(value)):
        return "N/A"
    num = float(value)
    sign = ""
    if num < 0:
        sign = "-"
    elif signed and num > 0:
        sign = "+"
    abs_num = abs(num)
    if abs_num >= 1e9:
        return f"{sign}${abs_num / 1e9:,.2f}B"
    if abs_num >= 1e6:
        return f"{sign}${abs_num / 1e6:,.2f}M"
    if abs_num >= 1e3:
        return f"{sign}${abs_num / 1e3:,.1f}K"
    return f"{sign}${abs_num:,.0f}"


def format_pct(value: float | None, signed: bool = True) -> str:
    """Format percentage values safely, returning 'N/A' when missing."""
    if value is None or pd.isna(value) or not math.isfinite(float(value)):
        return "N/A"
    fmt = "+,.1f" if signed else ",.1f"
    return f"{float(value):{fmt}}%"


def build_plain_english_summary(
    kpis: dict[str, Any],
    reporter_label: str,
    partner_label: str,
) -> str:
    """Generate a single jargon-free sentence explaining the latest corridor snapshot."""
    year = kpis.get("year")
    if year is None:
        return (
            f"No trade reports are available yet for {reporter_label} and "
            f"{partner_label} in the selected years."
        )

    year_int = int(year)
    exp_val = kpis.get("exports_usd")
    imp_val = kpis.get("imports_usd")
    bal_val = kpis.get("trade_balance_usd")
    status = kpis.get("overall_coverage_status", STATUS_NO_DATA)
    exp_pairs = int(kpis.get("export_observed_pairs", 0))
    imp_pairs = int(kpis.get("import_observed_pairs", 0))
    expected_pairs = int(kpis.get("expected_pairs", 0))

    has_exp = pd.notna(exp_val)
    has_imp = pd.notna(imp_val)

    if not has_exp and not has_imp:
        return (
            f"No usable trade numbers were reported for {reporter_label} and "
            f"{partner_label} in {year_int}."
        )

    if has_exp and has_imp:
        base = (
            f"In **{year_int}**, **{reporter_label}** reported selling "
            f"**{format_usd_compact(exp_val)}** of goods to **{partner_label}** "
            f"and buying **{format_usd_compact(imp_val)}** back."
        )
        if pd.notna(bal_val):
            diff = format_usd_compact(abs(float(bal_val)))
            if float(bal_val) > 0:
                base += f" Overall, {reporter_label} **sold {diff} more than it bought** (a surplus)."
            elif float(bal_val) < 0:
                base += f" Overall, {reporter_label} **bought {diff} more than it sold** (a deficit)."
            else:
                base += " Sales and purchases were exactly balanced."
    elif has_exp:
        base = (
            f"In **{year_int}**, **{reporter_label}** reported selling "
            f"**{format_usd_compact(exp_val)}** of goods to **{partner_label}**. "
            "Import data is not yet available, so the total and gap cannot be calculated."
        )
    else:
        base = (
            f"In **{year_int}**, **{reporter_label}** reported buying "
            f"**{format_usd_compact(imp_val)}** of goods from **{partner_label}**. "
            "Export data is not yet available, so the total and gap cannot be calculated."
        )

    if status != STATUS_COMPLETE and expected_pairs > 0:
        base += (
            f" *(Partial report: {exp_pairs}/{expected_pairs} export and "
            f"{imp_pairs}/{expected_pairs} import reports received so far — missing countries are not zero.)*"
        )
    return base


def compute_mirror_comparison(
    side_a_df: pd.DataFrame,
    side_b_df: pd.DataFrame,
    side_a_codes: Sequence[int],
    side_b_codes: Sequence[int],
    years: Sequence[int],
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Compare Side A's reported flows against Side B's mirror reports.

    Never blends the two series. Instead exposes the exact discrepancy:
    - Forward gap: ``A exports to B`` minus ``B imports from A``
    - Reverse gap: ``B exports to A`` minus ``A imports from B``
    """
    a_summary = compute_period_summary(side_a_df, side_a_codes, side_b_codes, years, cmd_code)
    b_summary = compute_period_summary(side_b_df, side_b_codes, side_a_codes, years, cmd_code)

    a_map = {int(r["year"]): r for _, r in a_summary.iterrows()}
    b_map = {int(r["year"]): r for _, r in b_summary.iterrows()}

    rows: list[dict[str, Any]] = []
    for year in sorted({int(y) for y in years}):
        ra = a_map.get(year)
        rb = b_map.get(year)

        a_exp = float(ra["exports_usd"]) if ra is not None and pd.notna(ra["exports_usd"]) else float("nan")
        b_imp = float(rb["imports_usd"]) if rb is not None and pd.notna(rb["imports_usd"]) else float("nan")
        b_exp = float(rb["exports_usd"]) if rb is not None and pd.notna(rb["exports_usd"]) else float("nan")
        a_imp = float(ra["imports_usd"]) if ra is not None and pd.notna(ra["imports_usd"]) else float("nan")

        if pd.notna(a_exp) and pd.notna(b_imp):
            fwd_gap = a_exp - b_imp
            fwd_gap_pct = (fwd_gap / b_imp * 100.0) if b_imp > 0 else float("nan")
        else:
            fwd_gap = float("nan")
            fwd_gap_pct = float("nan")

        if pd.notna(b_exp) and pd.notna(a_imp):
            rev_gap = b_exp - a_imp
            rev_gap_pct = (rev_gap / a_imp * 100.0) if a_imp > 0 else float("nan")
        else:
            rev_gap = float("nan")
            rev_gap_pct = float("nan")

        rows.append(
            {
                "year": year,
                "a_exports_usd": a_exp,
                "b_imports_usd": b_imp,
                "forward_gap_usd": fwd_gap,
                "forward_gap_pct": fwd_gap_pct,
                "b_exports_usd": b_exp,
                "a_imports_usd": a_imp,
                "reverse_gap_usd": rev_gap,
                "reverse_gap_pct": rev_gap_pct,
                "a_coverage": ra["overall_coverage_status"] if ra is not None else STATUS_NO_DATA,
                "b_coverage": rb["overall_coverage_status"] if rb is not None else STATUS_NO_DATA,
            }
        )

    return pd.DataFrame(rows)


def compute_hhi_concentration(
    breakdown_df: pd.DataFrame,
    value_col: str = "total_trade_usd",
) -> dict[str, Any]:
    """Compute Herfindahl-Hirschman Index (0-10,000 scale) across observed partners.

    Standard interpretation:
    - ``< 1,500``: Diversified
    - ``1,500–2,500``: Moderately concentrated
    - ``> 2,500``: Highly concentrated
    """
    total_members = len(breakdown_df)
    if breakdown_df.empty or value_col not in breakdown_df.columns:
        return {
            "hhi": float("nan"),
            "label": "Unavailable",
            "top_1_name": "N/A",
            "top_1_share_pct": float("nan"),
            "top_3_share_pct": float("nan"),
            "observed_members": 0,
            "total_members": total_members,
            "is_partial": True,
        }

    usable = breakdown_df.loc[breakdown_df[value_col].notna() & (breakdown_df[value_col] > 0)].copy()
    observed = len(usable)
    if observed == 0:
        return {
            "hhi": float("nan"),
            "label": "Unavailable",
            "top_1_name": "N/A",
            "top_1_share_pct": float("nan"),
            "top_3_share_pct": float("nan"),
            "observed_members": 0,
            "total_members": total_members,
            "is_partial": True,
        }

    total_val = float(usable[value_col].sum())
    shares_pct = (usable[value_col] / total_val) * 100.0
    hhi = float((shares_pct**2).sum())

    if hhi < 1500.0:
        label = "Diversified"
    elif hhi <= 2500.0:
        label = "Moderately concentrated"
    else:
        label = "Highly concentrated"

    sorted_usable = usable.assign(_share=shares_pct).sort_values("_share", ascending=False)
    top_1_name = str(sorted_usable.iloc[0]["economy_name"])
    top_1_share = float(sorted_usable.iloc[0]["_share"])
    top_3_share = float(sorted_usable["_share"].head(3).sum())

    return {
        "hhi": hhi,
        "label": label,
        "top_1_name": top_1_name,
        "top_1_share_pct": top_1_share,
        "top_3_share_pct": top_3_share,
        "observed_members": observed,
        "total_members": total_members,
        "is_partial": observed < total_members,
    }


def build_research_brief_markdown(
    annual_df: pd.DataFrame,
    reporter_label: str,
    partner_label: str,
    source_label: str,
    retrieved_at: str,
    is_sample: bool,
    years: Sequence[int],
) -> bytes:
    """Generate a concise, evidence-based Markdown research brief (UTF-8 bytes)."""
    kpis = get_latest_kpis(annual_df)
    summary_line = build_plain_english_summary(kpis, reporter_label, partner_label)
    sample_notice = (
        "> **Notice:** Generated from the synthetic offline demo fixture, NOT official UN Comtrade data.\n\n"
        if is_sample
        else ""
    )

    findings: list[str] = []
    if kpis.get("year") is not None:
        findings.append(f"- **Latest snapshot:** {summary_line}")
    usable_years = annual_df.loc[annual_df["total_trade_usd"].notna()].sort_values("year")
    if len(usable_years) >= 2:
        first_row = usable_years.iloc[0]
        last_row = usable_years.iloc[-1]
        peak_row = usable_years.loc[usable_years["total_trade_usd"].idxmax()]
        findings.append(
            f"- **Peak combined trade:** {int(peak_row['year'])} reached "
            f"{format_usd_compact(peak_row['total_trade_usd'])} (current USD)."
        )
        if first_row["overall_coverage_status"] == last_row["overall_coverage_status"]:
            delta = float(last_row["total_trade_usd"]) - float(first_row["total_trade_usd"])
            direction = "higher" if delta >= 0 else "lower"
            findings.append(
                f"- **Period change ({int(first_row['year'])}–{int(last_row['year'])}):** "
                f"Combined trade was {format_usd_compact(abs(delta))} {direction} "
                f"({format_usd_compact(first_row['total_trade_usd'])} → "
                f"{format_usd_compact(last_row['total_trade_usd'])}, nominal current USD)."
            )
    partial_years = annual_df.loc[annual_df["overall_coverage_status"] != STATUS_COMPLETE, "year"].tolist()
    if partial_years:
        years_str = ", ".join(str(int(y)) for y in partial_years)
        findings.append(
            f"- **Coverage caveat:** Incomplete or missing reports detected in year(s): {years_str}."
        )
    if not findings:
        findings.append("- No usable bilateral observations available for the selected range.")

    table_lines = [
        "| Year | Exports (USD) | Imports (USD) | Total Trade (USD) | Balance (USD) | Status |",
        "| ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for _, row in annual_df.sort_values("year").iterrows():
        table_lines.append(
            f"| {int(row['year'])} | "
            f"{format_usd_compact(row['exports_usd'])} | "
            f"{format_usd_compact(row['imports_usd'])} | "
            f"{format_usd_compact(row['total_trade_usd'])} | "
            f"{format_usd_compact(row['trade_balance_usd'], signed=True)} | "
            f"{row['overall_coverage_status']} |"
        )

    year_span = f"{min(years)}–{max(years)}" if years else "N/A"
    brief = (
        f"# Asia Trade Intelligence — Research Brief\n\n"
        f"**Corridor:** {reporter_label} → {partner_label} ({year_span})  \n"
        f"**Source:** {source_label}  \n"
        f"**Retrieved:** {retrieved_at}  \n"
        f"**Scope & Units:** Annual merchandise trade (`TOTAL`), current US dollars\n\n"
        f"{sample_notice}"
        f"## Key Descriptive Findings\n\n"
        + "\n".join(findings)
        + "\n\n## Annual Summary Table\n\n"
        + "\n".join(table_lines)
        + "\n\n## Methodology & Limitations\n\n"
        "- All values represent the **selected reporting bloc's official submissions only**.\n"
        "- Mirror statistics reported by the partner economy can differ due to CIF/FOB valuation, timing, and re-exports.\n"
        "- Missing observations are preserved as blank (`NaN`) and are never treated as zero trade.\n"
        "- Values are nominal **current US dollars**, not inflation-adjusted real growth.\n"
        "- Findings are strictly descriptive and do not make causal claims or forecasts.\n"
    )
    return brief.encode("utf-8")


def prepare_export_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize underlying filtered observations to UTF-8 CSV bytes."""
    export_cols = [
        "frequency", "period",
        "year",
        "reporter_code",
        "reporter_name",
        "partner_code",
        "partner_name",
        "flow_code",
        "flow_label",
        "commodity_code",
        "classification_code",
        "classification_search_code",
        "trade_value_usd",
        "publication_date",
        "retrieved_at",
        "is_sample",
    ]
    present_cols = [c for c in export_cols if c in df.columns]
    return df[present_cols].to_csv(index=False).encode("utf-8")


def prepare_export_metadata_json(metadata: dict[str, Any]) -> bytes:
    """Serialize export provenance metadata as formatted JSON bytes."""
    # Defensively exclude any secret-like keys if accidentally passed in.
    safe_metadata = {
        k: v
        for k, v in metadata.items()
        if "key" not in k.lower() and "secret" not in k.lower() and "token" not in k.lower()
    }
    return json.dumps(safe_metadata, indent=2, sort_keys=True).encode("utf-8")
