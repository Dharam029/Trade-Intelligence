"""Offline release, period, provenance and dashboard regression checks."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from trade_intel.analytics import prepare_export_csv_bytes
from trade_intel.comtrade_client import (
    ComtradeClient,
    ComtradeRequestError,
    ComtradeResponseError,
)
from trade_intel.constants import BLOCS, MODE_PUBLIC_PREVIEW
from trade_intel.periods import (
    allowed_periods,
    monthly_summary,
    publication_index,
    published_periods,
    year_to_date,
)
from trade_intel.transform import normalise_comtrade_records
from trade_intel.ui_state import clear_live_caches


def row(period, flow="X", value=100, code=699):
    return {
        "reporterCode": code,
        "partnerCode": 156,
        "cmdCode": "TOTAL",
        "flowCode": flow,
        "period": period,
        "primaryValue": value,
        "freqCode": "M" if period > 9999 else "A",
    }


def test_periods_and_membership_roll_forward():
    today = date(2026, 12, 23)
    assert allowed_periods(today, "A") == list(range(2015, 2026))
    assert allowed_periods(today, "A", True) == []
    assert allowed_periods(date(2027, 1, 1), "A", True) == [2026]
    assert allowed_periods(today, "M", True)[0] == 202511
    assert allowed_periods(date(2026, 2, 3), "M")[-1] == 202602
    assert set(BLOCS["ASEAN-11"]) - set(BLOCS["ASEAN-10"]) == {626}
    assert len(BLOCS["ASEAN-10"]) == 10


def test_catalog_is_reporter_specific_and_frequency_safe():
    index = publication_index(
        [
            row(202501),
            row(202601, code=626),
            row(2025),
            row(202603, code=156),
            row(202613),
        ],
        "M",
    )
    assert len(index) == 13
    assert index[699] == {202501}
    assert index[156] == {202603}
    assert published_periods(index, BLOCS["ASEAN-11"], [202601, 202603]) == [202601]
    assert published_periods(index, BLOCS["ASEAN-10"], [202601]) == []


def test_missing_month_and_unmatched_flow_do_not_become_zero():
    df = normalise_comtrade_records(
        [row(202601), row(202601, "M", 0), row(202603, "M", 40)]
    )
    summary = monthly_summary(df, [699], [156], [202601, 202602, 202603])
    assert summary.overall_coverage_status.tolist() == [
        "Complete",
        "No data",
        "Partial coverage",
    ]
    assert summary.imports_usd.iloc[0] == 0 and pd.isna(summary.imports_usd.iloc[1])
    assert summary.total_trade_mom_pct.isna().all()
    result = year_to_date(summary, 202603)
    assert (
        result["months"] == 1
        and result["expected"] == 3
        and result["total_trade_usd"] == 100
    )
    assert result["status"] == "Partial coverage"
    with pytest.raises(ValueError):
        monthly_summary(df, [699], [156], [2025, 202601])
    csv = prepare_export_csv_bytes(
        df.rename(columns={"year": "period"}).assign(frequency="M")
    )
    assert csv.startswith(b"frequency,period,") and b"M,202601," in csv


def test_monthly_growth_and_empty_ytd():
    periods = [202601, 202602]
    rows = [row(p, f, 100 + i * 10) for i, p in enumerate(periods) for f in ("X", "M")]
    summary = monthly_summary(normalise_comtrade_records(rows), [699], [156], periods)
    assert summary.total_trade_mom_pct.iloc[-1] == pytest.approx(10)
    assert year_to_date(summary, 202602)["total_trade_usd"] == 420
    empty = monthly_summary(normalise_comtrade_records([]), [699], [156], periods)
    assert pd.isna(year_to_date(empty, 202602)["total_trade_usd"])


def test_endpoints_and_rejected_mixed_responses(monkeypatch):
    calls = []

    class Response:
        status_code = 200

        def json(self):
            return {"count": 1, "data": [row(202601)]}

    def fake(self, url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr("requests.Session.get", fake)
    client = ComtradeClient("test", min_request_interval_seconds=0)
    client.fetch_availability("M")
    client.fetch_public_preview([699], [156], [202601])
    client.fetch_bilateral_trade([699], [156], [202601])
    assert [x[0].split(".org/")[1] for x in calls] == [
        "public/v1/getDA/C/M/HS",
        "public/v1/preview/C/M/HS",
        "data/v1/get/C/M/HS",
    ]
    assert calls[0][1]["params"] == {}
    assert "Ocp-Apim-Subscription-Key" not in calls[1][1]["headers"]
    with pytest.raises(ComtradeRequestError):
        client.fetch_public_preview([699], [156], [2025, 202601])
    with pytest.raises(ComtradeResponseError):
        client.fetch_public_preview([699], [156], [2025])


def test_live_ui_with_mock_releases(monkeypatch):
    clear_live_caches()
    calls = []

    class Response:
        status_code = 200

        def __init__(self, rows):
            self.rows = rows

        def json(self):
            return {"data": self.rows, "count": len(self.rows)}

    def fake(self, url, params, **kwargs):
        calls.append((url, params))
        if "getDA" in url:
            return Response(
                [row(2025)]
                if "/A/" in url
                else [row(202601), row(202603), row(202602, code=626)]
            )
        p = int(params["period"])
        return Response([] if p == 202602 else [row(p), row(p, "M", 50)])

    monkeypatch.setattr("requests.Session.get", fake)
    monkeypatch.setattr(ComtradeClient, "_respect_rate_limit", lambda self: None)
    at = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30
    )
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_PUBLIC_PREVIEW
    at.run()
    assert not at.exception
    assert at.session_state["year_range"][-1] == 2025
    at.segmented_control(key="frequency").set_value("Monthly").run()
    assert not at.exception
    assert any("2/3 fully covered" in c.value for c in at.caption)
    n = len(calls)
    at.run()
    assert len(calls) == n
    at.button(key="global_refresh_btn").click().run()
    assert len(calls) > n
    for name in ("explorer", "mirror_check", "methodology", "asean_partners"):
        at.switch_page(f"app_pages/{name}.py").run()
        assert not at.exception
        assert at.session_state["frequency"] == "Monthly"
    at.segmented_control(key="reporter_bloc").set_value("ASEAN-11").run()
    assert not at.exception
    assert any("ASEAN-11 includes" in c.value for c in at.caption)
    clear_live_caches()


def test_mixed_records_and_duplicate_ytd_are_rejected():
    from trade_intel.analytics import compute_annual_summary

    with pytest.raises(ValueError):
        normalise_comtrade_records([row(2025), row(202601)])
    with pytest.raises(ValueError):
        compute_annual_summary(normalise_comtrade_records([]), [699], [156], [202601])
    with pytest.raises(ValueError):
        year_to_date(pd.DataFrame({"period": [202601, 202601]}), 202601)


def test_reject_current_annual_and_overlap_before_network():
    from trade_intel.ui_state import load_active_dataset

    for a, b, years in [
        ("India", "China", [date.today().year]),
        ("ASEAN-11", "ASEAN-10", [202601]),
        ("India", "ASEAN-11", [202510]),
    ]:
        with pytest.raises(ValueError):
            load_active_dataset(MODE_PUBLIC_PREVIEW, a, b, years)
