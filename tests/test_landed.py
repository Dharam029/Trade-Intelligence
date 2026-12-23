from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from trade_intel.landed import estimate
from trade_intel.language import LANGUAGES


def test_calculation():
    x = estimate(100, 8, 150, 50, 10, 100, 15)
    assert x["shipment_usd"] == 1200
    assert x["landed_unit_usd"] == x["break_even_usd"] == 12
    assert x["gross_margin_pct"] == 20
    assert estimate(1, 10, 0, 0, 0, 0, 5)["gross_margin_pct"] == -100
    assert estimate(1, 10, 0, 0, 0, 0, 0)["gross_margin_pct"] is None
    for i in range(7):
        args = [1] * 7
        args[i] = None
        result = estimate(*args)
        assert result["gross_margin_pct"] is None
        assert (result["landed_unit_usd"] is None) == (i != 6)
    for bad in [0, -1, 1.5, float("inf")]:
        with pytest.raises(ValueError):
            estimate(bad, 1, 0, 0, 0, 0, 1)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_ui(lang):
    at = AppTest.from_file(str(Path("app.py").resolve()), default_timeout=40)
    at.session_state["welcome_seen"] = True
    at.session_state["language"] = lang
    at.switch_page("app_pages/landed_cost.py").run()
    assert not at.exception
    assert len(at.number_input) == 14
    for widget, x in zip(
        at.number_input, [100, 8.0, 150.0, 50.0, 10.0, 100.0, 15.0] * 2
    ):
        widget.set_value(x)
    at.run()
    assert not at.exception
    assert at.table[0].value.iloc[-1, 0] == "20.00%"
    at.checkbox[-1].check().run()
    assert not at.get("download_button")[-1].proto.disabled
    at.number_input[1].set_value(9.0).run()
    assert at.get("download_button")[-1].proto.disabled
