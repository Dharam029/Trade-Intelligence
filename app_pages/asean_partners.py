"""ASEAN partners page — stepped blueprint funnel + concentration tiles + breakdown."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from trade_intel.analytics import (
    compute_annual_summary,
    compute_hhi_concentration,
    compute_member_coverage_grid,
    compute_partner_breakdown,
    format_pct,
    format_usd_compact,
    get_latest_kpis,
)
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.charts import (
    build_partner_breakdown_spec,
    build_partner_treemap_spec,
)
from trade_intel.components import render_data_error_card
from trade_intel.constants import DEFAULT_CMD_CODE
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

group = next((x for x in (ctx.reporter_label,ctx.partner_label) if x.startswith("ASEAN")),None)
asean_involved = group is not None

if not asean_involved:
    with st.container(border=True):
        st.info(
            "Select **ASEAN-10 or ASEAN-11** as either the reporting group or trading partner "
            "to inspect member rankings, stepped funnels, and HHI concentration.",
            title="ASEAN group not selected",
            icon=":material/public:",
        )
        with st.container(horizontal=True):
            st.button(
                "Inspect ASEAN-10 → India",
                icon=":material/arrow_forward:",
                type="primary",
                on_click=set_corridor,
                args=("ASEAN-10", "India"),
                key="asean_quick_india",
            )
            st.button(
                "Inspect ASEAN-10 → China",
                icon=":material/arrow_forward:",
                on_click=set_corridor,
                args=("ASEAN-10", "China"),
                key="asean_quick_china",
            )
elif ctx.result is None or ctx.full_df is None or ctx.filtered_df is None:
    render_data_error_card(ctx)
else:
    annual_df = compute_annual_summary(
        df=ctx.full_df,
        reporter_codes=ctx.reporter_codes,
        partner_codes=ctx.partner_codes,
        years=ctx.years,
        cmd_code=DEFAULT_CMD_CODE,
    )
    kpis = get_latest_kpis(annual_df)
    default_year = int(kpis["year"]) if kpis.get("year") in years else years[-1]

    selected_year = st.selectbox(
        t("Comparison year"),
        options=years,
        index=years.index(default_year),
        key="asean_selected_year",
    )

    breakdown_df, group_axis = compute_partner_breakdown(
        df=ctx.full_df,
        reporter_codes=ctx.reporter_codes,
        partner_codes=ctx.partner_codes,
        year=int(selected_year),
        cmd_code=DEFAULT_CMD_CODE,
    )
    hhi_info = compute_hhi_concentration(breakdown_df, value_col="total_trade_usd")
    observed_df = breakdown_df.loc[breakdown_df["total_trade_usd"].notna()].copy()

    funnel_stages = [
        {
            "label": str(row["economy_name"]).replace(" Darussalam", ""),
            "value": float(row["total_trade_usd"]),
            "display": format_usd_compact(row["total_trade_usd"]),
        }
        for _, row in observed_df.head(6).iterrows()
    ]
    top_segments = [
        {
            "label": str(row["economy_name"]).replace(" Darussalam", ""),
            "share": float(row["total_share_pct"]),
            "display": format_pct(row["total_share_pct"], signed=False),
        }
        for _, row in observed_df.dropna(subset=["total_share_pct"]).head(4).iterrows()
    ]
    other_share = max(0.0, 100.0 - sum(s["share"] for s in top_segments))
    if top_segments and other_share > 0.1:
        top_segments.append({"label": "Other", "share": other_share, "display": f"{other_share:.1f}%"})

    member_ticks = [
        {
            "state": (
                "complete"
                if str(row["coverage_status"]) == "Complete"
                else "partial"
                if str(row["coverage_status"]) == "Partial coverage"
                else "missing"
            )
        }
        for _, row in breakdown_df.iterrows()
    ]
    obs_total_sum = observed_df["total_trade_usd"].sum(min_count=1)
    perspective_note = (
        f"Each {group} member reporting trade with {ctx.partner_label}"
        if group_axis == "reporter"
        else f"{ctx.reporter_label} reporting trade with each {group} partner"
    )

    render_blueprint_dashboard(
        title=f"Southeast Asia ({group}) comparison",
        subtitle=f"{perspective_note} · {selected_year} · Current US dollars",
        badge=f"{hhi_info['observed_members']}/{hhi_info['total_members']} REPORTED",
        hero={
            "kind": "funnel",
            "title": f"Top economies stepped ranking ({selected_year})",
            "help": "Each hatched blue bar steps down proportionally to total bilateral trade.",
            "legend": [
                {"label": "Combined trade (Sold + Bought)", "color": "#1d47c8"},
                {"label": "Sloped drop-off connector", "color": "#dbe5ff"},
            ],
            "value": format_usd_compact(obs_total_sum),
            "chip": f"{len(observed_df)} observed",
            "chipTone": "blue",
            "caption": f"Observed {group} sum",
            "stages": funnel_stages,
        },
        tiles=[
            {
                "kind": "note",
                "title": "Concentration (HHI)",
                "help": "0–10,000 index: <1,500 diversified, 1,500–2,500 moderate, >2,500 highly concentrated.",
                "value": f"{hhi_info['hhi']:,.0f}" if pd.notna(hhi_info["hhi"]) else "N/A",
                "chip": hhi_info["label"],
                "chipTone": "positive" if hhi_info["label"] == "Diversified" else "blue",
                "caption": f"On {hhi_info['observed_members']}/{hhi_info['total_members']} observed members",
                "note": "Measures whether trade relies heavily on one or two countries or spreads evenly.",
            },
            {
                "kind": "stack",
                "title": "Share breakdown",
                "help": f"Observed share of group total for leading {group} members.",
                "value": format_pct(hhi_info["top_1_share_pct"], signed=False),
                "chip": hhi_info["top_1_name"],
                "chipTone": "blue",
                "caption": "Largest single country",
                "segments": top_segments,
            },
            {
                "kind": "note",
                "title": "Top 3 share",
                "help": f"Combined share of the three largest observed {group} economies.",
                "value": format_pct(hhi_info["top_3_share_pct"], signed=False),
                "chip": "Top 3",
                "chipTone": "muted",
                "caption": "Combined concentration",
                "note": "If the top 3 hold over 70%, supply-chain shifts in those hubs strongly affect the whole bloc.",
            },
            {
                "kind": "ticks",
                "title": "Countries reporting",
                "help": f"One tick per {group} member economy. Gray ticks are missing reports.",
                "value": f"{hhi_info['observed_members']}/{hhi_info['total_members']}",
                "chip": "Partial" if hhi_info["is_partial"] else "Complete",
                "chipTone": "blue" if hhi_info["is_partial"] else "positive",
                "caption": f"Reporting in {selected_year}",
                "ticks": member_ticks,
                "footLeft": "1",
                "footRight": str(len(breakdown_df)),
            },
        ],
        key=f"bp_asean_{ctx.reporter_label}_{ctx.partner_label}_{selected_year}",
    )

    col_bars, col_tree = st.columns([1.25, 1.0], gap="medium")
    with col_bars, st.container(border=True, height="stretch"):
        st.markdown(f"**Goods sold vs. bought by country ({selected_year})**")
        st.caption(f"{perspective_note} · Deep blue = sold, Soft blue = bought")
        st.echarts_chart(
            build_partner_breakdown_spec(breakdown_df),
            height=340,
            alt=f"Exports and imports across {group} economies in {selected_year}",
        )

    with col_tree, st.container(border=True, height="stretch"):
        st.markdown(f"**Trade share map ({selected_year})**")
        st.caption("Bigger tile = larger share of observed group trade")
        st.echarts_chart(
            build_partner_treemap_spec(breakdown_df),
            height=340,
            alt=f"Treemap of {group} country shares of observed trade in {selected_year}",
        )

    with st.container(border=True):
        st.markdown(f"**Member ranking & shares ({selected_year})**")
        st.caption("Share denominator = sum of observed members. Missing members remain listed with No data.")
        table_df = pd.DataFrame(
            {
                "Country": breakdown_df["economy_name"],
                "Sold (Exports)": breakdown_df["exports_usd"].apply(format_usd_compact),
                "Bought (Imports)": breakdown_df["imports_usd"].apply(format_usd_compact),
                "Combined total": breakdown_df["total_trade_usd"].apply(format_usd_compact),
                "Gap (Sold − Bought)": breakdown_df["trade_balance_usd"].apply(
                    lambda v: format_usd_compact(v, signed=True)
                ),
                "Share of group": breakdown_df["total_share_pct"],
                "Status": breakdown_df["coverage_status"],
            }
        )
        st.dataframe(
            table_df,
            hide_index=True,
            column_config={
                "Share of group": st.column_config.ProgressColumn(
                    "Share of group", min_value=0.0, max_value=100.0, format="%.1f%%"
                )
            },
            alt=f"Ranked {group} member trade table for {selected_year}",
        )

    with st.container(border=True):
        st.markdown("**"+t("Which countries reported each year?")+"**")
        st.caption("**X & M** = Both reported · **X only** = Sold only · **M only** = Bought only · **Missing** = Not reported yet")
        grid_df = compute_member_coverage_grid(
            df=ctx.full_df,
            reporter_codes=ctx.reporter_codes,
            partner_codes=ctx.partner_codes,
            years=ctx.years,
            cmd_code=DEFAULT_CMD_CODE,
        )
        st.dataframe(
            grid_df,
            hide_index=True,
            alt=f"{group} member by year reporting availability table",
        )
