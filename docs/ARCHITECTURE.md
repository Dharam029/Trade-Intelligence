# System architecture

The existing Python and Streamlit app uses five pages, Pandas calculations, ECharts and viewport-aware custom components.

1. `app.py` manages navigation, source, reporter, partner and calendar controls. `period_ui.py` supplies the common release calendar and monthly view for the selected page. Annual pages remain in `app_pages`.
2. `ui_state.py` maintains session settings, cached public release indexes, public observations per period, authenticated observations per query and an independent offline fixture. Refresh clears live caches.
3. `comtrade_client.py` validates period formats, builds frequency-specific requests and handles authentication, pacing, retries and response validation. See [API contract](API.md).
4. `transform.py` filters aggregate dimensions, preserves nulls and deduplicates observations. The internal legacy year column holds the complete period identifier within one frequency. Monthly exports rename it to period and add frequency M.
5. `analytics.py` calculates pair coverage, flows, shares, growth and mirror differences. `periods.py` enforces calendar windows and applies the existing pair calculations within a single monthly year. The YTD calculation sums fully covered months only.
6. `blueprint_ui.py` assembles the dashboard using `viewport.js`, `panel_motion.js` and `page_motion.js`. Chart geometry mounts on visibility. The page still loads the selected dataset on the server. Animation speed is a browser-session preference.
7. `tests` contains mocked HTTP, transformation, analytics, Streamlit and JavaScript timing checks. Live release availability and browser rendering require separate verification.

The app reads credentials through its existing configuration and session controls. Keep secrets outside source control and exports. Do not deploy a populated local secrets file.

## Market Opportunity Finder

app_pages/market_opportunity.py bypasses the corridor query and reuses the shared shell, motion components and Comtrade client. trade_intel/market.py computes window comparisons. ui_state caches each live market, product, period and source. The saved extract and supplier names are local JSON resources. language.py keeps display translations separate from stable option values. See [sources and example](MARKET_FINDER.md).

The entry point registers the requested page, then trade_intel/welcome.py gates page execution on welcome_seen in session state. Language changes inside the dialog rerun only the dialog. trade_intel/routes.py renders inline SVG and bars from existing Finder results using the shared viewport progress. The map works offline with the saved example.
