"""Shared data loading, caching, and corridor state helpers for multipage UI."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass

import pandas as pd
import streamlit as st

from trade_intel.comtrade_client import (
    ComtradeClient,
    ComtradeError,
    ComtradeResult,
    load_sample_fixture,
    period_frequency,
)
from trade_intel.config import load_config
from trade_intel.constants import (
    BLOC_OPTIONS,
    BLOCS,
    CACHE_TTL_SECONDS,
    DEFAULT_CMD_CODE,
    DEFAULT_FLOW_CODES,
    MAX_YEAR,
    MIN_YEAR,
    MODE_OFFLINE_DEMO,
    MODE_PUBLIC_PREVIEW,
    MODE_SUBSCRIPTION_API,
)
from trade_intel.transform import filter_observations, normalise_comtrade_records


@dataclass(frozen=True)
class AppDataContext:
    """Active selections and loaded dataset shared across every page."""

    data_mode: str
    reporter_label: str
    partner_label: str
    reporter_codes: tuple[int, ...]
    partner_codes: tuple[int, ...]
    start_year: int
    end_year: int
    years: list[int]
    result: ComtradeResult | None
    full_df: pd.DataFrame | None
    filtered_df: pd.DataFrame | None
    error_message: str | None = None
    fallback_hint: str | None = None


def init_shared_state() -> None:
    """Initialize per-session filter defaults once."""
    config = load_config()
    if "data_mode" not in st.session_state:
        st.session_state.data_mode = (
            MODE_SUBSCRIPTION_API if config.has_api_key else MODE_PUBLIC_PREVIEW
        )
    if "reporter_bloc" not in st.session_state:
        st.session_state.reporter_bloc = "India"
    if "partner_bloc" not in st.session_state:
        st.session_state.partner_bloc = "China"
    if "year_range" not in st.session_state:
        # Default to a compact 3-year window on keyless public preview (1 req/year).
        st.session_state.year_range = (
            (MIN_YEAR, MAX_YEAR) if config.has_api_key else (MAX_YEAR - 2, MAX_YEAR)
        )
    if "session_api_key" not in st.session_state:
        st.session_state.session_api_key = ""


def set_corridor(reporter: str, partner: str) -> None:
    """Callback to switch active bilateral corridor from featured cards."""
    if reporter in BLOC_OPTIONS and partner in BLOC_OPTIONS and reporter != partner:
        st.session_state.reporter_bloc = reporter
        st.session_state.partner_bloc = partner


def switch_to_offline_demo() -> None:
    """Callback to jump cleanly to offline demo data."""
    st.session_state.data_mode = MODE_OFFLINE_DEMO


def switch_to_public_preview() -> None:
    """Callback to switch to the keyless UN Comtrade public preview endpoint."""
    st.session_state.data_mode = MODE_PUBLIC_PREVIEW


def get_effective_api_key() -> tuple[str | None, str]:
    """Return active subscription key and where it came from (without exposing it)."""
    session_key = str(st.session_state.get("session_api_key", "")).strip()
    if session_key:
        return session_key, "session input (not saved to disk)"
    config = load_config()
    if config.api_key:
        return config.api_key, "environment / Streamlit secrets"
    return None, "not configured"


def _result_to_dict(result: ComtradeResult) -> dict:
    """Convert ComtradeResult into plain pickle-safe primitives across hot reloads."""
    return asdict(result)


def _dict_to_result(payload: dict) -> ComtradeResult:
    """Reconstruct a ComtradeResult from a cached plain dictionary."""
    return ComtradeResult(**payload)


@st.cache_resource(max_entries=1)
def _get_preview_client() -> ComtradeClient:
    """Shared preview client so rate-limit pacing applies across year calls."""
    config = load_config()
    return ComtradeClient(
        api_key=None,
        timeout_seconds=config.timeout_seconds,
        min_request_interval_seconds=2.5,
        max_retries=3,
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False, max_entries=128)
def cached_fetch_preview_year(
    reporter_codes: tuple[int, ...],
    partner_codes: tuple[int, ...],
    year: int,
) -> dict:
    """Fetch and cache a single period from UN Comtrade keyless public preview."""
    result = _get_preview_client().fetch_public_preview(
        reporter_codes=reporter_codes,
        partner_codes=partner_codes,
        years=[int(year)],
        cmd_code=DEFAULT_CMD_CODE,
        flow_codes=DEFAULT_FLOW_CODES,
    )
    return _result_to_dict(result)


def cached_fetch_public_preview(
    reporter_codes: tuple[int, ...],
    partner_codes: tuple[int, ...],
    years: tuple[int, ...],
) -> ComtradeResult:
    """Assemble multi-year preview results using per-year cache entries."""
    all_records: list[dict] = []
    last_dict: dict | None = None
    timestamps = []
    for year in sorted(years):
        year_dict = cached_fetch_preview_year(
            reporter_codes=reporter_codes,
            partner_codes=partner_codes,
            year=int(year),
        )
        all_records.extend(year_dict["records"])
        last_dict = year_dict
        timestamps.append(year_dict["retrieved_at"])

    combined_params = {
        **(last_dict["query_params"] if last_dict else {}),
        "period": ",".join(str(y) for y in sorted(years)),
    }
    return ComtradeResult(
        records=all_records,
        query_params=combined_params,
        retrieved_at=min(timestamps, default=""),
        record_count=len(all_records),
        reported_count=len(all_records),
        is_sample=False,
        source_label="UN Comtrade Public Preview API (v1, no key required)",
    )


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False, max_entries=64)
def cached_fetch_subscription_trade(
    reporter_codes: tuple[int, ...],
    partner_codes: tuple[int, ...],
    years: tuple[int, ...],
    use_session_key_flag: bool,
) -> dict:
    """Fetch and cache UN Comtrade subscription API observations.

    The API key itself is never passed as a cache key argument. Returns plain
    primitives so Streamlit hot reloads never raise PicklingError.
    """
    config = load_config()
    api_key = (
        str(st.session_state.get("session_api_key", "")).strip()
        if use_session_key_flag
        else config.api_key
    )
    client = ComtradeClient(
        api_key=api_key,
        api_url=config.api_url,
        timeout_seconds=config.timeout_seconds,
        max_records=config.max_records,
        min_request_interval_seconds=config.min_request_interval_seconds,
        max_retries=config.max_retries,
    )
    result = client.fetch_bilateral_trade(
        reporter_codes=reporter_codes,
        partner_codes=partner_codes,
        years=years,
        cmd_code=DEFAULT_CMD_CODE,
        flow_codes=DEFAULT_FLOW_CODES,
    )
    return _result_to_dict(result)


@st.cache_data(show_spinner=False)
def cached_load_sample() -> dict:
    """Load the bundled synthetic fixture as a pickle-safe dict."""
    return _result_to_dict(load_sample_fixture())


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=2)
def release_details(frequency: str):
    from trade_intel.periods import publication_index
    result = _get_preview_client().fetch_availability(frequency)
    index = publication_index(result.records, frequency)
    dates = {}
    for row in result.records:
        pair = int(row["reporterCode"]), int(row["period"])
        if pair[1] in index.get(pair[0], set()) and row.get("lastReleased"):
            dates[pair] = max(dates.get(pair,""),str(row["lastReleased"])[:10])
    return index, result.retrieved_at, dates


def cached_catalog(frequency: str):
    return release_details(frequency)[:2]


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False, max_entries=512)
def cached_product(market: int, hs: str, period: int, mode: str, _key=None):
    client = _get_preview_client() if mode == MODE_PUBLIC_PREVIEW else ComtradeClient(api_key=_key)
    return _result_to_dict(client.fetch_market_imports(market,hs,period))


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False, max_entries=256)
def cached_ranking(markets, exporter, hs, period, mode, _key=None):
    client = _get_preview_client() if mode == MODE_PUBLIC_PREVIEW else ComtradeClient(api_key=_key)
    return _result_to_dict(client.fetch_ranking(markets,exporter,hs,period))


def clear_live_caches() -> None:
    """Clear live UN Comtrade caches on user refresh."""
    release_details.clear()
    cached_product.clear()
    cached_ranking.clear()
    cached_fetch_preview_year.clear()
    cached_fetch_subscription_trade.clear()


def load_active_dataset(
    data_mode: str,
    reporter_label: str,
    partner_label: str,
    years: Sequence[int],
) -> AppDataContext:
    """Load and normalise the dataset matching current UI selections."""
    reporter_codes = BLOCS[reporter_label]
    partner_codes = BLOCS[partner_label]
    from datetime import date

    from trade_intel.periods import allowed_periods

    sorted_years = sorted({int(y) for y in years})
    freq = period_frequency(sorted_years)
    if set(reporter_codes).intersection(partner_codes):
        raise ValueError("Select two non-overlapping economies or groups.")
    expanded = "ASEAN-11" in (reporter_label, partner_label)
    if not set(sorted_years).issubset(allowed_periods(date.today(), freq, expanded)):
        raise ValueError("Periods fall outside this calendar or membership window.")
    if data_mode == MODE_OFFLINE_DEMO and freq != "A":
        raise ValueError("The offline sample contains annual data only.")
    start_year, end_year = sorted_years[0], sorted_years[-1]

    if data_mode == MODE_OFFLINE_DEMO:
        try:
            result = _dict_to_result(cached_load_sample())
        except ComtradeError as exc:
            return AppDataContext(
                data_mode=data_mode,
                reporter_label=reporter_label,
                partner_label=partner_label,
                reporter_codes=reporter_codes,
                partner_codes=partner_codes,
                start_year=start_year,
                end_year=end_year,
                years=sorted_years,
                result=None,
                full_df=None,
                filtered_df=None,
                error_message=f"Could not load offline demo fixture: {exc}",
            )
        full_df = normalise_comtrade_records(
            result.records,
            retrieved_at=result.retrieved_at,
            is_sample=True,
        )
        filtered_df = filter_observations(
            df=full_df,
            reporter_codes=reporter_codes,
            partner_codes=partner_codes,
            years=sorted_years,
            flow_codes=DEFAULT_FLOW_CODES,
            cmd_code=DEFAULT_CMD_CODE,
        )
        return AppDataContext(
            data_mode=data_mode,
            reporter_label=reporter_label,
            partner_label=partner_label,
            reporter_codes=reporter_codes,
            partner_codes=partner_codes,
            start_year=start_year,
            end_year=end_year,
            years=sorted_years,
            result=result,
            full_df=full_df,
            filtered_df=filtered_df,
        )

    if data_mode == MODE_SUBSCRIPTION_API:
        effective_key, key_source = get_effective_api_key()
        if not effective_key:
            return AppDataContext(
                data_mode=data_mode,
                reporter_label=reporter_label,
                partner_label=partner_label,
                reporter_codes=reporter_codes,
                partner_codes=partner_codes,
                start_year=start_year,
                end_year=end_year,
                years=sorted_years,
                result=None,
                full_df=None,
                filtered_df=None,
                error_message=(
                    "No UN Comtrade subscription key is configured yet. "
                    "Switch to live public preview (no key required), enter a key in "
                    "Methodology → Connection settings, or explore the offline demo."
                ),
                fallback_hint="no_key",
            )
        use_session = key_source.startswith("session")
        try:
            with st.spinner("Loading official trade data from UN Comtrade API..."):
                result = _dict_to_result(
                    cached_fetch_subscription_trade(
                        reporter_codes=tuple(sorted(reporter_codes)),
                        partner_codes=tuple(sorted(partner_codes)),
                        years=tuple(sorted_years),
                        use_session_key_flag=use_session,
                    )
                )
        except ComtradeError as exc:
            return AppDataContext(
                data_mode=data_mode,
                reporter_label=reporter_label,
                partner_label=partner_label,
                reporter_codes=reporter_codes,
                partner_codes=partner_codes,
                start_year=start_year,
                end_year=end_year,
                years=sorted_years,
                result=None,
                full_df=None,
                filtered_df=None,
                error_message=str(exc),
                fallback_hint="api_error",
            )
    else:
        try:
            with st.spinner("Loading official trade data from UN Comtrade public preview..."):
                result = cached_fetch_public_preview(
                    reporter_codes=tuple(sorted(reporter_codes)),
                    partner_codes=tuple(sorted(partner_codes)),
                    years=tuple(sorted_years),
                )
        except ComtradeError as exc:
            return AppDataContext(
                data_mode=data_mode,
                reporter_label=reporter_label,
                partner_label=partner_label,
                reporter_codes=reporter_codes,
                partner_codes=partner_codes,
                start_year=start_year,
                end_year=end_year,
                years=sorted_years,
                result=None,
                full_df=None,
                filtered_df=None,
                error_message=str(exc),
                fallback_hint="preview_error",
            )

    full_df = normalise_comtrade_records(
        result.records,
        retrieved_at=result.retrieved_at,
        is_sample=False,
    )
    filtered_df = filter_observations(
        df=full_df,
        reporter_codes=reporter_codes,
        partner_codes=partner_codes,
        years=sorted_years,
        flow_codes=DEFAULT_FLOW_CODES,
        cmd_code=DEFAULT_CMD_CODE,
    )
    return AppDataContext(
        data_mode=data_mode,
        reporter_label=reporter_label,
        partner_label=partner_label,
        reporter_codes=reporter_codes,
        partner_codes=partner_codes,
        start_year=start_year,
        end_year=end_year,
        years=sorted_years,
        result=result,
        full_df=full_df,
        filtered_df=filtered_df,
    )
