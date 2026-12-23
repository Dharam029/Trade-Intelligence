from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel.constants import MODE_OFFLINE_DEMO
from trade_intel.language import LANGUAGES
from trade_intel.market import compare, saved_batches
from trade_intel.strategy import brief


@pytest.mark.parametrize("hs", ["090230", "090240"])
def test_brief(hs):
    batches = saved_batches(hs)
    rows = compare(batches, (156, 702), 699, (2025,), (2024,))
    page = brief(
        rows,
        batches,
        699,
        hs,
        "Annual",
        (2025,),
        (2024,),
        "UN Comtrade",
        25,
        "<script>test</script>",
    )
    assert "&lt;script&gt;" in page and "<script>" not in page
    assert "Assam" in page and "India-wide" in page and page.count("<figure>") == 2
    assert "<th>HHI</th><td>Unknown</td>" in page
    assert page.count("cmdCode=" + hs + "&amp;flowCode") == 4
    if hs == "090230":
        assert "48,587.00" in page and "9.22%" in page


def test_partial_ytd():
    periods = (202601, 202602)
    prior = (202501, 202502)
    batches = {
        (m, p): {"values": {}, "retrieved": "today", "released": None, "count": 0}
        for m in [156, 702]
        for p in periods + prior
    }
    rows = compare(batches, (156, 702), 699, periods, prior)
    page = brief(rows, batches, 699, "854231", "YTD", periods, prior, "UN", 25)
    assert (
        "0/2" in page
        and "Assam" not in page
        and "0.00%" not in page
        and "/C/A/" not in page
    )


@pytest.mark.parametrize("lang", LANGUAGES)
def test_cost_handoff(lang):
    at = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45)
    at.session_state["welcome_seen"] = True
    at.session_state["language"] = lang
    at.session_state["data_mode"] = MODE_OFFLINE_DEMO
    at.switch_page("app_pages/landed_cost.py").run()
    for widget, x in zip(
        at.number_input, [100, 8.0, 150.0, 50.0, 10.0, 100.0, 15.0] * 2
    ):
        widget.set_value(x)
    at.run()
    at.checkbox[-1].check().run()
    at.switch_page("app_pages/market_opportunity.py").run()
    assert not at.exception
    at.checkbox[-1].check().run()
    at.slider(key="brief_cut").set_value(50).run()
    assert not at.exception and len(at.get("download_button")) >= 2
    at.selectbox(key="finder_product_saved").set_value("090240").run()
    assert not at.exception and not any(c.value for c in at.checkbox)


def test_tea_evidence():
    from trade_intel.cases import unit

    data = saved_batches("090230")
    rows = compare(data, (156, 702), 699, (2025,), (2024,))
    page = brief(
        rows, data, 699, "090230", "Annual", (2025,), (2024,), "fixture", 25, "  "
    )
    for phrase in [
        "Indian Tea: Implications for an Assam Producer",
        "090240",
        "33.22%",
        "9.22%",
        "Profitability is untested",
        "re-export",
        "Other Asia, nes",
        "10.92",
        "6.87",
        "3.05",
        "2.64",
    ]:
        assert phrase in page
    assert "Assam retail notes" not in page
    assert unit([data[156, 2025]], 0) == "Unknown"
    assert unit([data[156, 2025], data[156, 2024]], 699) == "Unknown"


@pytest.mark.parametrize(
    "flag,expected", [(False, "5.00"), (True, "Unknown"), (None, "Unknown")]
)
def test_weight_flags(flag, expected):
    from trade_intel.cases import unit
    from trade_intel.market import batch

    row = {
        "period": "2025",
        "reporterCode": 156,
        "partnerCode": 699,
        "cmdCode": "090230",
        "flowCode": "M",
        "primaryValue": 100,
        "netWgt": 20,
        "isNetWgtEstimated": flag,
    }
    assert (
        unit([batch({"records": [row], "retrieved_at": "2026-12-23"})], 699) == expected
    )
