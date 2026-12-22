"""Transform and normalise raw UN Comtrade JSON records into typed DataFrames."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pandas as pd

from trade_intel.constants import (
    DEFAULT_CMD_CODE,
    DEFAULT_CUSTOMS_CODE,
    DEFAULT_FLOW_CODES,
    DEFAULT_MOT_CODE,
    DEFAULT_PARTNER2_CODE,
    ECONOMY_NAMES,
    FLOW_LABELS,
    NORMALISED_COLUMNS,
    OBSERVATION_KEY_COLUMNS,
    REQUIRED_RAW_FIELDS,
)


def empty_normalised_dataframe() -> pd.DataFrame:
    """Return an empty DataFrame matching the canonical normalised schema."""
    return pd.DataFrame(columns=list(NORMALISED_COLUMNS))


def _resolve_economy_name(code: int, fallback_desc: Any) -> str:
    if code in ECONOMY_NAMES:
        return ECONOMY_NAMES[code]
    if isinstance(fallback_desc, str) and fallback_desc.strip():
        return fallback_desc.strip()
    return f"Code {code}"


def _filter_total_breakdown_rows(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Keep aggregate total rows when disaggregated dimensions are present."""
    df = raw_df.copy()

    if "partner2Code" in df.columns and df["partner2Code"].notna().any():
        partner2_num = pd.to_numeric(df["partner2Code"], errors="coerce")
        mask = df["partner2Code"].isna() | (partner2_num == int(DEFAULT_PARTNER2_CODE))
        df = df.loc[mask]

    if "customsCode" in df.columns and df["customsCode"].notna().any():
        mask = df["customsCode"].isna() | (
            df["customsCode"].astype(str).str.strip().str.upper() == DEFAULT_CUSTOMS_CODE
        )
        df = df.loc[mask]

    if "motCode" in df.columns and df["motCode"].notna().any():
        mot_num = pd.to_numeric(df["motCode"], errors="coerce")
        mask = df["motCode"].isna() | (mot_num == int(DEFAULT_MOT_CODE))
        df = df.loc[mask]

    return df


def deduplicate_observations(df: pd.DataFrame) -> pd.DataFrame:
    """Deduplicate observations on the bilateral key without losing non-null values.

    When duplicate rows share the same (year, reporter_code, partner_code, flow_code,
    commodity_code), prefer rows with a numeric trade value and the latest
    publication_date.
    """
    if df.empty:
        return df.copy()

    working = df.copy()
    working["_has_value"] = working["trade_value_usd"].notna().astype(int)
    working["_pub_sort"] = working["publication_date"].fillna("").astype(str)

    working = working.sort_values(
        by=[*OBSERVATION_KEY_COLUMNS, "_has_value", "_pub_sort"],
        ascending=[True] * len(OBSERVATION_KEY_COLUMNS) + [True, True],
        kind="mergesort",
    )
    deduped = working.drop_duplicates(subset=list(OBSERVATION_KEY_COLUMNS), keep="last")
    deduped = deduped.drop(columns=["_has_value", "_pub_sort"])
    return deduped.reset_index(drop=True)


def normalise_comtrade_records(
    records: Sequence[dict[str, Any]],
    retrieved_at: str | None = None,
    is_sample: bool = False,
) -> pd.DataFrame:
    """Convert raw UN Comtrade JSON record dictionaries into a normalised DataFrame.

    Critical rule: missing ``primaryValue`` values are preserved as ``NaN`` rather
    than converted into numeric zeros.
    """
    if not records:
        return empty_normalised_dataframe()

    raw_df = pd.DataFrame(list(records))
    missing = [col for col in REQUIRED_RAW_FIELDS if col not in raw_df.columns]
    if missing:
        raise ValueError(
            f"Cannot normalise records; missing required field(s): {', '.join(missing)}"
        )

    raw_df = _filter_total_breakdown_rows(raw_df)
    if raw_df.empty:
        return empty_normalised_dataframe()

    # Coerce essential integer identifiers; drop only structurally broken rows lacking keys
    years = pd.to_numeric(raw_df["period"], errors="coerce")
    if (years >= 10000).any() and (years < 10000).any():
        raise ValueError("Normalise annual and monthly observations separately.")
    reporter_codes = pd.to_numeric(raw_df["reporterCode"], errors="coerce")
    partner_codes = pd.to_numeric(raw_df["partnerCode"], errors="coerce")
    valid_key_mask = years.notna() & reporter_codes.notna() & partner_codes.notna()
    raw_df = raw_df.loc[valid_key_mask].copy()
    if raw_df.empty:
        return empty_normalised_dataframe()

    years = years.loc[valid_key_mask].astype(int)
    reporter_codes = reporter_codes.loc[valid_key_mask].astype(int)
    partner_codes = partner_codes.loc[valid_key_mask].astype(int)

    reporter_desc_col = (
        raw_df["reporterDesc"]
        if "reporterDesc" in raw_df.columns
        else pd.Series([None] * len(raw_df), index=raw_df.index)
    )
    partner_desc_col = (
        raw_df["partnerDesc"]
        if "partnerDesc" in raw_df.columns
        else pd.Series([None] * len(raw_df), index=raw_df.index)
    )

    flow_codes = raw_df["flowCode"].astype(str).str.strip().str.upper()
    commodity_codes = raw_df["cmdCode"].astype(str).str.strip().str.upper()

    # Preserve missing trade values strictly as NaN; only explicit numeric 0 stays 0.0.
    trade_values = pd.to_numeric(raw_df["primaryValue"], errors="coerce").astype(float)

    classification_code = (
        raw_df["classificationCode"].astype("string")
        if "classificationCode" in raw_df.columns
        else pd.Series([pd.NA] * len(raw_df), index=raw_df.index, dtype="string")
    )
    classification_search_code = (
        raw_df["classificationSearchCode"].astype("string")
        if "classificationSearchCode" in raw_df.columns
        else pd.Series([pd.NA] * len(raw_df), index=raw_df.index, dtype="string")
    )
    publication_date = (
        raw_df["publicationDate"].astype("string")
        if "publicationDate" in raw_df.columns
        else pd.Series([pd.NA] * len(raw_df), index=raw_df.index, dtype="string")
    )

    normalised = pd.DataFrame(
        {
            "year": years.values,
            "reporter_code": reporter_codes.values,
            "reporter_name": [
                _resolve_economy_name(int(code), desc)
                for code, desc in zip(reporter_codes.values, reporter_desc_col.values)
            ],
            "partner_code": partner_codes.values,
            "partner_name": [
                _resolve_economy_name(int(code), desc)
                for code, desc in zip(partner_codes.values, partner_desc_col.values)
            ],
            "flow_code": flow_codes.values,
            "flow_label": [FLOW_LABELS.get(code, code) for code in flow_codes.values],
            "commodity_code": commodity_codes.values,
            "classification_code": classification_code.values,
            "classification_search_code": classification_search_code.values,
            "trade_value_usd": trade_values.values,
            "publication_date": publication_date.values,
            "retrieved_at": retrieved_at or "",
            "is_sample": bool(is_sample),
        },
        columns=list(NORMALISED_COLUMNS),
    )

    # Keep only valid MVP flow codes (X, M) when present.
    normalised = normalised.loc[normalised["flow_code"].isin(DEFAULT_FLOW_CODES)].copy()
    return deduplicate_observations(normalised)


def filter_observations(
    df: pd.DataFrame,
    reporter_codes: Sequence[int],
    partner_codes: Sequence[int],
    years: Sequence[int],
    flow_codes: Sequence[str] = DEFAULT_FLOW_CODES,
    cmd_code: str = DEFAULT_CMD_CODE,
) -> pd.DataFrame:
    """Filter a normalised DataFrame by reporter, partner, year, flow, and commodity."""
    if df.empty:
        return empty_normalised_dataframe()

    clean_reporters = {int(c) for c in reporter_codes}
    clean_partners = {int(c) for c in partner_codes}
    clean_years = {int(y) for y in years}
    clean_flows = {str(f).strip().upper() for f in flow_codes}
    clean_cmd = cmd_code.strip().upper()

    mask = (
        df["reporter_code"].isin(clean_reporters)
        & df["partner_code"].isin(clean_partners)
        & df["year"].isin(clean_years)
        & df["flow_code"].isin(clean_flows)
        & (df["commodity_code"].astype(str).str.upper() == clean_cmd)
    )
    filtered = df.loc[mask].copy()
    return filtered.sort_values(
        by=["year", "reporter_name", "partner_name", "flow_code"],
        ascending=[True, True, True, False],
    ).reset_index(drop=True)
