"""Unit tests for pure trade analytics, coverage, and export helpers."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from trade_intel.analytics import (
    build_plain_english_summary,
    build_research_brief_markdown,
    compute_annual_summary,
    compute_coverage_matrix,
    compute_coverage_status,
    compute_growth_pct,
    compute_hhi_concentration,
    compute_member_coverage_grid,
    compute_mirror_comparison,
    compute_partner_breakdown,
    get_latest_kpis,
    prepare_export_csv_bytes,
    prepare_export_metadata_json,
)
from trade_intel.constants import (
    ASEAN_10_MEMBERS,
    BLOCS,
    CHINA_CODE,
    INDIA_CODE,
    STATUS_COMPLETE,
    STATUS_NO_DATA,
    STATUS_PARTIAL,
)
from trade_intel.transform import normalise_comtrade_records


def _obs(year: int, reporter: int, partner: int, flow: str, value: float | None):
    return {
        "period": str(year),
        "reporterCode": reporter,
        "partnerCode": partner,
        "flowCode": flow,
        "cmdCode": "TOTAL",
        "primaryValue": value,
    }


def test_prd_example_total_trade_and_negative_balance():
    """PRD Section 13.3: Exports 120M, Imports 150M -> Total 270M, Balance -30M."""
    df = normalise_comtrade_records(
        [
            _obs(2024, INDIA_CODE, CHINA_CODE, "X", 120_000_000.0),
            _obs(2024, INDIA_CODE, CHINA_CODE, "M", 150_000_000.0),
        ]
    )
    summary = compute_annual_summary(df, [INDIA_CODE], [CHINA_CODE], [2024])
    row = summary.iloc[0]
    assert row["exports_usd"] == pytest.approx(120_000_000.0)
    assert row["imports_usd"] == pytest.approx(150_000_000.0)
    assert row["total_trade_usd"] == pytest.approx(270_000_000.0)
    assert row["trade_balance_usd"] == pytest.approx(-30_000_000.0)
    assert row["overall_coverage_status"] == STATUS_COMPLETE


def test_growth_pct_handles_positive_zero_and_missing_prior():
    assert compute_growth_pct(120.0, 100.0) == pytest.approx(20.0)
    assert pd.isna(compute_growth_pct(120.0, 0.0))
    assert pd.isna(compute_growth_pct(120.0, None))
    assert pd.isna(compute_growth_pct(None, 100.0))


def test_missing_flow_prevents_fake_total_or_balance():
    df = normalise_comtrade_records([_obs(2024, INDIA_CODE, CHINA_CODE, "X", 100.0)])
    summary = compute_annual_summary(df, [INDIA_CODE], [CHINA_CODE], [2024])
    row = summary.iloc[0]
    assert row["exports_usd"] == pytest.approx(100.0)
    assert pd.isna(row["imports_usd"])
    assert pd.isna(row["total_trade_usd"])
    assert pd.isna(row["trade_balance_usd"])
    assert row["export_coverage_status"] == STATUS_COMPLETE
    assert row["import_coverage_status"] == STATUS_NO_DATA
    assert row["overall_coverage_status"] == STATUS_PARTIAL


def test_asean_partial_coverage_8_of_10_labelled_partial():
    """PRD Section 13.3: 8 of 10 ASEAN reporters -> 8/10, Partial coverage."""
    asean_codes = list(ASEAN_10_MEMBERS.keys())
    records = []
    for code in asean_codes[:8]:
        records.append(_obs(2024, code, INDIA_CODE, "X", 1_000_000.0))
        records.append(_obs(2024, code, INDIA_CODE, "M", 500_000.0))

    df = normalise_comtrade_records(records)
    summary = compute_annual_summary(df, asean_codes, [INDIA_CODE], [2024])
    row = summary.iloc[0]
    assert row["exports_usd"] == pytest.approx(8_000_000.0)
    assert row["export_observed_reporters"] == 8
    assert row["expected_reporters"] == 10
    assert row["export_observed_pairs"] == 8
    assert row["expected_pairs"] == 10
    assert row["export_coverage_status"] == STATUS_PARTIAL
    assert row["overall_coverage_status"] == STATUS_PARTIAL

    cov = compute_coverage_matrix(df, asean_codes, [INDIA_CODE], [2024])
    x_cov = cov.loc[cov["flow_code"] == "X"].iloc[0]
    assert x_cov["coverage_label"] == "8/10"
    assert x_cov["status"] == STATUS_PARTIAL
    assert x_cov["missing_economies"] != "None"


def test_growth_suppressed_when_coverage_differs_between_years():
    asean_codes = list(ASEAN_10_MEMBERS.keys())
    records = []
    for code in asean_codes:
        records.append(_obs(2022, code, INDIA_CODE, "X", 100.0))
        records.append(_obs(2022, code, INDIA_CODE, "M", 100.0))
    for code in asean_codes[:9]:
        records.append(_obs(2023, code, INDIA_CODE, "X", 110.0))
        records.append(_obs(2023, code, INDIA_CODE, "M", 110.0))

    df = normalise_comtrade_records(records)
    summary = compute_annual_summary(df, asean_codes, [INDIA_CODE], [2022, 2023])
    row_2023 = summary.loc[summary["year"] == 2023].iloc[0]
    assert pd.isna(row_2023["export_growth_pct"])
    assert pd.isna(row_2023["import_growth_pct"])
    assert bool(row_2023["growth_comparable"]) is False


def test_growth_calculated_for_contiguous_complete_years():
    df = normalise_comtrade_records(
        [
            _obs(2022, INDIA_CODE, CHINA_CODE, "X", 100.0),
            _obs(2022, INDIA_CODE, CHINA_CODE, "M", 200.0),
            _obs(2023, INDIA_CODE, CHINA_CODE, "X", 110.0),
            _obs(2023, INDIA_CODE, CHINA_CODE, "M", 220.0),
            # Gap year 2024 omitted; test 2025 does not compare against 2023.
            _obs(2025, INDIA_CODE, CHINA_CODE, "X", 150.0),
            _obs(2025, INDIA_CODE, CHINA_CODE, "M", 250.0),
        ]
    )
    summary = compute_annual_summary(df, [INDIA_CODE], [CHINA_CODE], [2022, 2023, 2025])
    r23 = summary.loc[summary["year"] == 2023].iloc[0]
    r25 = summary.loc[summary["year"] == 2025].iloc[0]
    assert r23["export_growth_pct"] == pytest.approx(10.0)
    assert r23["total_trade_growth_pct"] == pytest.approx(10.0)
    assert pd.isna(r25["export_growth_pct"])


def test_partner_breakdown_includes_missing_asean_members():
    df = normalise_comtrade_records(
        [
            _obs(2024, 702, INDIA_CODE, "X", 300.0),  # Singapore
            _obs(2024, 702, INDIA_CODE, "M", 100.0),
            _obs(2024, 360, INDIA_CODE, "X", 100.0),  # Indonesia
            _obs(2024, 360, INDIA_CODE, "M", 100.0),
        ]
    )
    breakdown, axis = compute_partner_breakdown(
        df, BLOCS["ASEAN-10"], [INDIA_CODE], year=2024
    )
    assert axis == "reporter"
    assert len(breakdown) == 10
    assert breakdown.iloc[0]["economy_name"] == "Singapore"
    assert breakdown.iloc[0]["export_share_pct"] == pytest.approx(75.0)
    missing_rows = breakdown.loc[breakdown["coverage_status"] == STATUS_NO_DATA]
    assert len(missing_rows) == 8


def test_member_coverage_grid_marks_partial_and_missing():
    df = normalise_comtrade_records(
        [
            _obs(2023, 702, INDIA_CODE, "X", 100.0),
            _obs(2023, 702, INDIA_CODE, "M", 100.0),
            _obs(2024, 702, INDIA_CODE, "X", 100.0),
        ]
    )
    grid = compute_member_coverage_grid(df, BLOCS["ASEAN-10"], [INDIA_CODE], [2023, 2024])
    sg = grid.loc[grid["Economy"] == "Singapore"].iloc[0]
    la = grid.loc[grid["Economy"] == "Lao PDR"].iloc[0]
    assert sg["2023"] == "X & M"
    assert sg["2024"] == "X only"
    assert la["2023"] == "Missing"


def test_latest_kpis_selects_latest_usable_year():
    df = normalise_comtrade_records(
        [
            _obs(2023, INDIA_CODE, CHINA_CODE, "X", 100.0),
            _obs(2023, INDIA_CODE, CHINA_CODE, "M", 150.0),
        ]
    )
    summary = compute_annual_summary(df, [INDIA_CODE], [CHINA_CODE], [2022, 2023, 2024])
    kpis = get_latest_kpis(summary)
    assert int(kpis["year"]) == 2023
    assert kpis["exports_usd"] == pytest.approx(100.0)


def test_compute_coverage_status_labels():
    assert compute_coverage_status(0, 10) == STATUS_NO_DATA
    assert compute_coverage_status(8, 10) == STATUS_PARTIAL
    assert compute_coverage_status(10, 10) == STATUS_COMPLETE


def test_build_plain_english_summary_covers_deficit_surplus_and_partial():
    deficit_text = build_plain_english_summary(
        {
            "year": 2024,
            "exports_usd": 15_000_000_000.0,
            "imports_usd": 125_000_000_000.0,
            "trade_balance_usd": -110_000_000_000.0,
            "overall_coverage_status": STATUS_COMPLETE,
            "export_observed_pairs": 1,
            "import_observed_pairs": 1,
            "expected_pairs": 1,
        },
        "India",
        "China",
    )
    assert "bought $110.00B more than it sold" in deficit_text
    assert "deficit" in deficit_text

    partial_text = build_plain_english_summary(
        {
            "year": 2024,
            "exports_usd": 76_000_000_000.0,
            "imports_usd": 48_000_000_000.0,
            "trade_balance_usd": 28_000_000_000.0,
            "overall_coverage_status": STATUS_PARTIAL,
            "export_observed_pairs": 8,
            "import_observed_pairs": 8,
            "expected_pairs": 10,
        },
        "ASEAN-10",
        "India",
    )
    assert "sold $28.00B more than it bought" in partial_text
    assert "8/10 export" in partial_text
    assert "not zero" in partial_text

    empty_text = build_plain_english_summary({"year": None}, "India", "China")
    assert "No trade reports are available yet" in empty_text


def test_compute_mirror_comparison_exposes_discrepancies_without_blending():
    side_a = normalise_comtrade_records(
        [
            _obs(2024, INDIA_CODE, CHINA_CODE, "X", 15_000.0),
            _obs(2024, INDIA_CODE, CHINA_CODE, "M", 100_000.0),
        ]
    )
    side_b = normalise_comtrade_records(
        [
            _obs(2024, CHINA_CODE, INDIA_CODE, "X", 112_000.0),
            _obs(2024, CHINA_CODE, INDIA_CODE, "M", 18_000.0),
        ]
    )
    mirror = compute_mirror_comparison(side_a, side_b, [INDIA_CODE], [CHINA_CODE], [2024])
    row = mirror.iloc[0]
    assert row["forward_gap_usd"] == pytest.approx(-3_000.0)
    assert row["reverse_gap_usd"] == pytest.approx(12_000.0)
    assert row["reverse_gap_pct"] == pytest.approx(12.0)


def test_compute_hhi_concentration_classifies_and_flags_partial():
    df = normalise_comtrade_records(
        [
            _obs(2024, 702, INDIA_CODE, "X", 500.0),
            _obs(2024, 702, INDIA_CODE, "M", 500.0),
            _obs(2024, 360, INDIA_CODE, "X", 500.0),
            _obs(2024, 360, INDIA_CODE, "M", 500.0),
        ]
    )
    breakdown, _ = compute_partner_breakdown(df, BLOCS["ASEAN-10"], [INDIA_CODE], year=2024)
    info = compute_hhi_concentration(breakdown)
    # Equal 50/50 split -> HHI = 50^2 + 50^2 = 5000 (Highly concentrated)
    assert info["hhi"] == pytest.approx(5000.0)
    assert info["label"] == "Highly concentrated"
    assert info["observed_members"] == 2
    assert info["total_members"] == 10
    assert info["is_partial"] is True


def test_build_research_brief_markdown_includes_findings_and_caveats():
    df = normalise_comtrade_records(
        [
            _obs(2023, INDIA_CODE, CHINA_CODE, "X", 100_000_000.0),
            _obs(2023, INDIA_CODE, CHINA_CODE, "M", 200_000_000.0),
            _obs(2024, INDIA_CODE, CHINA_CODE, "X", 120_000_000.0),
            _obs(2024, INDIA_CODE, CHINA_CODE, "M", 240_000_000.0),
        ]
    )
    summary = compute_annual_summary(df, [INDIA_CODE], [CHINA_CODE], [2023, 2024])
    brief = build_research_brief_markdown(
        annual_df=summary,
        reporter_label="India",
        partner_label="China",
        source_label="UN Comtrade Public Preview",
        retrieved_at="2026-12-21T00:00:00+00:00",
        is_sample=False,
        years=[2023, 2024],
    ).decode("utf-8")
    assert "# Asia Trade Intelligence — Research Brief" in brief
    assert "Peak combined trade:" in brief
    assert "Mirror statistics" in brief
    assert "$360.00M" in brief


def test_export_helpers_strip_secret_like_metadata_keys():
    df = normalise_comtrade_records([_obs(2024, INDIA_CODE, CHINA_CODE, "X", 100.0)])
    csv_text = prepare_export_csv_bytes(df).decode("utf-8")
    assert "reporter_code" in csv_text
    assert "trade_value_usd" in csv_text

    meta_json = prepare_export_metadata_json(
        {
            "source": "UN Comtrade",
            "api_key": "SUPER-SECRET",
            "auth_token": "DO-NOT-EXPORT",
            "reporter_bloc": "India",
        }
    ).decode("utf-8")
    parsed = json.loads(meta_json)
    assert parsed["source"] == "UN Comtrade"
    assert "SUPER-SECRET" not in meta_json
    assert "DO-NOT-EXPORT" not in meta_json
