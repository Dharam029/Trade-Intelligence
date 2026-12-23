from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel import ui_state
from trade_intel.comtrade_client import ComtradeRateLimitError, ComtradeTimeoutError
from trade_intel.constants import MODE_OFFLINE_DEMO, MODE_PUBLIC_PREVIEW
from trade_intel.language import LANGUAGES
from trade_intel.market import compare, comparison_csv, dependency
from trade_intel.strategy import brief


@pytest.mark.parametrize("lang", LANGUAGES)
def test_each_page(lang):
    at = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=60)
    at.session_state["welcome_seen"] = True
    at.session_state["language"] = lang
    at.session_state["data_mode"] = MODE_OFFLINE_DEMO
    pages = sorted(Path("app_pages").glob("*.py"))
    assert len(pages) == 8
    for page in pages:
        at.switch_page(page.as_posix()).run()
        assert not at.exception, page
        assert at.session_state["language"] == lang


def test_groups():
    vals = {
        0: 100,
        492: 40,
        490: 20,
        830: 10,
        536: 8,
        849: 6,
        699: 6,
        144: 5,
        704: 4,
        458: 1,
    }
    data = {
        (m, p): {
            "values": vals,
            "count": len(vals),
            "released": None,
            "retrieved": "fixture",
        }
        for m in [156, 702]
        for p in [2025, 2024]
    }
    rows = compare(data, [156, 702], 699, (2025,), (2024,))
    for row in rows:
        assert row["world"] == 100 and row["seen"] == 4
        assert dependency(row, 3) == 15
        assert row["top"] == [(699, 6), (144, 5), (704, 4), (458, 1)]
    args = (rows, data, 699, "090230", "Annual", (2025,), (2024,), "fixture")
    for output in (brief(*args, 25), comparison_csv(*args).decode()):
        assert "Europe EU" not in output and "Channel Islands" not in output


@pytest.mark.parametrize("error", [ComtradeRateLimitError, ComtradeTimeoutError])
def test_finder_network_failure(monkeypatch, error):
    calls = []

    def fail(*args):
        calls.append(args)
        raise error("test")

    monkeypatch.setattr(ui_state, "release_details", lambda *_: ({}, None, {}))
    monkeypatch.setattr(ui_state, "cached_product", fail)
    at = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=45)
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_PUBLIC_PREVIEW
    at.switch_page("app_pages/market_opportunity.py").run()
    at.segmented_control(key="finder_view").set_value("live").run()
    at.button(key="finder_run").click().run()
    assert at.error and not at.exception and not at.table
    at.run()
    assert len(calls) == 1
