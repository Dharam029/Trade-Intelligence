"""Headless UI tests using Streamlit AppTest for the multipage web app."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from trade_intel.constants import MODE_OFFLINE_DEMO, MODE_SUBSCRIPTION_API

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _run_offline_app(timeout: float = 10.0) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=timeout)
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_OFFLINE_DEMO
    at.run()
    return at


def test_overview_renders_offline_demo_without_errors():
    at = _run_offline_app()
    assert not at.exception
    assert len(at.echarts_chart) == 1
    assert len(at.get("bidi_component")) >= 1


def test_corridor_card_switches_to_asean_india():
    at = _run_offline_app()
    at.button(key="corridor_asean_india").click().run()
    assert not at.exception
    assert at.session_state["reporter_bloc"] == "ASEAN-10"
    assert at.session_state["partner_bloc"] == "India"


def test_missing_subscription_key_shows_recovery_card_not_crash():
    at = AppTest.from_file(APP_PATH, default_timeout=10.0)
    at.session_state["welcome_seen"] = True
    at.session_state["data_mode"] = MODE_SUBSCRIPTION_API
    at.session_state["session_api_key"] = ""
    at.run()
    assert not at.exception
    assert at.error
    assert at.button(key="recover_public_preview") is not None
    assert at.button(key="recover_offline_demo") is not None


def test_cached_loaders_return_plain_pickle_safe_dicts():
    """Prevent UnserializableReturnValueError across Streamlit hot reloads."""
    import pickle

    from trade_intel.ui_state import cached_load_sample

    payload = cached_load_sample()
    assert isinstance(payload, dict)
    assert pickle.loads(pickle.dumps(payload))["record_count"] == payload["record_count"]


def test_all_multipage_views_render_in_offline_mode():
    for page_path in (
        "app_pages/explorer.py",
        "app_pages/asean_partners.py",
        "app_pages/mirror_check.py",
        "app_pages/methodology.py",
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=10.0)
        at.session_state["welcome_seen"] = True
        at.session_state["data_mode"] = MODE_OFFLINE_DEMO
        at.session_state["reporter_bloc"] = "ASEAN-10"
        at.session_state["partner_bloc"] = "India"
        at.run()
        at.switch_page(page_path).run()
        assert not at.exception, f"{page_path} raised: {at.exception}"
