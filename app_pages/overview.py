"""Overview page — Pocket Blueprint design system across hero + 4-tile row."""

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
from trade_intel.charts import build_annual_trend_spec
from trade_intel.components import (
    render_data_error_card,
    render_source_badge,
    render_takeaway_card,
)
from trade_intel.constants import (
    DEFAULT_CMD_CODE,
    FEATURED_CORRIDORS,
    GUIDE_IMAGE_PATH,
    HERO_IMAGE_PATH,
)
from trade_intel.language import t
from trade_intel.period_ui import observation_status
from trade_intel.ui_state import load_active_dataset, set_corridor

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
    with st.container(horizontal=True, vertical_alignment="center"):
        st.subheader(f"{ctx.reporter_label} → {ctx.partner_label}", anchor=False)
        render_source_badge(ctx)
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

    # Prepare clean JSON-safe series for the blueprint sketch-to-reality reveal
    yr_labels = [str(int(y)) for y in annual_df["year"].tolist()]
    exp_list = [None if pd.isna(v) else float(v) for v in annual_df["exports_usd"].tolist()]
    imp_list = [None if pd.isna(v) else float(v) for v in annual_df["imports_usd"].tolist()]
    exp_v = kpis.get("exports_usd")
    imp_v = kpis.get("imports_usd")
    bal_v = kpis.get("trade_balance_usd")
    tot_v = kpis.get("total_trade_usd")
    sum_mix = (
        (float(exp_v) + float(imp_v))
        if (pd.notna(exp_v) and pd.notna(imp_v) and (float(exp_v) + float(imp_v)) > 0)
        else float("nan")
    )
    exp_share = (float(exp_v) / sum_mix * 100.0) if sum_mix > 0 else None
    imp_share = (float(imp_v) / sum_mix * 100.0) if sum_mix > 0 else None

    # Tick marks for completeness across each year × flow (compact, crisp, zero ugly squares)
    tick_items = []
    for _, cr in coverage_df.iterrows():
        st_lbl = str(cr["status"])
        tick_items.append(
            {
                "state": (
                    "complete"
                    if st_lbl == "Complete"
                    else "partial"
                    if st_lbl == "Partial coverage"
                    else "missing"
                )
            }
        )

    exp_p = int(kpis.get("export_observed_pairs", 0))
    imp_p = int(kpis.get("import_observed_pairs", 0))
    exp_tot = int(kpis.get("expected_pairs", 0))
    gap_label = (
        "Surplus"
        if pd.notna(bal_v) and float(bal_v) > 0
        else "Deficit"
        if pd.notna(bal_v) and float(bal_v) < 0
        else "N/A"
    )
    tot_chip = (
        f"↗ {format_pct(kpis.get('total_trade_growth_pct'))}"
        if pd.notna(kpis.get("total_trade_growth_pct"))
        else str(kpis.get("overall_coverage_status", "No data"))
    )

    render_blueprint_dashboard(
        title=f"{ctx.reporter_label} → {ctx.partner_label}",
        subtitle=(
            f"{'Synthetic example for' if ctx.result.is_sample else 'Official records reported by'} {ctx.reporter_label} · "
            f"{ctx.start_year}–{ctx.end_year} · Physical goods in current USD"
        ),
        badge="DEMO FIXTURE" if ctx.result.is_sample else "LIVE COMTRADE",
        hero={
            "kind": "trend",
            "title": "Combined bilateral trade trend",
            "help": "Solid blue = goods sold (exports). Dashed gray = goods bought (imports).",
            "legend": [
                {"label": "Sold (Exports)", "color": "#2e6fff"},
                {"label": "Bought (Imports)", "color": "#b6b2a8"},
            ],
            "value": format_usd_compact(tot_v),
            "chip": tot_chip,
            "chipTone": "positive" if pd.notna(kpis.get("total_trade_growth_pct")) else "blue",
            "caption": f"{latest_year} · {kpis.get('overall_coverage_status', 'No data')}",
            "labels": yr_labels,
            "primary": exp_list,
            "secondary": imp_list,
            "includeZero": True,
        },
        tiles=[
            {
                "kind": "bars",
                "title": f"Goods sold · {latest_year}",
                "help": f"Exports shipped out from {ctx.reporter_label} to {ctx.partner_label}.",
                "value": format_usd_compact(exp_v),
                "chip": format_pct(kpis.get("export_growth_pct")) if pd.notna(kpis.get("export_growth_pct")) else f"{exp_p}/{exp_tot}",
                "chipTone": "positive" if pd.notna(kpis.get("export_growth_pct")) else "muted",
                "caption": "Annual exports trajectory",
                "labels": yr_labels[-6:],
                "values": exp_list[-6:],
            },
            {
                "kind": "bars",
                "title": f"Goods bought · {latest_year}",
                "help": f"Imports brought into {ctx.reporter_label} from {ctx.partner_label}.",
                "value": format_usd_compact(imp_v),
                "chip": format_pct(kpis.get("import_growth_pct")) if pd.notna(kpis.get("import_growth_pct")) else f"{imp_p}/{exp_tot}",
                "chipTone": "blue" if pd.notna(kpis.get("import_growth_pct")) else "muted",
                "caption": "Annual imports trajectory",
                "labels": yr_labels[-6:],
                "values": imp_list[-6:],
            },
            {
                "kind": "stack" if sum_mix > 0 else "note",
                "note": "Shares require both flows and a positive total.",
                "title": f"Trade mix · {latest_year}",
                "help": "Share of combined bilateral trade split between exports and imports.",
                "value": format_usd_compact(bal_v, signed=True),
                "chip": gap_label,
                "chipTone": "positive" if gap_label == "Surplus" else "muted",
                "caption": "Gap = Sold minus Bought",
                "segments": [
                    {"label": "Sold (Exports)", "share": exp_share, "display": f"{exp_share:.0f}%"},
                    {"label": "Bought (Imports)", "share": imp_share, "display": f"{imp_share:.0f}%"},
                ] if sum_mix > 0 else [],
            },
            {
                "kind": "ticks",
                "title": "Data completeness",
                "help": "Each vertical tick is one year/flow report. Missing reports are never zero.",
                "value": f"{exp_p + imp_p}/{exp_tot * 2}",
                "chip": str(kpis.get("overall_coverage_status", "No data")),
                "chipTone": "positive" if kpis.get("overall_coverage_status") == "Complete" else "blue",
                "caption": f"{latest_year} reports received",
                "ticks": tick_items,
                "footLeft": str(ctx.start_year),
                "footRight": str(ctx.end_year),
            },
        ],
        key=f"bp_overview_{ctx.reporter_label}_{ctx.partner_label}_{ctx.start_year}_{ctx.end_year}",
    )

    if ctx.result.is_sample:
        st.warning(
            "Viewing **synthetic demo data** — switch **Data source** to "
            "**Live (public preview)** for real official UN Comtrade statistics.",
            icon=":material/science:",
        )

    # Secondary crisp card pairing plain-English summary + light Asia trade map + quick actions
    with st.container(border=True):
        s_left, s_right = st.columns([1.3, 1.0], vertical_alignment="center", gap="large")
        with s_left:
            render_source_badge(ctx)
            render_takeaway_card(kpis, ctx.reporter_label, ctx.partner_label)
            brief_bytes = build_research_brief_markdown(
                annual_df=annual_df,
                reporter_label=ctx.reporter_label,
                partner_label=ctx.partner_label,
                source_label=ctx.result.source_label,
                retrieved_at=ctx.result.retrieved_at,
                is_sample=ctx.result.is_sample,
                years=ctx.years,
            )
            with st.container(horizontal=True, gap="small"):
                st.download_button(
                    "Export brief (MD)",
                    icon=":material/description:",
                    data=brief_bytes,
                    file_name=f"trade_brief_{ctx.reporter_label}_{ctx.partner_label}_{latest_year}.md".lower().replace(" ", "_"),
                    mime="text/markdown",
                    type="primary",
                    width="content",
                )
                st.page_link("app_pages/explorer.py", label="Explorer", icon=":material/query_stats:")
                st.page_link("app_pages/mirror_check.py", label="Mirror check", icon=":material/compare_arrows:")
        with s_right:
            if HERO_IMAGE_PATH.exists():
                st.image(
                    str(HERO_IMAGE_PATH),
                    width="stretch",
                    alt="Minimal map illustrating shipping and trade routes linking India, China, and Southeast Asia",
                )

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            with st.container(gap=None):
                st.markdown("**"+t("Interactive annual chart")+"**")
                st.caption("Hover any year for exact dollar amounts or toggle Line / Bars")
            trend_mode = st.segmented_control(
                "View",
                options=["line", "bar"],
                default="line",
                required=True,
                label_visibility="collapsed",
                format_func={"line":t("Line"),"bar":t("Bars")}.__getitem__,
                key="overview_trend_mode",
            )
        st.echarts_chart(
            build_annual_trend_spec(annual_df, view_mode=trend_mode),
            height=290,
            alt=(
                f"Interactive annual chart comparing exports and imports between "
                f"{ctx.reporter_label} and {ctx.partner_label}"
            ),
        )

    with st.expander("New to trade data? 30-second visual guide", icon=":material/school:"):
        guide_img_col, guide_steps_col = st.columns([0.9, 1.4], vertical_alignment="center", gap="large")
        with guide_img_col:
            if GUIDE_IMAGE_PATH.exists():
                st.image(
                    str(GUIDE_IMAGE_PATH),
                    width="stretch",
                    alt="Two warehouses exchanging parcels: blue arrow for exports, amber arrow for imports",
                )
        with guide_steps_col:
            st.markdown("**1. Exports vs. imports** — Goods shipped out (sold) vs. brought in (bought).")
            st.markdown("**2. Surplus vs. deficit** — Positive gap means sold more; negative means bought more.")
            st.markdown("**3. Mirror check** — Compare both sides' records to spot real reporting gaps.")
            st.markdown("**4. Missing ≠ zero** — Unreported ticks mean data hasn't arrived yet.")

# Clean paper-white corridor directory
st.subheader(t("Browse trade corridors"), anchor=False)
st.caption("Select any corridor to redraw the blueprint dashboard with its official figures.")

with st.grid(3, gap="medium"):
    for corridor in FEATURED_CORRIDORS:
        is_active = (
            corridor["reporter"] == ctx.reporter_label
            and corridor["partner"] == ctx.partner_label
        )
        with st.container(border=True, height="stretch"):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.badge(corridor["tag"], color="blue" if is_active else "gray")
                if is_active:
                    st.caption("Active")
            st.markdown(f"**{corridor['reporter']} → {corridor['partner']}**")
            st.caption(corridor["summary"])
            st.button(
                "Viewing now" if is_active else "Inspect corridor",
                icon=":material/check:" if is_active else ":material/arrow_forward:",
                type="primary" if is_active else "secondary",
                disabled=is_active,
                width="stretch",
                key=f"corridor_{corridor['id']}",
                on_click=set_corridor,
                args=(corridor["reporter"], corridor["partner"]),
            )
