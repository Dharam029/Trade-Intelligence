import math
from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel import ui_state
from trade_intel.comtrade_client import ComtradeRateLimitError
from trade_intel.constants import MODE_OFFLINE_DEMO, MODE_PUBLIC_PREVIEW
from trade_intel.language import LANGUAGES
from trade_intel.market import window
from trade_intel.ranking import (
    CATALOG,
    OPTIONS,
    SAMPLES,
    destinations,
    ranked,
    saved_ranking,
    split_period,
)


def test_official_catalog():
    assert len(CATALOG) == 5612 and all(k.isdigit() and len(k) == 6 for k in CATALOG)
    assert "smartphones" in OPTIONS["851713"] and "手机" in OPTIONS["851713"]
    assert "not exceeding 3kg" in OPTIONS["090230"] and "茶" in OPTIONS["090230"]
    assert "999999" not in CATALOG


@pytest.mark.parametrize(
    "hs,p,count,shares",
    [("090230", 2025, 9, 7), ("090240", 2025, 9, 8), ("090230", 202601, 5, 4)],
)
def test_comtrade_samples(hs, p, count, shares):
    current, prior = (p,), (p - (1 if p == 2025 else 100),)
    batches = saved_ranking(hs, current, prior)
    data = ranked(batches, 699, current, prior)
    assert len(data) == 12 and 699 not in [r["market"] for r in data]
    assert sum(r["rank"] is not None for r in data) == count
    share = ranked(batches, 699, current, prior, "share")
    assert sum(r["rank"] is not None for r in share) == shares
    assert share[-1]["share"] is None and share[-1]["rank"] is None
    growth = ranked(batches, 699, current, prior, "growth", True)
    assert growth[0]["growth"] <= growth[1]["growth"] and math.isnan(
        growth[-1]["growth"]
    )
    if hs == "090230" and p == 2025:
        assert data[0]["market"] == 156 and share[0]["market"] == 702
        assert share[0]["share"] == pytest.approx(9.223522, abs=0.00001)
        assert next(r for r in data if r["market"] == 96)["origin"] is None


def sample(p):
    return {
        "records": [
            {
                "period": str(p),
                "reporterCode": m,
                "partnerCode": partner,
                "flowCode": "M",
                "cmdCode": "090230",
                "classificationCode": "H6",
                "primaryValue": v,
            }
            for m, world, origin in SAMPLES["090230"][str(p)]
            for partner, v in [(0, world), (699, origin)]
            if v is not None
        ],
        "retrieved_at": SAMPLES["retrieved"],
    }


def test_revision_gaps_and_zero():
    markets = destinations(699)
    row = sample(2025)
    row["records"][0]["classificationCode"] = "H5"
    row["records"][1]["primaryValue"] = 0
    batches = split_period(row, markets, 2025, {})
    assert batches[96, 2025]["excluded"] == 1 and not batches[96, 2025]["values"]
    assert batches[104, 2025]["values"][0] == 0
    for p in [202501, 202601, 202502, 202602]:
        batches.update(
            split_period(
                sample(p)
                if p % 100 == 1
                else {"records": [], "retrieved_at": "2026-12-23"},
                markets,
                p,
                {},
            )
        )
    data = ranked(batches, 699, *window("YTD", 2026, 2, date(2026, 12, 23)))
    assert all(r["rank"] is None and math.isnan(r["growth"]) for r in data)


def app():
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_OFFLINE_DEMO
    at.run().switch_page("app_pages/market_opportunity.py").run()
    at.segmented_control(key="finder_view").set_value("rank").run()
    assert not at.exception
    return at


def test_saved_handoff_and_languages():
    at = app()
    assert any("9/12" in c.value for c in at.caption)
    at.selectbox(key="rank_metric").set_value("share").run()
    for lang in LANGUAGES[1:]:
        at.selectbox(key="language").set_value(lang).run()
        assert not at.exception and at.selectbox(key="rank_metric").value == "share"
    at.button(key="rank_open").click().run()
    assert not at.exception and "9.22%" in at.info[0].value
    at.selectbox(key="rank_pick_699_0").set_value(702).run()
    assert at.warning and not at.table
    at.selectbox(key="rank_pick_699_0").set_value(458).run()
    at.selectbox(key="rank_sample_090230").set_value(202601).run()
    at.button(key="rank_open").click().run()
    assert not at.exception and "202601" in at.info[0].value and len(at.table) == 1
    at.selectbox(key="rank_hs").set_value("851713").run()
    assert not at.exception and not at.table and at.info


def test_live_rank_handoff_and_limit(monkeypatch):
    calls = []

    def fetch(markets, exp, hs, p, mode, key):
        calls.append(p)
        if len(calls) == 1:
            raise ComtradeRateLimitError("HTTP 429")
        return sample(p)

    def detail(m, hs, p, mode, key):
        raw = sample(p)
        raw["records"] = [r for r in raw["records"] if r["reporterCode"] == m]
        return raw

    monkeypatch.setattr(ui_state, "cached_ranking", fetch)
    monkeypatch.setattr(ui_state, "cached_product", detail)
    monkeypatch.setattr(ui_state, "release_details", lambda f: ({}, "", {}))
    at = app()
    at.radio(key="data_mode").set_value(MODE_PUBLIC_PREVIEW).run()
    at.segmented_control(key="rank_source").set_value("api").run()
    at.selectbox(key="rank_year_Annual").set_value(2025).run()
    assert not calls
    at.button(key="rank_submit").click().run()
    assert at.error and len(calls) == 1
    at.run()
    assert len(calls) == 1
    at.button(key="rank_submit").click().run()
    assert calls[1:] == [2025, 2024] and not at.exception
    at.selectbox(key="rank_pick_699_1").set_value(458).run()
    at.button(key="rank_open").click().run()
    assert (
        not at.exception
        and "Malaysia" in at.info[0].value
        and "0.75%" in at.info[0].value
    )


def test_ties_and_zero_share():
    batches = saved_ranking("090230", (2025,), (2024,))
    batches[96, 2025]["values"][699] = 0
    batches[104, 2025]["values"][699] = 0
    rows = ranked(batches, 699, (2025,), (2024,), "share", True)
    assert [(r["rank"], r["share"]) for r in rows[:2]] == [(1, 0), (1, 0)]
    assert rows[2]["rank"] == 3 and rows[-1]["rank"] is None


def test_cache_and_refresh(monkeypatch):
    calls = []

    class Client:
        def fetch_ranking(self, regions, exp, product, p):
            calls.append(p)
            return sample(p)

    monkeypatch.setattr(ui_state, "_get_preview_client", lambda: Client())
    monkeypatch.setattr(ui_state, "_result_to_dict", lambda x: x)
    args = (destinations(699), 699, "090230", 2025, MODE_PUBLIC_PREVIEW)
    ui_state.cached_ranking.clear()
    ui_state.cached_ranking(*args)
    ui_state.cached_ranking(*args)
    assert calls == [2025]
    ui_state.clear_live_caches()
    ui_state.cached_ranking(*args)
    assert calls == [2025, 2025]
    ui_state.cached_ranking.clear()
