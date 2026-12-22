from streamlit.testing.v1 import AppTest

from trade_intel.constants import MODE_OFFLINE_DEMO
from trade_intel.language import LANGUAGES


def test_entry_before_network_and_language(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "requests.Session.get", lambda *args, **kwargs: calls.append(args)
    )
    app = AppTest.from_file("../app.py", default_timeout=20)
    app.run()
    assert not app.exception and not calls and not app.slider
    assert len(app.image) == 1
    assert any("Explore trade across Asia" in h.proto.body for h in app.get("html"))
    for language in reversed(LANGUAGES[1:]):
        app.segmented_control(key="intro_language").set_value(language).run()
        assert app.session_state["language"] == language
        assert len(app.image) == 1
        assert not any(
            "Explore trade across Asia" in h.proto.body for h in app.get("html")
        )
    assert not calls and not app.exception
    app.session_state["data_mode"] = MODE_OFFLINE_DEMO
    app.button(key="welcome_enter").click().run()
    assert not app.exception and app.session_state["welcome_seen"]
    assert app.selectbox(key="language").value == LANGUAGES[1]
    app.switch_page("app_pages/market_opportunity.py").run()
    assert not app.exception and not any(b.key == "welcome_enter" for b in app.button)
    assert not calls

