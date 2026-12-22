"""Methodology page — blueprint data pipeline hero + connection settings + reference."""

from __future__ import annotations

import streamlit as st

from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.components import (
    render_connection_settings,
    render_methodology_content,
)
from trade_intel.period_ui import observation_status
from trade_intel.ui_state import (
    load_active_dataset,
)

start_year, end_year = st.session_state.year_range
years = list(range(int(start_year), int(end_year) + 1))

ctx = load_active_dataset(
    data_mode=st.session_state.data_mode,
    reporter_label=st.session_state.reporter_bloc,
    partner_label=st.session_state.partner_bloc,
    years=years,
)
observation_status(ctx)

raw_count = ctx.result.record_count if ctx.result else 0
filtered_count = len(ctx.filtered_df) if ctx.filtered_df is not None else 0
usable_count = (
    int(ctx.filtered_df["trade_value_usd"].notna().sum())
    if ctx.filtered_df is not None
    else 0
)

render_blueprint_dashboard(
    title="Methodology & data pipeline",
    subtitle="How official UN Comtrade records become explainable indicators — nothing hidden.",
    badge="TRANSPARENT SPEC",
    hero={
        "kind": "funnel",
        "title": "Active data pipeline stages",
        "help": "Shows how raw UN Comtrade rows flow through validation before computing KPIs.",
        "legend": [
            {"label": "Records preserved through each stage", "color": "#1d47c8"},
            {"label": "Strict schema & NaN rules", "color": "#dbe5ff"},
        ],
        "value": f"{usable_count} rows",
        "chip": "Validated",
        "chipTone": "positive",
        "caption": "Current selection",
        "stages": [
            {"label": "1. Retrieved", "value": raw_count, "display": str(raw_count)},
            {"label": "2. Filtered", "value": filtered_count, "display": str(filtered_count)},
            {"label": "3. Usable values", "value": usable_count, "display": str(usable_count)},
            {"label": "4. Years", "value": len(years), "display": str(len(years))},
        ],
    },
    tiles=[
        {
            "kind": "note",
            "title": "Commodity scope",
            "help": "MVP aggregates all physical merchandise goods.",
            "value": "TOTAL",
            "chip": "HS goods",
            "chipTone": "blue",
            "caption": "Annual C/A/HS",
            "note": "Services and product-level HS-6 tariffs are intentionally excluded from this MVP.",
        },
        {
            "kind": "note",
            "title": "India area code",
            "help": "UN Comtrade uses a different code for India than UN M49.",
            "value": "699",
            "identifier": True,
            "chip": "≠ M49 356",
            "chipTone": "muted",
            "caption": "China is 156",
            "note": "Always use UN Comtrade reference tables when calling the API.",
        },
        {
            "kind": "note",
            "title": "Historical bloc",
            "help": "Timor-Leste (626) joined ASEAN on 26 Oct 2025.",
            "value": "ASEAN-10",
            "chip": "Since 2015",
            "chipTone": "blue",
            "caption": "Fixed comparison",
            "note": "Timor-Leste is excluded from the fixed historical aggregate so totals stay comparable.",
        },
        {
            "kind": "note",
            "title": "Valuation basis",
            "help": "Nominal current-dollar values as submitted by national agencies.",
            "value": "USD",
            "chip": "Current",
            "chipTone": "muted",
            "caption": "Not inflation-adjusted",
            "note": "Do not describe nominal current-dollar changes as real volume growth.",
        },
    ],
    key=f"bp_methodology_{raw_count}_{filtered_count}",
)

render_connection_settings()
render_methodology_content(ctx)
