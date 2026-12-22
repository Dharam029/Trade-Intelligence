"""Shared calendar, publication coverage and monthly reporting views."""

import calendar
from datetime import date

import pandas as pd
import streamlit as st

from trade_intel.analytics import (
    compute_mirror_comparison,
    compute_partner_breakdown,
    format_usd_compact,
)
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.components import (
    render_data_error_card,
    render_export_controls,
    render_methodology_content,
)
from trade_intel.comtrade_client import ComtradeError
from trade_intel.constants import (
    BLOCS,
    ECONOMY_NAMES,
    MODE_OFFLINE_DEMO,
    MODE_SUBSCRIPTION_API,
    STATUS_COMPLETE,
)
from trade_intel.language import t, tr
from trade_intel.periods import (
    allowed_periods,
    monthly_summary,
    published_periods,
    year_to_date,
)
from trade_intel.ui_state import (
    cached_catalog,
    cached_load_sample,
    get_effective_api_key,
    load_active_dataset,
)


def period_label(period):
    return (
        str(period)
        if period < 10000
        else f"{calendar.month_abbr[period % 100]} {period // 100}"
    )


def calendar_controls(frequency_column):
    state = st.session_state
    offline = state.data_mode == MODE_OFFLINE_DEMO
    expanded = "ASEAN-11" in (state.reporter_bloc, state.partner_bloc)
    options = ["Annual", "Monthly"] if not offline else ["Annual"]
    if offline and state.get("frequency") == "Monthly":
        state.frequency = "Annual"
    frequency = frequency_column.segmented_control(
        t("Frequency"), options,format_func=t, default="Annual", required=True, key="frequency", width="stretch"
    )
    freq = "M" if frequency == "Monthly" else "A"
    eligible = allowed_periods(date.today(), freq, expanded)
    if not eligible:
        st.info(
            "ASEAN-11 starts in November 2025 for monthly data and in 2026 for full years. Select Monthly or ASEAN-10."
        )
        return None
    index, checked, error = {}, None, None
    if offline:
        available = {int(row["period"]) for row in cached_load_sample()["records"]}
        eligible = sorted(available.intersection(eligible))
        if not eligible:
            st.info("The synthetic example covers historical ASEAN-10 only.")
            return None
    elif state.data_mode == MODE_SUBSCRIPTION_API and not get_effective_api_key()[0]:
        error = "Choose public preview or supply a key."
    else:
        try:
            with st.spinner(tr("Checking UN Comtrade releases...", "\u6b63\u5728\u67e5\u8be2\u8054\u5408\u56fd\u8d38\u6613\u6570\u636e...", "\u6b63\u5728\u67e5\u8a62\u806f\u5408\u570b\u8cbf\u6613\u8cc7\u6599...")):
                index, checked = cached_catalog(freq)
        except ComtradeError as exc:
            error = str(exc)
    reporters = BLOCS[state.reporter_bloc]
    published = published_periods(index, reporters, eligible)
    # A release in another economy must not be presented as this reporter's latest.
    global_periods = published_periods(index, ECONOMY_NAMES, eligible)
    if checked and not global_periods:
        error = "No relevant publication records returned."
    if global_periods:
        eligible = [p for p in eligible if p <= global_periods[-1]]
    if freq == "A":
        low, high = eligible[0], eligible[-1]
        if low == high:
            start = end = low
            st.caption(f"Annual period · {high}")
        else:
            start, end = st.slider(
                t("Years"),
                low,
                high,
                (max(low, high - 2), high),
                key=f"annual_{low}_{high}_{offline}",
            )
        state.year_range = (start, end)
        periods = list(range(start, end + 1))
    else:
        years = sorted({p // 100 for p in eligible}, reverse=True)
        default = published[-1] // 100 if published else years[0]
        year_col, month_col = st.columns([0.85, 1.15])
        year = year_col.selectbox(
            t("Year"), years, index=years.index(default), key=f"monthly_year_{expanded}"
        )
        choices = [p for p in eligible if p // 100 == year]
        reported = sorted(set(choices).intersection(published))
        endpoint = month_col.selectbox(
            t("Through month"),
            choices,
            index=choices.index(reported[-1]) if reported else len(choices) - 1,
            format_func=period_label,
            key=f"through_{year}_{expanded}_{state.reporter_bloc}",
        )
        periods = [p for p in choices if p <= endpoint]
    return freq, periods, index, checked, error, published


def publication_panel(selection):
    freq, periods, index, checked, error, published = selection
    if st.session_state.data_mode == MODE_OFFLINE_DEMO:
        st.info(
            t("Synthetic annual example · No live observations or publication checks.")
        )
        return
    if "ASEAN-11" in (st.session_state.reporter_bloc, st.session_state.partner_bloc):
        st.caption(
            "ASEAN-11 includes Timor-Leste from November 2025 monthly and 2026 annually. Historical ASEAN-10 stays fixed."
        )
    if error or not checked:
        st.warning(
            "Publication check unavailable. Calendar limits are shown. Only returned observations will be counted."
        )
        with st.expander("Availability request details"):
            st.write(error)
        return
    reporters = BLOCS[st.session_state.reporter_bloc]
    period = periods[-1]
    n = sum(period in index[c] for c in reporters)
    latest = period_label(published[-1]) if published else "No release listed"
    st.caption(
        f"{t('Latest reporter release')} · {latest}   |   {period_label(period)} · {n}/{len(reporters)} {t('reporters listed')}   |   {t('Availability checked')} · {checked}"
    )
    with st.expander(t("Publication calendar · India, China and all 11 ASEAN economies")):
        eligible = allowed_periods(date.today(), freq)
        rows = []
        for code, name in ECONOMY_NAMES.items():
            available = sorted(index[code].intersection(eligible))
            rows.append(
                {
                    t("Economy"): name,
                    t("Latest release period"): period_label(available[-1])
                    if available
                    else t("Not listed"),
                    **{
                        period_label(p): t("Published")
                        if p in index[code]
                        else t("Not listed")
                        for p in periods
                    },
                }
            )
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        st.caption(
            "Dataset releases do not guarantee observations for both flows and every partner. Complete refers to coverage. Releases can be revised."
        )


def observation_status(ctx):
    refresh_key = f"last_refresh_{ctx.data_mode}_{ctx.reporter_label}_{ctx.partner_label}_{ctx.start_year}_{ctx.end_year}"
    if ctx.result is None:
        previous = st.session_state.get(refresh_key)
        if previous:
            st.warning(
                f"Refresh failed. The last successful retrieval for this selection was {previous}."
            )
        return
    if ctx.result.is_sample:
        return
    st.session_state[refresh_key] = ctx.result.retrieved_at
    frame = ctx.filtered_df
    valid = frame.loc[frame.trade_value_usd.notna()]
    if valid.empty:
        st.warning(
            f"No usable bilateral observations in this selection. Retrieved {ctx.result.retrieved_at}."
        )
        return
    latest = int(valid.year.max())
    rows = valid[valid.year == latest]
    expected = len(ctx.reporter_codes) * len(ctx.partner_codes) * 2
    st.caption(
        f"{ctx.reporter_label} · Latest observed · {period_label(latest)}  |  {rows.reporter_code.nunique()}/{len(ctx.reporter_codes)} reporters  |  {len(rows)}/{expected} pair-flow observations  |  Refreshed · {ctx.result.retrieved_at} (oldest cached batch)"
    )
    counts = valid.groupby("year").size()
    complete = counts[counts == expected]
    if latest != ctx.end_year or len(rows) != expected:
        last_full = (
            period_label(int(complete.index.max()))
            if not complete.empty
            else "none in this window"
        )
        st.caption(f"Last period with both flows for every pair · {last_full}")
        st.warning(
            f"{period_label(ctx.end_year)} is missing or partially covered. Check individual periods before comparing totals."
        )


def render_monthly(page, periods):
    state = st.session_state
    ctx = load_active_dataset(
        state.data_mode, state.reporter_bloc, state.partner_bloc, periods
    )
    observation_status(ctx)
    if page == "Methodology":
        from trade_intel.components import render_connection_settings

        render_connection_settings()
    if ctx.result is None:
        render_data_error_card(ctx)
        if page == "Methodology":
            render_methodology_content(ctx)
        return
    frame = ctx.filtered_df
    summary = monthly_summary(frame, ctx.reporter_codes, ctx.partner_codes, periods)
    observed = summary.dropna(subset=["exports_usd", "imports_usd"], how="all")
    latest = int(observed.period.max()) if not observed.empty else None
    through = latest or periods[-1]
    ytd = year_to_date(summary, periods[-1])
    current = summary[summary.period == through].iloc[0]

    def series(col):
        return [None if pd.isna(x) else float(x) for x in summary[col]]

    def tile(name, key, signed=False):
        return {
            "kind": "note",
            "title": name,
            "value": format_usd_compact(current[key], signed=signed),
            "caption": period_label(through),
            "help": "Reported monthly observations in current US dollars.",
            "note": str(current.overall_coverage_status),
        }

    render_blueprint_dashboard(
        title=f"{ctx.reporter_label} to {ctx.partner_label} · Monthly",
        subtitle="Monthly merchandise trade in current USD. Missing months remain gaps.",
        badge="MONTHLY · SUBJECT TO REVISION",
        hero={
            "kind": "trend",
            "title": "Exports and imports",
            "legend": [
                {"label": "Exports", "color": "#3d6ef5"},
                {"label": "Imports", "color": "#b6b2a8"},
            ],
            "value": format_usd_compact(current.total_trade_usd),
            "chip": current.overall_coverage_status,
            "caption": f"Latest observed month · {period_label(through)}"
            if latest
            else "No observations",
            "labels": [calendar.month_abbr[p % 100] for p in periods],
            "primary": series("exports_usd"),
            "secondary": series("imports_usd"),
        },
        tiles=[
            tile("Exports", "exports_usd"),
            tile("Imports", "imports_usd"),
            tile("Trade balance", "trade_balance_usd", True),
            {
                "kind": "note",
                "title": "Monthly total",
                "value": format_usd_compact(current.total_trade_usd),
                "caption": period_label(through),
                "note": "Exports plus imports for this month only.",
            },
        ],
        key=f"bp_monthly_{ctx.reporter_label}_{ctx.partner_label}_{periods[-1]}_{page}",
    )
    with st.container(border=True):
        st.subheader(
            f"Year to date through {period_label(periods[-1])}"
            if latest
            else "Year to date unavailable"
        )
        st.caption(
            f"{ytd['months']}/{ytd['expected']} fully covered months · {ytd['status']} · Monthly figures only"
        )
        if periods[0] % 100 != 1:
            st.caption(
                "ASEAN-11 starts in November 2025. Earlier months are outside this membership window."
            )
        if ytd["status"] != STATUS_COMPLETE:
            st.warning(
                "Partial period. The subtotal includes only fully covered months. Missing and partial months are excluded."
            )
        for col, (label, field) in zip(
            st.columns(4),
            [
                ("Exports", "exports_usd"),
                ("Imports", "imports_usd"),
                ("Total", "total_trade_usd"),
                ("Balance", "trade_balance_usd"),
            ],
        ):
            col.metric(label, format_usd_compact(ytd[field], signed=label == "Balance"))
    if page == "Mirror check":
        other = load_active_dataset(
            ctx.data_mode, ctx.partner_label, ctx.reporter_label, periods
        )
        st.subheader("Monthly mirror comparison")
        if other.result is None:
            render_data_error_card(other)
        else:
            observation_status(other)
            mirror = compute_mirror_comparison(
                frame, other.filtered_df, ctx.reporter_codes, ctx.partner_codes, periods
            )
            st.dataframe(mirror.rename(columns={"year": "period"}), hide_index=True)
    if page == "ASEAN partners":
        if max(len(ctx.reporter_codes), len(ctx.partner_codes)) > 1:
            st.subheader(f"Member comparison · {period_label(through)}")
            members, _ = compute_partner_breakdown(
                frame, ctx.reporter_codes, ctx.partner_codes, through
            )
            st.dataframe(members, hide_index=True)
        else:
            st.info("Choose an ASEAN group to compare member economies.")
    if page == "Methodology":
        render_methodology_content(ctx)
    st.subheader("Monthly observations and coverage")
    if page == "Explorer":
        st.caption(
            "Explore the reported balance by month. Gaps mark periods with at least one unavailable flow."
        )
        st.echarts_chart(
            {
                "animation": False,
                "tooltip": {"trigger": "axis"},
                "xAxis": {
                    "type": "category",
                    "data": [period_label(p) for p in periods],
                },
                "yAxis": {"type": "value", "name": "USD"},
                "series": [
                    {
                        "name": "Trade balance",
                        "type": "bar",
                        "data": series("trade_balance_usd"),
                    }
                ],
            },
            height=290,
        )
    st.caption(
        "MoM means change from the previous month with the same reporting pairs and a positive base. Blank values indicate missing or incomparable figures."
    )
    display = summary.copy()
    display["period"] = display.period.map(period_label)
    display.columns = [
        c.replace("_", " ")
        .capitalize()
        .replace("usd", "USD")
        .replace("mom pct", "MoM %")
        for c in display.columns
    ]
    st.dataframe(display, hide_index=True)
    export = frame.rename(columns={"year": "period"}).assign(frequency="M")
    render_export_controls(
        export,
        ctx.reporter_label,
        ctx.partner_label,
        periods,
        {
            "frequency": "M",
            "periods": periods,
            "reporter": ctx.reporter_label,
            "partner": ctx.partner_label,
            "retrieved_at": ctx.result.retrieved_at,
            "source": ctx.result.source_label,
            "query": ctx.result.query_params,
        },
    )
