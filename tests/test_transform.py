"""Unit tests for raw UN Comtrade record transformation and normalisation."""

from __future__ import annotations

import pandas as pd
import pytest

from trade_intel.constants import NORMALISED_COLUMNS
from trade_intel.transform import (
    deduplicate_observations,
    filter_observations,
    normalise_comtrade_records,
)


def _sample_record(**overrides):
    base = {
        "period": "2024",
        "reporterCode": 699,
        "reporterDesc": "India",
        "partnerCode": 156,
        "partnerDesc": "China",
        "flowCode": "X",
        "cmdCode": "TOTAL",
        "classificationCode": "HS",
        "classificationSearchCode": "TOTAL",
        "partner2Code": 0,
        "customsCode": "C00",
        "motCode": 0,
        "primaryValue": 120_000_000.0,
        "publicationDate": "2025-01-15",
    }
    base.update(overrides)
    return base


def test_normalise_empty_records_returns_canonical_schema():
    df = normalise_comtrade_records([])
    assert df.empty
    assert list(df.columns) == list(NORMALISED_COLUMNS)


def test_normalise_maps_india_code_699_and_types():
    df = normalise_comtrade_records([_sample_record(reporterDesc=None, partnerDesc=None)])
    assert len(df) == 1
    row = df.iloc[0]
    assert row["year"] == 2024
    assert row["reporter_code"] == 699
    assert row["reporter_name"] == "India"
    assert row["partner_code"] == 156
    assert row["partner_name"] == "China"
    assert row["flow_code"] == "X"
    assert row["flow_label"] == "Exports"
    assert row["trade_value_usd"] == pytest.approx(120_000_000.0)


def test_normalise_preserves_missing_as_nan_and_explicit_zero_as_zero():
    records = [
        _sample_record(flowCode="X", primaryValue=None),
        _sample_record(flowCode="M", primaryValue=0.0),
    ]
    df = normalise_comtrade_records(records)
    x_val = df.loc[df["flow_code"] == "X", "trade_value_usd"].iloc[0]
    m_val = df.loc[df["flow_code"] == "M", "trade_value_usd"].iloc[0]
    assert pd.isna(x_val)
    assert m_val == 0.0
    assert pd.notna(m_val)


def test_normalise_filters_out_disaggregated_mot_and_customs_rows():
    records = [
        _sample_record(motCode=0, customsCode="C00", partner2Code=0, primaryValue=100.0),
        _sample_record(motCode=1000, customsCode="C00", partner2Code=0, primaryValue=60.0),
        _sample_record(motCode=0, customsCode="C01", partner2Code=0, primaryValue=40.0),
        _sample_record(motCode=0, customsCode="C00", partner2Code=702, primaryValue=25.0),
    ]
    df = normalise_comtrade_records(records)
    assert len(df) == 1
    assert df.iloc[0]["trade_value_usd"] == pytest.approx(100.0)


def test_normalise_keeps_total_rows_when_codes_promoted_to_float():
    """Pandas promotes int columns containing None to float64 (0 -> 0.0)."""
    records = [
        _sample_record(flowCode="X", motCode=0, partner2Code=0, primaryValue=100.0),
        _sample_record(flowCode="M", motCode=None, partner2Code=None, primaryValue=80.0),
    ]
    df = normalise_comtrade_records(records)
    assert len(df) == 2


def test_normalise_rejects_missing_required_fields():
    bad_record = {"period": "2024", "reporterCode": 699}
    with pytest.raises(ValueError, match="missing required field"):
        normalise_comtrade_records([bad_record])


def test_deduplicate_prefers_non_null_and_latest_publication_date():
    records = [
        _sample_record(primaryValue=100.0, publicationDate="2025-01-01"),
        _sample_record(primaryValue=115.0, publicationDate="2025-06-01"),
        _sample_record(primaryValue=None, publicationDate="2025-09-01"),
    ]
    df = normalise_comtrade_records(records)
    assert len(df) == 1
    assert df.iloc[0]["trade_value_usd"] == pytest.approx(115.0)
    assert df.iloc[0]["publication_date"] == "2025-06-01"


def test_deduplicate_function_directly():
    df = pd.DataFrame(
        [
            {
                "year": 2024,
                "reporter_code": 699,
                "reporter_name": "India",
                "partner_code": 156,
                "partner_name": "China",
                "flow_code": "X",
                "flow_label": "Exports",
                "commodity_code": "TOTAL",
                "classification_code": "HS",
                "classification_search_code": "TOTAL",
                "trade_value_usd": 50.0,
                "publication_date": "2025-01-01",
                "retrieved_at": "",
                "is_sample": True,
            },
            {
                "year": 2024,
                "reporter_code": 699,
                "reporter_name": "India",
                "partner_code": 156,
                "partner_name": "China",
                "flow_code": "X",
                "flow_label": "Exports",
                "commodity_code": "TOTAL",
                "classification_code": "HS",
                "classification_search_code": "TOTAL",
                "trade_value_usd": 55.0,
                "publication_date": "2025-03-01",
                "retrieved_at": "",
                "is_sample": True,
            },
        ]
    )
    deduped = deduplicate_observations(df)
    assert len(deduped) == 1
    assert deduped.iloc[0]["trade_value_usd"] == pytest.approx(55.0)


def test_filter_observations_filters_reporter_partner_and_years():
    records = [
        _sample_record(period="2023", reporterCode=699, partnerCode=156, flowCode="X"),
        _sample_record(period="2024", reporterCode=699, partnerCode=156, flowCode="M"),
        _sample_record(period="2024", reporterCode=156, partnerCode=699, flowCode="X"),
    ]
    df = normalise_comtrade_records(records)
    filtered = filter_observations(df, reporter_codes=[699], partner_codes=[156], years=[2024])
    assert len(filtered) == 1
    assert filtered.iloc[0]["year"] == 2024
    assert filtered.iloc[0]["flow_code"] == "M"
