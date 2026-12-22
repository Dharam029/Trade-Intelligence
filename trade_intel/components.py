"""Reusable modern UI components for Asia Trade Intelligence."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pandas as pd
import streamlit as st

from trade_intel.analytics import (
    build_plain_english_summary,
    format_pct,
    format_usd_compact,
    prepare_export_csv_bytes,
    prepare_export_metadata_json,
)
from trade_intel.constants import (
    ASEAN_10_MEMBERS,
    ASEAN_TIMOR_LESTE_URL,
    CHINA_CODE,
    COMTRADE_API_DOCS_URL,
    COMTRADE_REFERENCE_URL,
    COMTRADE_SUBSCRIPTIONS_URL,
    GUIDE_IMAGE_PATH,
    INDIA_CODE,
    MODE_OFFLINE_DEMO,
    MODE_PUBLIC_PREVIEW,
    STATUS_COMPLETE,
    STATUS_NO_DATA,
    TIMOR_LESTE_CODE,
)
from trade_intel.language import t
from trade_intel.ui_state import (
    AppDataContext,
    switch_to_offline_demo,
    switch_to_public_preview,
)


def render_trade_guide_popover() -> None:
    """Compact plain-English glossary popover for users new to trade data."""
    with st.popover(t("Guide"), icon=":material/help:"):
        st.markdown("**Quick trade guide (no jargon)**")
        if GUIDE_IMAGE_PATH.exists():
            st.image(
                str(GUIDE_IMAGE_PATH),
                width="stretch",
                alt="Diagram of two countries exchanging parcels via blue export and amber import arrows",
            )
        st.markdown(
            """
- **Exports (Goods sold):** Physical products shipped *out* to another country.
- **Imports (Goods bought):** Physical products brought *in* from another country.
- **Total trade:** Everything sold + bought together — shows how big the relationship is.
- **Trade balance (Gap):** Goods sold minus goods bought.
  - **Surplus (+):** Sold more than bought.
  - **Deficit (−):** Bought more than sold.
- **ASEAN-10:** A group of 10 Southeast Asian nations (Brunei, Cambodia, Indonesia, Lao PDR, Malaysia, Myanmar, Philippines, Singapore, Thailand, Viet Nam).
- **Why India → China ≠ China → India?** Each country counts shipments slightly differently (shipping insurance, freight cost, arrival timing). We never blend the two sides together.
- **Data completeness (e.g., 8/10):** Shows how many expected countries sent in their report. Missing never means zero trade.
"""
        )


def render_takeaway_card(
    kpis: dict[str, Any],
    reporter_label: str,
    partner_label: str,
) -> None:
    """Render a calm, 1-sentence plain-English takeaway (clean inline typography)."""
    sentence = build_plain_english_summary(kpis, reporter_label, partner_label)
    st.markdown(f":material/lightbulb: {sentence}")


def render_source_badge(ctx: AppDataContext) -> None:
    """Render a compact status badge for the active data source."""
    if ctx.result is None:
        st.badge("Action needed", icon=":material/warning:", color="gray")
    elif ctx.result.is_sample:
        st.badge("Offline demo · Synthetic", icon=":material/science:", color="gray")
    elif ctx.data_mode == MODE_PUBLIC_PREVIEW:
        st.badge("Live · Public preview", icon=":material/cloud_done:", color="blue")
    else:
        st.badge("Live · Subscription API", icon=":material/verified:", color="blue")


def render_data_error_card(ctx: AppDataContext) -> None:
    """Render a calm, actionable error panel with one-click recovery buttons."""
    with st.container(border=True):
        st.error(
            ctx.error_message or "Could not load trade data for this selection.",
            title="Unable to load trade data",
            icon=":material/error:",
        )
        st.caption(
            "You can switch instantly to UN Comtrade's keyless public preview endpoint "
            "or explore the bundled synthetic fixture offline."
        )
        with st.container(horizontal=True):
            if ctx.data_mode != MODE_PUBLIC_PREVIEW:
                st.button(
                    "Use live public preview (no key)",
                    icon=":material/cloud_download:",
                    type="primary",
                    on_click=switch_to_public_preview,
                    key="recover_public_preview",
                )
            if ctx.data_mode != MODE_OFFLINE_DEMO:
                st.button(
                    "Open offline demo",
                    icon=":material/science:",
                    on_click=switch_to_offline_demo,
                    key="recover_offline_demo",
                )


def _metric_sparkline(series: pd.Series) -> list[float] | None:
    cleaned = pd.to_numeric(series, errors="coerce").dropna()
    if len(cleaned) < 2:
        return None
    return [float(v) for v in cleaned.tolist()]


def _format_delta(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return f"{format_pct(value)} YoY"


def render_kpi_row(
    kpis: dict[str, Any],
    annual_df: pd.DataFrame,
    reporter_label: str,
) -> None:
    """Render four minimal bordered KPI cards with plain-English labels and sparklines."""
    latest_year = kpis.get("year")
    year_label = str(int(latest_year)) if latest_year is not None else "N/A"
    overall_status = kpis.get("overall_coverage_status", STATUS_NO_DATA)
    exp_pairs = int(kpis.get("export_observed_pairs", 0))
    imp_pairs = int(kpis.get("import_observed_pairs", 0))
    expected_pairs = int(kpis.get("expected_pairs", 0))

    balance_val = kpis.get("trade_balance_usd")
    if pd.notna(balance_val):
        if float(balance_val) > 0:
            balance_label = "Sold more (surplus)"
        elif float(balance_val) < 0:
            balance_label = "Bought more (deficit)"
        else:
            balance_label = "Balanced"
    else:
        balance_label = "Unavailable"

    with st.grid(4, gap="medium"):
        st.metric(
            label=f"Goods sold (Exports) · {year_label}",
            value=format_usd_compact(kpis.get("exports_usd")),
            delta=_format_delta(kpis.get("export_growth_pct")),
            delta_description=(
                f"{exp_pairs}/{expected_pairs} reports" if expected_pairs else None
            ),
            chart_data=_metric_sparkline(annual_df["exports_usd"]),
            chart_type="area",
            border=True,
            height="stretch",
            help=(
                f"Products shipped from {reporter_label} to its partner in {year_label} "
                "(measured in US dollars of that year)."
            ),
        )
        st.metric(
            label=f"Goods bought (Imports) · {year_label}",
            value=format_usd_compact(kpis.get("imports_usd")),
            delta=_format_delta(kpis.get("import_growth_pct")),
            delta_description=(
                f"{imp_pairs}/{expected_pairs} reports" if expected_pairs else None
            ),
            chart_data=_metric_sparkline(annual_df["imports_usd"]),
            chart_type="area",
            border=True,
            height="stretch",
            help=(
                f"Products brought into {reporter_label} from its partner in {year_label} "
                "(measured in US dollars of that year)."
            ),
        )
        st.metric(
            label=f"Combined trade (Total) · {year_label}",
            value=format_usd_compact(kpis.get("total_trade_usd")),
            delta=_format_delta(kpis.get("total_trade_growth_pct")),
            delta_description=overall_status,
            chart_data=_metric_sparkline(annual_df["total_trade_usd"]),
            chart_type="bar",
            border=True,
            height="stretch",
            help=(
                "Goods sold + goods bought combined. Only shown when both numbers "
                "are available."
            ),
        )
        st.metric(
            label=f"Gap (Sold − Bought) · {year_label}",
            value=format_usd_compact(balance_val, signed=True),
            delta=balance_label,
            delta_color="off",
            chart_data=_metric_sparkline(annual_df["trade_balance_usd"]),
            chart_type="bar",
            border=True,
            height="stretch",
            help=(
                f"Also called the trade balance. Positive means {reporter_label} sold "
                "more than it bought (surplus). Negative means it bought more (deficit)."
            ),
        )

    if overall_status != STATUS_COMPLETE:
        st.warning(
            f"Only part of the data is in for {year_label}: "
            f"**{exp_pairs} of {expected_pairs}** export reports and "
            f"**{imp_pairs} of {expected_pairs}** import reports are available. "
            "Missing reports are left blank — they do **not** mean zero trade.",
            icon=":material/info:",
        )


def render_export_controls(
    filtered_df: pd.DataFrame,
    reporter_label: str,
    partner_label: str,
    years: Sequence[int],
    metadata: dict[str, Any],
) -> None:
    """Render minimal export controls for CSV observations and JSON metadata."""
    slug_reporter = reporter_label.lower().replace("-", "").replace(" ", "_")
    slug_partner = partner_label.lower().replace("-", "").replace(" ", "_")
    year_span = f"{min(years)}-{max(years)}" if years else "empty"
    base_name = f"asia_trade_{slug_reporter}_vs_{slug_partner}_{year_span}"

    csv_bytes = prepare_export_csv_bytes(filtered_df)
    meta_bytes = prepare_export_metadata_json(metadata)

    with st.container(horizontal=True):
        st.download_button(
            label=t("Download observations (CSV)"),
            icon=":material/download:",
            data=csv_bytes,
            file_name=f"{base_name}.csv",
            mime="text/csv",
            type="primary",
            disabled=filtered_df.empty,
            width="content",
        )
        st.download_button(
            label=t("Download metadata (JSON)"),
            icon=":material/data_object:",
            data=meta_bytes,
            file_name=f"{base_name}_metadata.json",
            mime="application/json",
            width="content",
        )
    st.caption(
        "Exports contain underlying bilateral observations and query provenance only. "
        "API subscription keys are never included."
    )


def render_methodology_content(ctx: AppDataContext) -> None:
    """Render methodology, indicator definitions, UN Comtrade codes, and caveats."""
    retrieved = ctx.result.retrieved_at if ctx.result else "Not loaded"
    source_label = ctx.result.source_label if ctx.result else ctx.data_mode

    with st.container(border=True):
        st.markdown("**"+t("Current query context")+"**")
        meta_rows = [
            {"Field": "Source", "Value": source_label},
            {"Field": "Retrieved / snapshot", "Value": retrieved},
            {"Field": "Perspective", "Value": f"{ctx.reporter_label} reporting trade with {ctx.partner_label}"},
            {"Field": "Period", "Value": f"{ctx.start_year}–{ctx.end_year} ({'monthly' if ctx.end_year > 9999 else 'annual'} goods trade)"},
            {"Field": "Commodity scope", "Value": "TOTAL (all merchandise combined)"},
            {"Field": "Units", "Value": "Current US dollars (primaryValue, nominal)"},
        ]
        st.table(pd.DataFrame(meta_rows), hide_index=True)

        if ctx.result and ctx.result.query_params:
            with st.expander("Query parameters", icon=":material/code:"):
                st.json(ctx.result.query_params)

    col_left, col_right = st.columns(2, gap="medium")
    with col_left, st.container(border=True, height="stretch"):
        st.markdown("**"+t("Indicator formulas")+"**")
        st.markdown(
            """
- **Total bilateral trade:** `X + M` (only when both flows are observed)
- **Trade balance:** `X - M` (positive = surplus from reporter's view)
- **YoY growth (%):** `(Value_t / Value_(t-1) - 1) × 100` (contiguous years, prior > 0, identical coverage)
- **Monthly** uses YYYYMM and compares consecutive months with matching coverage. YTD includes only months with both flows for every pair. A partial subtotal is never an annual figure.
- **Partner share (%):** `member value / observed group sum × 100`
- **Coverage ratio:** `observed usable pairs / expected pairs`
"""
        )

    with col_right, st.container(border=True, height="stretch"):
        st.markdown("**"+t("Missing data & mirror-statistics rules")+"**")
        st.markdown(
            """
- A missing API row is **not** zero trade — it stays blank (`NaN`).
- Only explicit numeric zeros returned by the source count as zero trade.
- Aggregates below expected coverage are labelled **Partial coverage**.
- One side's records are never blended with its partner's mirror records.
- Values are nominal **current USD**, not inflation-adjusted real growth.
"""
        )

    with st.container(border=True):
        st.markdown("**UN Comtrade reporting & partner codes**")
        st.caption(
            f"UN Comtrade trade-area codes can differ from UN M49 codes: India is "
            f"{INDIA_CODE} (vs. M49 356). Timor-Leste ({TIMOR_LESTE_CODE}) joined ASEAN "
            "on 26 October 2025 and is excluded from the fixed ASEAN-10 aggregate. ASEAN-11 begins November 2025 monthly and 2026 annually."
        )
        code_rows = [
            {t("Economy"): "India", "UN Comtrade code": INDIA_CODE, "Group": "Single economy"},
            {t("Economy"): "China", "UN Comtrade code": CHINA_CODE, "Group": "Single economy"},
            {t("Economy"):"Timor-Leste", "UN Comtrade code":TIMOR_LESTE_CODE,"Group":"ASEAN-11 only"},
            *[
                {t("Economy"): name, "UN Comtrade code": code, "Group": "ASEAN-10"}
                for code, name in ASEAN_10_MEMBERS.items()
            ],
        ]
        st.dataframe(
            pd.DataFrame(code_rows),
            hide_index=True,
            alt="UN Comtrade reporter and partner code reference table for India, China, and ASEAN-10",
        )

    st.caption(
        f"Official references: "
        f"[UN Comtrade API docs]({COMTRADE_API_DOCS_URL}) · "
        f"[Reference tables]({COMTRADE_REFERENCE_URL}) · "
        f"[Subscription tiers]({COMTRADE_SUBSCRIPTIONS_URL}) · "
        f"[Timor-Leste ASEAN admission (26 Oct 2025)]({ASEAN_TIMOR_LESTE_URL})"
    )


def _apply_session_key():
    from trade_intel.constants import MODE_SUBSCRIPTION_API
    from trade_intel.ui_state import clear_live_caches
    st.session_state.session_api_key = st.session_state.api_key_input.strip()
    clear_live_caches()
    st.session_state.data_mode = MODE_SUBSCRIPTION_API if st.session_state.session_api_key else MODE_PUBLIC_PREVIEW


def render_connection_settings():
    from trade_intel.ui_state import get_effective_api_key
    with st.container(border=True):
        st.markdown("**UN Comtrade API connection (optional)**")
        _, key_source = get_effective_api_key()
        st.caption(
            f"Current key status: **{key_source}**. Without a key, **Live (public preview)** "
            "queries UN Comtrade's official keyless preview endpoint (1 period per request, up to 500 rows)."
        )
        with st.container(horizontal=True, vertical_alignment="bottom"):
            st.text_input(
                "Session subscription key",
                type="password",
                value=st.session_state.session_api_key,
                placeholder="Paste UN Comtrade key (kept in this browser session only)",
                help="Stored only in browser session state; never written to disk, logs, or exports.",
                key="api_key_input",
            )
            st.button("Apply key",icon=":material/key:",type="primary",key="apply_api_key_btn",on_click=_apply_session_key)

        st.caption(
            "For persistent local setup, copy `.env.example` to `.env` and set "
            "`UN_COMTRADE_API_KEY=...`, or add it to `.streamlit/secrets.toml`."
        )

