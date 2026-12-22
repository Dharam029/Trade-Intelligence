"""Mirror check page — blueprint hero + discrepancy tiles + comparison table."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from trade_intel.analytics import (
    compute_mirror_comparison,
    format_pct,
    format_usd_compact,
)
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.charts import build_mirror_comparison_spec
from trade_intel.components import render_data_error_card
from trade_intel.constants import DEFAULT_CMD_CODE
from trade_intel.language import t
from trade_intel.period_ui import observation_status
from trade_intel.ui_state import load_active_dataset

start_year, end_year = st.session_state.year_range
years = list(range(int(start_year), int(end_year) + 1))
side_a = st.session_state.reporter_bloc
side_b = st.session_state.partner_bloc

ctx_a = load_active_dataset(
    data_mode=st.session_state.data_mode,
    reporter_label=side_a,
    partner_label=side_b,
    years=years,
)
ctx_b = load_active_dataset(
    data_mode=st.session_state.data_mode,
    reporter_label=side_b,
    partner_label=side_a,
    years=years,
)

observation_status(ctx_a)
observation_status(ctx_b)
if ctx_a.result is None or ctx_a.full_df is None:
    render_data_error_card(ctx_a)
elif ctx_b.result is None or ctx_b.full_df is None:
    render_data_error_card(ctx_b)
else:
    mirror_df = compute_mirror_comparison(
        side_a_df=ctx_a.full_df,
        side_b_df=ctx_b.full_df,
        side_a_codes=ctx_a.reporter_codes,
        side_b_codes=ctx_b.reporter_codes,
        years=years,
        cmd_code=DEFAULT_CMD_CODE,
    )

    direction = st.segmented_control(
        t("Flow direction"),
        options=["forward", "reverse"],
        default="forward",
        required=True,
        format_func=lambda v: f"{side_a} → {side_b}" if v == "forward" else f"{side_b} → {side_a}",
        key="mirror_direction",
    )

    if direction == "forward":
        sell_col, buy_col = "a_exports_usd", "b_imports_usd"
        gap_col, gap_pct_col = "forward_gap_usd", "forward_gap_pct"
        seller_lbl, buyer_lbl = side_a, side_b
    else:
        sell_col, buy_col = "b_exports_usd", "a_imports_usd"
        gap_col, gap_pct_col = "reverse_gap_usd", "reverse_gap_pct"
        seller_lbl, buyer_lbl = side_b, side_a

    yr_labels = [str(int(y)) for y in mirror_df["year"].tolist()]
    sell_vals = [None if pd.isna(v) else float(v) for v in mirror_df[sell_col].tolist()]
    buy_vals = [None if pd.isna(v) else float(v) for v in mirror_df[buy_col].tolist()]

    usable = mirror_df.loc[mirror_df[gap_col].notna()]
    if not usable.empty:
        latest = usable.sort_values("year").iloc[-1]
        lyr = str(int(latest["year"]))
        v_sell, v_buy = latest[sell_col], latest[buy_col]
        v_gap, v_gap_pct = latest[gap_col], latest[gap_pct_col]
    else:
        lyr, v_sell, v_buy, v_gap, v_gap_pct = str(end_year), float("nan"), float("nan"), float("nan"), float("nan")

    pair_ticks = [
        {
            "state": (
                "complete"
                if pd.notna(r[gap_col])
                else "partial"
                if (pd.notna(r[sell_col]) or pd.notna(r[buy_col]))
                else "missing"
            )
        }
        for _, r in mirror_df.iterrows()
    ]

    render_blueprint_dashboard(
        title=f"Mirror check: {seller_lbl} → {buyer_lbl}",
        subtitle=(
            "Cross-check what the seller reports shipping against what the buyer "
            "reports receiving — without blending the two datasets."
        ),
        badge="DUAL AUDIT",
        hero={
            "kind": "trend",
            "title": "Seller report vs. buyer mirror report",
            "help": "Solid blue = seller's export declaration. Dashed gray = buyer's import declaration.",
            "legend": [
                {"label": f"{seller_lbl} reports selling", "color": "#2e6fff"},
                {"label": f"{buyer_lbl} reports buying", "color": "#b6b2a8"},
            ],
            "value": format_usd_compact(v_gap, signed=True),
            "chip": format_pct(v_gap_pct) if pd.notna(v_gap_pct) else "No match",
            "chipTone": "blue",
            "caption": f"{lyr} mirror gap (Seller − Buyer)",
            "labels": yr_labels,
            "primary": sell_vals,
            "secondary": buy_vals,
            "includeZero": True,
        },
        tiles=[
            {
                "kind": "bars",
                "title": f"{seller_lbl} sold · {lyr}",
                "help": "Exports reported by the selling side.",
                "value": format_usd_compact(v_sell),
                "chip": "FOB",
                "chipTone": "blue",
                "caption": "Seller declaration",
                "labels": yr_labels[-6:],
                "values": sell_vals[-6:],
            },
            {
                "kind": "bars",
                "title": f"{buyer_lbl} bought · {lyr}",
                "help": "Imports reported by the buying side.",
                "value": format_usd_compact(v_buy),
                "chip": "CIF",
                "chipTone": "muted",
                "caption": "Buyer mirror declaration",
                "labels": yr_labels[-6:],
                "values": buy_vals[-6:],
            },
            {
                "kind": "note",
                "title": "Why they differ",
                "help": "Common statistical reasons mirror records diverge.",
                "value": format_pct(v_gap_pct) if pd.notna(v_gap_pct) else "N/A",
                "chip": "Gap %",
                "chipTone": "muted",
                "caption": "Relative to buyer report",
                "note": "Shipping & insurance (CIF vs. FOB), year-end arrival timing, and goods routed via re-export hubs explain most gaps.",
            },
            {
                "kind": "ticks",
                "title": "Matched years",
                "help": "Years where both seller and buyer submitted usable reports.",
                "value": f"{len(usable)}/{len(mirror_df)}",
                "chip": "Both sides" if len(usable) == len(mirror_df) else "Partial",
                "chipTone": "positive" if len(usable) == len(mirror_df) else "blue",
                "caption": "Paired audit ticks",
                "ticks": pair_ticks,
                "footLeft": str(ctx_a.start_year),
                "footRight": str(ctx_a.end_year),
            },
        ],
        key=f"bp_mirror_{side_a}_{side_b}_{direction}_{start_year}_{end_year}",
    )

    with st.container(border=True):
        st.markdown("**"+t("Side-by-side comparison bars")+"**")
        st.caption("Deep blue = seller report · Soft blue = buyer mirror report (current USD)")
        st.echarts_chart(
            build_mirror_comparison_spec(mirror_df, side_a, side_b, direction=direction),
            height=300,
            alt=f"Mirror comparison bar chart for {seller_lbl} to {buyer_lbl}",
        )

    with st.container(border=True):
        st.markdown("**"+t("Mirror gap table")+"**")
        table_df = pd.DataFrame(
            {
                "Year": mirror_df["year"].astype(int),
                f"{seller_lbl} sold": mirror_df[sell_col].apply(format_usd_compact),
                f"{buyer_lbl} bought": mirror_df[buy_col].apply(format_usd_compact),
                "Gap (Sold − Bought)": mirror_df[gap_col].apply(
                    lambda v: format_usd_compact(v, signed=True)
                ),
                "Gap %": mirror_df[gap_pct_col].apply(format_pct),
                f"{side_a} status": mirror_df["a_coverage"],
                f"{side_b} status": mirror_df["b_coverage"],
            }
        )
        st.dataframe(
            table_df,
            hide_index=True,
            column_config={"Year": st.column_config.NumberColumn("Year", format="%d")},
            alt=f"Mirror gap table comparing {seller_lbl} and {buyer_lbl} reports by year",
        )
