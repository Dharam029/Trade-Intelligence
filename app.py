"""Asia Trade Intelligence — modern minimal web-application entry point.

Run locally with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from trade_intel.blueprint_ui import render_page_scroll_blueprint
from trade_intel.components import render_trade_guide_popover
from trade_intel.constants import (
    BLOC_OPTIONS,
    DATA_MODE_OPTIONS,
    LOGO_IMAGE_PATH,
    MODE_OFFLINE_DEMO,
)
from trade_intel.language import LANGUAGES, t, tr
from trade_intel.period_ui import calendar_controls, publication_panel, render_monthly
from trade_intel.ui_state import (
    clear_live_caches,
    get_effective_api_key,
    init_shared_state,
)
from trade_intel.welcome import welcome

st.set_page_config(
    page_title="Asia Trade Intelligence",
    page_icon=str(LOGO_IMAGE_PATH) if LOGO_IMAGE_PATH.exists() else ":material/public:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if LOGO_IMAGE_PATH.exists() and st.session_state.get("welcome_seen"):
    st.logo(str(LOGO_IMAGE_PATH), size="large")

init_shared_state()

pages = [
    st.Page(
        "app_pages/overview.py",
        title=t("Overview"),
        icon=":material/storefront:",
        default=True,
        help=(
            "Trade corridor overview with KPI sparklines, annual trends, "
            "coverage health, and quick corridor cards."
        ),
    ),
    st.Page(
        "app_pages/explorer.py",
        title=t("Explorer"),
        icon=":material/query_stats:",
        help=(
            "Annual bilateral trade table, trade balance chart, growth rates, "
            "and CSV/metadata downloads."
        ),
    ),
    st.Page(
        "app_pages/asean_partners.py",
        title=t("ASEAN partners"),
        icon=":material/public:",
        help=(
            "Compare individual ASEAN member economies, concentration (HHI), "
            "rankings, and reporting gaps by year."
        ),
    ),
    st.Page(
        "app_pages/mirror_check.py",
        title=t("Mirror check"),
        icon=":material/compare_arrows:",
        help=(
            "Cross-check what one economy reports selling against what the partner "
            "reports buying — uncover real-world mirror trade gaps."
        ),
    ),
    st.Page(
        "app_pages/market_opportunity.py",
        title=t("Market Opportunity Finder"),
        icon=":material/travel_explore:",
        url_path="market_opportunity",
    ),
    st.Page(
        "app_pages/supply_chain.py",
        title=t("Supply Chain Intelligence"),
        icon=":material/hub:",
        url_path="supply_chain",
    ),
    st.Page(
        "app_pages/landed_cost.py",
        title=t("Market Entry & Landed Cost"),
        icon=":material/calculate:",
        url_path="landed_cost",
    ),
    st.Page(
        "app_pages/methodology.py",
        title=t("Methodology"),
        icon=":material/menu_book:",
        help=(
            "Connection settings, API key setup, formulas, UN Comtrade codes, "
            "and data limitations."
        ),
    ),
]

page = st.navigation(
    pages, position="top" if st.session_state.get("welcome_seen") else "hidden"
)
welcome()

# Larger, clearer top navigation bar + tighter overall vertical rhythm matching the
# warm off-white blueprint aesthetic (#F4F2EC canvas, #FCFBF8 pills, #DFDDD4 borders).
st.html(
    """
<style>
  [data-testid="stHeader"] {
    background: #F4F2EC !important;
    border-bottom: 1px solid #DFDDD4 !important;
    min-height: 64px !important;
    height: auto !important;
    padding: 0.35rem 1.25rem !important;
    box-shadow: 0 1px 0 rgba(18, 20, 23, 0.02);
  }
  [data-testid="stHeader"] [data-testid="stToolbar"] {
    min-height: 52px !important;
    height: auto !important;
    padding: 0 !important;
    align-items: center !important;
  }
  [data-testid="stHeaderLogoContainer"] {
    margin-right: 0.9rem !important;
    display: flex !important;
    align-items: center !important;
  }
  [data-testid="stHeaderLogoContainer"] img[data-testid="stLogo"],
  [data-testid="stHeaderLogoContainer"] img[data-testid="stHeaderLogo"],
  img[data-testid="stHeaderLogo"] {
    height: 46px !important;
    width: auto !important;
    max-height: 46px !important;
    border-radius: 0 !important;
  }
  [data-testid="stTopNav"],
  [data-testid="stTopNav"] > div {
    display: flex !important;
    align-items: center !important;
    gap: 0.35rem !important;
  }
  [data-testid="stTopNavLinkContainer"] {
    display: flex !important;
    align-items: center !important;
  }
  [data-testid="stTopNavLink"],
  [data-testid="stTopNavSection"] {
    font-size: 15.5px !important;
    line-height: 1.25 !important;
    font-weight: 500 !important;
    padding: 0.48rem 0.95rem !important;
    min-height: 42px !important;
    border-radius: 10px !important;
    gap: 0.45rem !important;
    color: #3E424A !important;
    border: 1px solid transparent !important;
    transition: background 140ms ease, color 140ms ease, border-color 140ms ease, box-shadow 140ms ease !important;
  }
  [data-testid="stTopNavLink"]:hover,
  [data-testid="stTopNavSection"]:hover {
    background: #EAE7DE !important;
    color: #121417 !important;
  }
  [data-testid="stTopNavLink"][aria-current="page"] {
    background: #FCFBF8 !important;
    color: #121417 !important;
    font-weight: 600 !important;
    border-color: #D7D4CA !important;
    box-shadow: 0 1px 2px rgba(18, 20, 23, 0.05), 0 4px 10px -6px rgba(18, 20, 23, 0.14) !important;
  }
  [data-testid="stTopNavLink"] [data-testid="stIconMaterial"],
  [data-testid="stTopNavLink"] span[translate="no"] {
    font-size: 1.2rem !important;
    line-height: 1 !important;
  }
  [data-testid="stTopNavLink"][aria-current="page"] [data-testid="stIconMaterial"],
  [data-testid="stTopNavLink"][aria-current="page"] span[translate="no"] {
    color: #2E6FFF !important;
  }
  /* Remove phantom vertical spacing from the hidden scroll-blueprint mount */
  .st-key-ati_page_scroll_bp {
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: hidden !important;
  }
  .st-key-trade_body > [data-testid="stVerticalBlock"] {
    gap: 0.9rem !important;
  }
  .st-key-trade_filters { container-type: inline-size; }
  @container (max-width: 1120px) {
    .st-key-trade_filters [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) {
      flex-wrap: wrap !important;
    }
    .st-key-trade_filters [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4)) > [data-testid="stColumn"] {
      flex: 1 1 min(100%, max(300px, 45%)) !important;
    }
  }
  .st-key-trade_body .ati-link {
    stroke-dasharray: 1; stroke-dashoffset: calc(1 - var(--bp-progress, 1));
    stroke-linecap: round;
  }
  .st-key-trade_body .ati-share {
    transform-origin: left; transform: scaleX(var(--bp-progress, 1));
  }
  /* Native charts and controls must stay readable throughout their reveal. */
  .st-key-trade_body .stElementContainer[data-bp-state="pending"] { opacity: 0.85; }
  .st-key-trade_body .stElementContainer:is([data-bp-state="drafting"], [data-bp-state="paused"]) {
    opacity: calc(0.85 + 0.15 * var(--bp-progress, 0));
  }
  .st-key-trade_body .stElementContainer:is([data-bp-state="drafting"], [data-bp-state="paused"]):has(canvas, [data-testid*="Chart"]):not(:focus-within) {
    clip-path: inset(-5px calc(var(--bp-inset, 0%) - 5px) -5px -5px);
  }
  @media (max-width: 760px) {
    [data-testid="stHeader"] {
      padding: 0.25rem 0.65rem !important;
    }
    [data-testid="stTopNavLink"],
    [data-testid="stTopNavSection"] {
      font-size: 14px !important;
      padding: 0.4rem 0.7rem !important;
      min-height: 36px !important;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .st-key-trade_body [data-bp-state="pending"] {
      opacity: 1 !important;
    }
  }
</style>
"""
)

# Minimal storefront-style header and inline filter toolbar shared across pages.
with st.container(horizontal=True, vertical_alignment="center"):
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        if LOGO_IMAGE_PATH.exists():
            st.image(
                str(LOGO_IMAGE_PATH),
                width=68,
                alt="Asia Trade Intelligence compass and Asia map logo",
            )
        with st.container(gap=None):
            st.markdown("### " + t("Asia Trade Intelligence"))
            st.caption(
                tr(
                    "India, China and ASEAN \xb7 Merchandise trade in current US dollars",
                    "\u5370\u5ea6\u3001\u4e2d\u56fd\u548c\u4e1c\u76df \xb7 \u8d27\u7269\u8d38\u6613\uff08\u73b0\u4ef7\u7f8e\u5143\uff09",
                    "\u5370\u5ea6\u3001\u4e2d\u570b\u548c\u6771\u5354 \xb7 \u8ca8\u7269\u8cbf\u6613\uff08\u73fe\u50f9\u7f8e\u5143\uff09",
                )
            )
    with st.container(horizontal=True, horizontal_alignment="right", width="content"):
        st.selectbox(
            "Language / \u8bed\u8a00 / \u8a9e\u8a00",
            LANGUAGES,
            key="language",
            label_visibility="collapsed",
            width=135,
        )
        render_trade_guide_popover()
        with st.popover(t("Data source"), icon=":material/database:"):
            st.radio(
                t("Connection mode"),
                options=list(DATA_MODE_OPTIONS),
                format_func={v: t(v) for v in DATA_MODE_OPTIONS}.__getitem__,
                key="data_mode",
                help=(
                    "Public preview pulls official UN Comtrade data with no API key "
                    "(up to 500 records/query). Subscription key uses the full endpoint. "
                    "Offline demo uses sample numbers for practice."
                ),
            )
            effective_key, key_source = get_effective_api_key()
            st.caption(f"API key status: **{key_source}**")
            if st.session_state.data_mode != MODE_OFFLINE_DEMO and st.button(
                t("Refresh cached data"),
                icon=":material/refresh:",
                width="stretch",
                key="global_refresh_btn",
            ):
                clear_live_caches()
                st.session_state.pop('supply_result', None)
                st.toast(
                    "Live cache cleared — reloading data.", icon=":material/refresh:"
                )

if page.url_path in ("market_opportunity", "supply_chain", "landed_cost"):
    for k in list(st.session_state):
        if k in ("reporter_bloc", "partner_bloc", "frequency") or k.startswith(
            ("monthly_", "annual_", "through_")
        ):
            st.session_state[k] = st.session_state[k]
    with st.container(key="trade_body"):
        render_page_scroll_blueprint()
        page.run()
else:
    # Ensure partner always differs from reporter when user switches reporter.
    def compatible(a, b):
        return a != b and not (a.startswith("ASEAN") and b.startswith("ASEAN"))

    if not compatible(st.session_state.partner_bloc, st.session_state.reporter_bloc):
        fallback_partner = next(
            b for b in BLOC_OPTIONS if compatible(b, st.session_state.reporter_bloc)
        )
        st.session_state.partner_bloc = fallback_partner

    with st.container(border=True, key="trade_filters"):
        col_rep, col_par, col_freq, col_yrs = st.columns(
            [1.44, 1.15, 0.82, 1.25], vertical_alignment="top"
        )
        with col_rep:
            st.segmented_control(
                t("Who is reporting?"),
                options=list(BLOC_OPTIONS),
                required=True,
                format_func={v: t(v) for v in BLOC_OPTIONS}.__getitem__,
                key="reporter_bloc",
                width="stretch",
                help="Whose official customs records we look at.",
            )
        partner_options = [
            b for b in BLOC_OPTIONS if compatible(b, st.session_state.reporter_bloc)
        ]
        with col_par:
            st.segmented_control(
                t("Trading with"),
                options=partner_options,
                required=True,
                format_func={v: t(v) for v in BLOC_OPTIONS}.__getitem__,
                key="partner_bloc",
                width="stretch",
                help="The country or group they are buying from and selling to.",
            )
        with col_yrs:
            selection = calendar_controls(col_freq)

    if selection is not None:
        publication_panel(selection)
        with st.container(key="trade_body"):
            render_page_scroll_blueprint()
            if selection[0] == "M":
                render_monthly(
                    next(
                        (
                            name
                            for name in (
                                "Overview",
                                "Explorer",
                                "ASEAN partners",
                                "Mirror check",
                                "Methodology",
                            )
                            if t(name) == page.title
                        ),
                        page.title,
                    ),
                    selection[1],
                )
            else:
                page.run()
