import pytest

from trade_intel.constants import ECONOMY_NAMES
from trade_intel.market import compare, dependency, saved_batches
from trade_intel.routes import ANCHORS, project, route_svg


def test_all_markets_have_visible_pins():
    assert set(ANCHORS) == set(ECONOMY_NAMES)
    for code in ANCHORS:
        x, y = project(code)
        assert 17 <= x <= 783 and 17 <= y <= 493


def test_links_and_shares():
    rows = compare(saved_batches("090230"), (156, 702), 699, (2025,), (2024,))
    assert dependency(rows[0], 3) == pytest.approx(
        100 * (6353858 + 3399000 + 3078235) / 25875284
    )
    assert dependency(rows[0], 1) == pytest.approx(100 * 6353858 / 25875284)
    assert route_svg(699, rows, ECONOMY_NAMES.get).count('class="ati-link"') == 2
    rows[0]["origin"] = None
    rows[1]["origin"] = 0
    assert "ati-link" not in route_svg(699, rows, ECONOMY_NAMES.get)


def test_incomplete_rankings():
    assert dependency({"world": 10, "top": [(1, 3)]}, 3) is None
    assert dependency({"world": 0, "top": [(1, 0)]}, 1) is None
    assert dependency({"world": None, "top": [(1, 1)]}, 1) is None
