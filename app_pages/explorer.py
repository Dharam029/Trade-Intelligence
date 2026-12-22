"""Explorer page — unified blueprint hero + 4-tile summary + table & exports."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from trade_intel.analytics import (
    build_research_brief_markdown,
    compute_annual_summary,
    compute_coverage_matrix,
    format_pct,
    format_usd_compact,
    get_latest_kpis,
)
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.charts import build_trade_balance_spec
from trade_intel.components import render_data_error_card, render_export_controls
from trade_intel.constants import DEFAULT_CMD_CODE, DEFAULT_FLOW_CODES
from trade_intel.language import t
from trade_intel.period_ui import observation_status
from trade_intel.ui_state import load_active_dataset

start_year, end_year = st.session_state.year_range
years = list(range(int(start_year), int(end_year) + 1))

ctx = load_active_dataset(
    data_mode=st.session_state.data_mode,
    reporter_label=st.session_state.reporter_bloc,
    partner_label=st.session_state.partner_bloc,
    years=years,
)
observation_status(ctx)

if ctx.result is None or ctx.full_df is None or ctx.filtered_df is None:
    render_data_error_card(ctx)
else:
    annual_df = compute_annual_summary(
        df=ctx.full_df,
        reporter_codes=ctx.reporter_codes,
        partner_codes=ctx.partner_codes,
        years=ctx.years,
        cmd_code=DEFAULT_CMD_CODE,
    )
    coverage_df = compute_coverage_matrix(
        df=ctx.full_df,
        reporter_codes=ctx.reporter_codes,
        partner_codes=ctx.partner_codes,
        years=ctx.years,
        cmd_code=DEFAULT_CMD_CODE,
    )
    kpis = get_latest_kpis(annual_df)
    latest_year = int(kpis["year"]) if kpis.get("year") is not None else ctx.end_year

    yr_labels = [str(int(y)) for y in annual_df["year"].tolist()]
    bal_list = [None if pd.isna(v) else float(v) for v in annual_df["trade_balance_usd"].tolist()]
    tot_list = [None if pd.isna(v) else float(v) for v in annual_df["total_trade_usd"].tolist()]

    usable_totals = annual_df.loc[annual_df["total_trade_usd"].notna()]
    if not usable_totals.empty:
        peak_row = usable_totals.loc[usable_totals["total_trade_usd"].idxmax()]
        peak_val = format_usd_compact(peak_row["total_trade_usd"])
        peak_yr = str(int(peak_row["year"]))
    else:
        peak_val, peak_yr = "N/A", "—"

    usable_bal = annual_df["trade_balance_usd"].dropna()
    avg_bal = float(usable_bal.mean()) if not usable_bal.empty else float("nan")
    tick_items = [
        {
            "state": (
                "complete"
                if str(cr["status"]) == "Complete"
                else "partial"
                if str(cr["status"]) == "Partial coverage"
                else "missing"
            )
        }
        for _, cr in coverage_df.iterrows()
    ]
    complete_count = int((coverage_df["status"] == "Complete").sum())
    total_slots = max(len(coverage_df), 1)
    bal_v = kpis.get("trade_balance_usd")
    bal_chip = (
        "Surplus"
        if pd.notna(bal_v) and float(bal_v) > 0
        else "Deficit"
        if pd.notna(bal_v) and float(bal_v) < 0
        else "N/A"
    )

    render_blueprint_dashboard(
        title="Bilateral trade explorer",
        subtitle=(
            f"Did {ctx.reporter_label} sell more or buy more against {ctx.partner_label}? "
            f"({ctx.start_year}–{ctx.end_year})"
        ),
        badge=f"{len(ctx.filtered_df)} OBS",
        hero={
            "kind": "trend",
            "title": f"Trade gap curve ({ctx.reporter_label} perspective)",
            "help": "Positive = sold more than bought (surplus). Negative = bought more (deficit).",
            "legend": [
                {"label": "Gap (Sold − Bought)", "color": "#2e6fff"},
                {"label": "Zero line (balanced)", "color": "#94a3b8"},
            ],
            "value": format_usd_compact(bal_v, signed=True),
            "chip": bal_chip,
            "chipTone": "positive" if bal_chip == "Surplus" else "blue",
            "caption": f"{latest_year} · Sold minus bought",
            "labels": yr_labels,
            "primary": bal_list,
            "secondary": [],
            "includeZero": True,
        },
        tiles=[
            {
                "kind": "bars",
                "title": "Peak combined year",
                "help": "Year with the largest combined exports + imports in the selected range.",
                "value": peak_val,
                "chip": peak_yr,
                "chipTone": "blue",
                "caption": "Highest annual trade",
                "labels": yr_labels[-6:],
                "values": tot_list[-6:],
            },
            {
                "kind": "note",
                "title": "Average annual gap",
                "help": "Mean exports minus imports across observed years.",
                "value": format_usd_compact(avg_bal, signed=True),
                "chip": f"{len(usable_bal)} yrs",
                "chipTone": "muted",
                "caption": "Observed average balance",
                "note": "A persistent deficit means more goods flowed in than out — not automatically good or bad on its own.",
            },
            {
                "kind": "note",
                "title": f"Latest exports · {latest_year}",
                "help": "Goods shipped out in the latest usable year.",
                "value": format_usd_compact(kpis.get("exports_usd")),
                "chip": format_pct(kpis.get("export_growth_pct")) if pd.notna(kpis.get("export_growth_pct")) else "—",
                "chipTone": "positive" if pd.notna(kpis.get("export_growth_pct")) else "muted",
                "caption": "Goods sold out",
                "note": f"Compared against {format_usd_compact(kpis.get('imports_usd'))} bought in during {latest_year}.",
            },
            {
                "kind": "ticks",
                "title": "Range completeness",
                "help": "Share of year/flow slots with complete reporting across the chosen period.",
                "value": f"{complete_count}/{len(coverage_df)}",
                "chip": f"{complete_count / total_slots * 100:.0f}%",
                "chipTone": "positive" if complete_count == len(coverage_df) else "blue",
                "caption": "Complete report slots",
                "ticks": tick_items,
                "footLeft": str(ctx.start_year),
                "footRight": str(ctx.end_year),
            },
        ],
        key=f"bp_explorer_{ctx.reporter_label}_{ctx.partner_label}_{ctx.start_year}_{ctx.end_year}",
    )

    with st.container(border=True):
        st.markdown(f"**Interactive balance bars ({ctx.reporter_label} perspective)**")
        st.caption("Deep blue = sold more (surplus) · Soft blue = bought more (deficit)")
        st.echarts_chart(
            build_trade_balance_spec(annual_df),
            height=280,
            alt=f"Annual trade balance bar chart for {ctx.reporter_label} vs {ctx.partner_label}",
        )

    with st.container(border=True):
        st.markdown("**"+t("Year-by-year numbers")+"**")
        st.caption("Yearly change (%) appears only when two back-to-back years share matching report completeness.")
        display_df = pd.DataFrame(
            {
                "Year": annual_df["year"].astype(int),
                "Sold (Exports)": annual_df["exports_usd"].apply(format_usd_compact),
                "Bought (Imports)": annual_df["imports_usd"].apply(format_usd_compact),
                "Combined total": annual_df["total_trade_usd"].apply(format_usd_compact),
                "Gap (Sold − Bought)": annual_df["trade_balance_usd"].apply(
                    lambda v: format_usd_compact(v, signed=True)
                ),
                "Sold change": annual_df["export_growth_pct"].apply(format_pct),
                "Bought change": annual_df["import_growth_pct"].apply(format_pct),
                "Export reports": annual_df.apply(
                    lambda r: (
                        (r["export_observed_pairs"] / r["expected_pairs"] * 100.0)
                        if r["expected_pairs"] > 0
                        else 0.0
                    ),
                    axis=1,
                ),
                "Import reports": annual_df.apply(
                    lambda r: (
                        (r["import_observed_pairs"] / r["expected_pairs"] * 100.0)
                        if r["expected_pairs"] > 0
                        else 0.0
                    ),
                    axis=1,
                ),
                "Status": annual_df["overall_coverage_status"],
            }
        )
        st.dataframe(
            display_df,
            hide_index=True,
            column_config={
                "Year": st.column_config.NumberColumn("Year", format="%d"),
                "Export reports": st.column_config.ProgressColumn(
                    "Export completeness", min_value=0.0, max_value=100.0, format="%.0f%%"
                ),
                "Import reports": st.column_config.ProgressColumn(
                    "Import completeness", min_value=0.0, max_value=100.0, format="%.0f%%"
                ),
            },
            alt=f"Year-by-year trade summary for {ctx.reporter_label} and {ctx.partner_label}",
        )

    with st.container(border=True):
        st.markdown("**"+t("Export data & research brief")+"**")
        export_metadata = {
            "frequency": "A",
            "product": "Asia Trade Intelligence",
            "version": "1.0.0",
            "source": ctx.result.source_label,
            "is_sample": ctx.result.is_sample,
            "retrieved_at": ctx.result.retrieved_at,
            "reporter_bloc": ctx.reporter_label,
            "reporter_codes": list(ctx.reporter_codes),
            "partner_bloc": ctx.partner_label,
            "partner_codes": list(ctx.partner_codes),
            "years": ctx.years,
            "commodity_code": DEFAULT_CMD_CODE,
            "flow_codes": list(DEFAULT_FLOW_CODES),
            "units": "Current US dollars (primaryValue)",
            "row_count": len(ctx.filtered_df),
            "query_params": ctx.result.query_params,
        }
        render_export_controls(
            filtered_df=ctx.filtered_df,
            reporter_label=ctx.reporter_label,
            partner_label=ctx.partner_label,
            years=ctx.years,
            metadata=export_metadata,
        )
        brief_bytes = build_research_brief_markdown(
            annual_df=annual_df,
            reporter_label=ctx.reporter_label,
            partner_label=ctx.partner_label,
            source_label=ctx.result.source_label,
            retrieved_at=ctx.result.retrieved_at,
            is_sample=ctx.result.is_sample,
            years=ctx.years,
        )
        st.download_button(
            label="Download research brief (Markdown)",
            icon=":material/description:",
            data=brief_bytes,
            file_name=(
                f"asia_trade_brief_{ctx.reporter_label}_{ctx.partner_label}_"
                f"{ctx.start_year}-{ctx.end_year}.md"
            ).lower().replace(" ", "_"),
            mime="text/markdown",
            width="content",
        )

    raw_expander = st.expander(
        f"Inspect normalised observations ({len(ctx.filtered_df)} rows)",
        icon=":material/table_chart:",
        on_change="rerun",
    )
    if raw_expander.open:
        with raw_expander:
            st.dataframe(
                ctx.filtered_df,
                hide_index=True,
                alt="Normalised underlying bilateral merchandise trade observations",
            )
