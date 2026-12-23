from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel import supply as sc
from trade_intel import ui_state
from trade_intel.comtrade_client import ComtradeRateLimitError, ComtradeResponseError
from trade_intel.constants import MODE_PUBLIC_PREVIEW
from trade_intel.language import LANGUAGES


def test_india_snapshot():
    batches = sc.saved()
    current, prior = (sc.exposure(batches, (p,)) for p in [2025, 2024])
    assert [len(current.values), len(prior.values)] == [72, 75]
    assert current.hhi == pytest.approx(2510.544685)
    assert prior.hhi == pytest.approx(2808.429201)
    assert current.world == 16575852286.543
    assert not sc.named(490, 699) and not sc.named(699, 699)
    assert sc.named(156, 699)
    assert sc.disruption(current, 156, 25) == pytest.approx(
        (1264965505.5865, 7.631), abs=0.001
    )
    assert sc.disruption(current, 156, 0) == (0, 0)
    with pytest.raises(ValueError):
        sc.disruption(current, 156, 101)
    delta = next(d for c, a, b, d in sc.changes(current, prior) if c == 156)
    assert delta == pytest.approx(
        100 * (5059862022.346 / 16575852286.543 - 5325437800.676 / 14489625975.075)
    )


def test_gaps_and_rounding():
    data = {
        202501: {"values": {0: 100, 156: 60, 392: 40}},
        202502: {"values": {0: 100, 156: 100}},
    }
    result = sc.exposure(data, (202501, 202502))
    assert (
        result.world == 200
        and result.hhi is None
        and result.shares == {156: 80, 392: None}
    )
    assert sc.exposure(data, (202501, 202503)).world is None
    with pytest.raises(ValueError):
        sc.exposure(data, (202501, 2025))
    for values in (
        {0: 0, 156: 0},
        {0: 100, 156: 99},
        {0: 100, 156: 100, 392: None},
        {156: 100},
    ):
        assert sc.exposure({2025: {"values": values}}, (2025,)).hhi is None


def test_response_dimensions():
    row = {
        "period": 2025,
        "reporterCode": 699,
        "cmdCode": "854231",
        "freqCode": "A",
        "flowCode": "M",
        "partner2Code": 0,
        "customsCode": "C00",
        "motCode": 0,
        "classificationCode": "H6",
        "partnerCode": 156,
        "primaryValue": 5059862022.346,
    }

    def parse(*rows):
        return sc.parse(
            {"records": rows, "retrieved_at": "2026-12-23"}, 699, "854231", 2025
        )

    assert parse(row)["values"][156] == row["primaryValue"]
    assert parse(dict(row, classificationCode="H5"))["excluded"] == 1
    assert parse(dict(row, primaryValue=None))["values"][156] is None
    for change in (
        {"period": 2024},
        {"freqCode": "M"},
        {"motCode": 1},
        {"flowCode": "X"},
        {},
    ):
        with pytest.raises(ComtradeResponseError):
            parse(row, dict(row, **change))


def page(lang):
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=40
    )
    app.session_state["welcome_seen"] = True
    app.session_state["language"] = lang
    app.session_state["data_mode"] = MODE_PUBLIC_PREVIEW
    return app.switch_page("app_pages/supply_chain.py").run()


@pytest.mark.parametrize("lang", LANGUAGES)
def test_example_ui(lang):
    at = page(lang)
    assert not at.exception and at.metric[1].value == "7.63%"
    at.slider(key="supply_cut").set_value(50).run()
    assert not at.exception and at.metric[0].value == "$2,529,931,011.17"


def test_rate_limit(monkeypatch):
    calls = []

    def limited(*args):
        calls.append(args)
        raise ComtradeRateLimitError("429")

    monkeypatch.setattr(ui_state, "release_details", lambda *_: (None, None, {}))
    monkeypatch.setattr(ui_state, "cached_product", limited)
    at = page("English")
    at.toggle(key="supply_example").set_value(False).run()
    next(b for b in at.button if b.label == "Load imports").click().run()
    assert not at.exception and len(calls) == 1 and not at.metric
    assert "rate limit" in at.warning[0].value


def test_preview_excerpt_through_live_controls(monkeypatch):
    import json

    excerpt = json.loads(
        (Path(__file__).parent / "fixtures/india_processors_excerpt.json").read_text(
            encoding="utf-8-sig"
        )
    )
    calls = []

    def fetch(importer, hs, p, *args):
        calls.append((importer, hs, p))
        return {"records": excerpt if p == 2025 else [], "retrieved_at": "2026-12-23"}

    monkeypatch.setattr(ui_state, "release_details", lambda *_: (None, None, {}))
    monkeypatch.setattr(ui_state, "cached_product", fetch)
    at = page("English")
    at.toggle(key="supply_example").set_value(False).run()
    next(s for s in at.selectbox if s.label == "Year").select(2025).run()
    next(b for b in at.button if b.label == "Load imports").click().run()
    assert not at.exception and at.metric[1].value == "7.63%"
    assert at.warning and "HHI" in at.warning[0].value
    at.slider(key="supply_cut").set_value(0).run()
    assert at.metric[0].value == "$0.00"
    assert calls == [(699, "854231", 2025), (699, "854231", 2024)]
