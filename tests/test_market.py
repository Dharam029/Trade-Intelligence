import csv
import math
from datetime import date
from io import StringIO

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel import ui_state
from trade_intel.constants import MODE_OFFLINE_DEMO, MODE_PUBLIC_PREVIEW
from trade_intel.language import LANGUAGES
from trade_intel.market import compare, comparison_csv, saved_batches, window

MARKETS = (156, 702)
TODAY = date(2026, 12, 23)


@pytest.mark.parametrize(
    "hs,amount,first", [("090230", 194348, 144), ("090240", 46373391, 144)]
)
def test_snapshot(hs, amount, first):
    data = saved_batches(hs)
    periods = window("Annual", 2025, today=TODAY)
    result = compare(data, MARKETS, 699, *periods)
    assert result[0]["origin"] == amount
    assert result[0]["top"][0][0] == first
    for row in result:
        assert len(row["top"]) == 5
        assert not {0, 490, row["market"]}.intersection(dict(row["top"]))
        assert row["share"] == pytest.approx(100 * row["origin"] / row["world"])
    rows = list(
        csv.DictReader(
            StringIO(
                comparison_csv(
                    result, data, 699, hs, "Annual", *periods, "test"
                ).decode("utf-8-sig")
            )
        )
    )
    assert len(rows) == 2 and rows[1]["hs_code"] == hs and rows[0]["supplier_5"]


def test_matching_periods():
    assert window("Monthly", 2026, 2, TODAY) == ((202602,), (202502,))
    with pytest.raises(ValueError):
        window("Annual", 2026, today=TODAY)
    with pytest.raises(ValueError):
        compare({}, MARKETS, 699, (202601,), (2025,))
    with pytest.raises(ValueError):
        compare({}, (156, 156), 699, (2025,), (2024,))
    periods = window("YTD", 2026, 2, TODAY)
    data = {
        (156, 202601): {"values": {0: 10, 699: 0, 704: 1}},
        (156, 202602): {"values": {0: 20, 699: 0}},
    }
    a, b = compare(data, MARKETS, 699, *periods)
    assert a["world"] == 30 and a["share"] == 0 and a["top"] == [(699, 0)]
    assert b["share"] is None and b["world"] is None and math.isnan(a["growth"])
    del data[156, 202602]["values"][699]
    assert compare(data, MARKETS, 699, *periods)[0]["origin"] is None


def finder():
    at = AppTest.from_file("../app.py", default_timeout=15)
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_OFFLINE_DEMO
    at.run().switch_page("app_pages/market_opportunity.py").run()
    assert not at.exception
    return at


def test_languages():
    at = finder()
    assert "0.75%" in at.info[0].value and "9.22%" in at.info[0].value
    at.selectbox(key="finder_product_saved").set_value("090240").run()
    for lang in LANGUAGES[1:]:
        at.selectbox(key="language").set_value(lang).run()
        assert not at.exception and len(at.table) == 3
        assert "090240" in at.info[0].value and "India" not in at.info[0].value
    at.switch_page("app_pages/explorer.py").run()
    assert not at.exception


def test_live_empty(monkeypatch):
    calls = []

    def fetch(market, hs, period, mode, key):
        calls.append((market, period))
        return {"records": [], "retrieved_at": "2026-12-23"}

    monkeypatch.setattr(ui_state, "cached_product", fetch)
    monkeypatch.setattr(ui_state, "release_details", lambda freq: ({}, "", {}))
    at = finder()
    at.radio(key="data_mode").set_value(MODE_PUBLIC_PREVIEW).run()
    at.segmented_control(key="finder_view").set_value("live").run()
    assert not calls and not at.exception
    at.button(key="finder_run").click().run()
    assert not at.exception and len(calls) == 4 and at.warning
    assert "Unknown" in str(at.table[0].value)


def test_live_ytd_with_records(monkeypatch):
    calls = []

    def fetch(market, hs, period, mode, key):
        calls.append((market, period))
        return {
            "records": [
                {
                    "period": str(period),
                    "reporterCode": market,
                    "partnerCode": code,
                    "cmdCode": hs,
                    "flowCode": "M",
                    "primaryValue": value,
                }
                for code, value in [(0, 100), (699, 10)]
            ],
            "retrieved_at": "2026-12-23",
        }

    monkeypatch.setattr(ui_state, "cached_product", fetch)
    monkeypatch.setattr(ui_state, "release_details", lambda freq: ({}, "", {}))
    at = finder()
    at.radio(key="data_mode").set_value(MODE_PUBLIC_PREVIEW).run()
    at.segmented_control(key="finder_view").set_value("live").run()
    at.segmented_control(key="finder_kind").set_value("YTD").run()
    at.selectbox(key="finder_year_YTD").set_value(2025).run()
    at.selectbox(key="finder_month_2025").set_value(2).run()
    assert not calls
    at.button(key="finder_run").click().run()
    assert not at.exception
    assert set(calls) == {
        (market, p) for market in MARKETS for p in (202501, 202502, 202401, 202402)
    }
    assert "10.00%" in at.info[0].value
