# Asia Trade Intelligence

Explore merchandise trade between India, China and ASEAN using Python, Streamlit, Pandas, Apache ECharts and the existing blueprint components. All live amounts are current US dollars from UN Comtrade. Corridor views use HS TOTAL and the Finder uses individual HS6 products.

## Start on Windows

From the TRADE folder, if the virtual environment already exists, run

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. The usual address is [localhost:8501](http://localhost:8501).

On a fresh copy, run `py -m venv .venv` and `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` before starting.

## First visit

Choose English, Simplified Chinese or Traditional Chinese in the animated introduction. Use the top-right close button, Escape or Enter dashboard to continue. The welcome appears once per Streamlit session before live data loads. A fresh session shows it again. The introduction supports reduced motion.

## Market Opportunity Finder

Open [Market Opportunity Finder](http://localhost:8501/market_opportunity) directly after starting Streamlit. The saved India tea example works without live requests. Switch between HS 090230 and 090240, inspect the regional trade map, largest supplier share, top-three share and supplier rankings and export the figures. Live comparison uses the selected source for identical annual, monthly or year-to-date windows. Read the [two-minute demo and methodology](docs/MARKET_FINDER.md).

The header language menu supports English, Simplified Chinese and Traditional Chinese for navigation, common controls and Finder content. Some original page explanations, reference names, export fields and technical messages remain English. The horizontal chart reveal is retained with a short ease-out for native charts. Text remains readable while charts draw.

## Using the dashboard

1. Choose **Data source**. The default uses the public API without a key, or the subscription API if a key is configured. Offline demo is a separate, synthetic annual fixture with its own dates.
2. Select the reporter and partner. ASEAN-10 is a fixed group. ASEAN-11 includes Timor-Leste starting with November 2025 monthly and the 2026 annual period once that year has ended and data is available.
3. Choose **Annual** for a range from 2015 through the latest eligible release. Choose **Monthly** for one year and an end month. Monthly mode is available only for live sources.
4. Expand the publication calendar to inspect 13 separate reporting economies. A published dataset can lack a particular bilateral flow. Check the observed period, pair counts and refresh timestamp before interpreting changes.
5. Compare the latest monthly observation with the year-to-date panel. A partial subtotal covers fully reported months only. Annual figures always come from annual records.
6. Use **Explorer** for annual exports and the research brief. Monthly views include observation CSV and query metadata. **Mirror check** retrieves the opposite reporting perspective independently.
7. Use **Data source → Refresh cached data** to recheck releases and observations. Successful checks expire after six hours and observations after 24 hours on subsequent app runs. The app does not poll in the background.

Animation defaults to 0.7×. The speed button switches to 1× in place. Replay restarts the reveal and reduced-motion preferences bypass it.

## Project guide

- [Product requirements](docs/PRD.md)
- [API contract and verification](docs/API.md)
- [Data methodology](docs/DATA_METHODOLOGY.md)
- [Architecture](docs/ARCHITECTURE.md)

## Setup Guide (Windows / Python 3.11 or 3.12)

### 1. Install Python 3.12

If Python is not yet installed (e.g. `python --version` opens the Microsoft Store):

1. Download **Python 3.12** from <https://www.python.org/downloads/windows/> (or install via `winget install Python.Python.3.12`).
2. **Important:** Check **"Add python.exe to PATH"** during installation.
3. Open a new PowerShell window and verify:
   ```powershell
   python --version
   ```

### 2. Create a virtual environment & install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure your UN Comtrade API key (optional for public preview and offline use)

Obtain a free subscription key from <https://comtrade.un.org/en/api-docs>, then copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set:

```env
UN_COMTRADE_API_KEY=your_real_subscription_key
```

For Streamlit Community Cloud deployment, use `.streamlit/secrets.toml.example` as a template and add `UN_COMTRADE_API_KEY` in the app's **Secrets** settings. Never commit `.env` or `.streamlit/secrets.toml`.

### 4. Run the dashboard

```powershell
streamlit run app.py
```

### 5. Run automated tests & linter

```powershell
pytest -v
ruff check app.py app_pages trade_intel tests
node --test tests/motion.test.cjs
```

Node.js is only needed for the JavaScript tests. The app runs without a Node build step.

## Methodology & Caveats

See [docs/DATA_METHODOLOGY.md](docs/DATA_METHODOLOGY.md) for indicator formulas, UN Comtrade code notes (e.g., India is `699`, not M49 `356`), ASEAN-10 vs. Timor-Leste scope, mirror-statistics caveats, and missing-data rules.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the layered architecture and security design.

## Official References

- [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs)
- [UN Comtrade subscription limits](https://comtrade.un.org/en/subscriptions)
- [UN Comtrade reporter & partner reference tables](https://comtrade.un.org/en/reference-tables)
- [ASEAN announcement on Timor-Leste's admission (26 Oct 2025)](https://asean.org/forging-a-new-era-timor-leste-admitted-into-asean/)
- [Streamlit caching docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data)
- [Streamlit secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

## Supply Chain Intelligence

Open [Supply Chain Intelligence](http://localhost:8501/supply_chain) after starting Streamlit. The saved example compares India's annual imports of processors and controllers (HS 854231) in 2025 and 2024. Select a named supplier, adjust the hypothetical reduction, then inspect the origin table and download CSV. Supplier shares measure dependence by trade value. They cannot establish production capacity.

Turn off the saved example for live analysis. Select public preview or a configured subscription under Data source. Pick an importer, search by HS 2022 name or code, choose Annual, Monthly or YTD and press Load imports. After clearing caches, load again. A long YTD comparison requests up to 24 periods. Missing months make the affected totals unknown.

For the exporter's perspective, open Market Opportunity Finder and use Product Explorer and Market Ranking. Sort by imports, growth or exporter share and compare two destinations. See [project report](docs/PROJECT_REPORT.md) and [methodology](docs/DATA_METHODOLOGY.md).

## Market Entry & Landed Cost

Open [the calculator](http://localhost:8501/landed_cost) after launching Streamlit. Select the product origin, HS 2022 code and two different destinations. Enter USD costs for each shipment. Product cost and net price are per unit. Freight, insurance and fees cover the shipment. Enter a percentage duty, such as 10 for 10%. Blank fields remain unknown. The calculator runs offline.

Review the [WTO](https://ttd.wto.org/en) and [ITC](https://www.macmap.org/) references and verify the applicable national rates, origin rules and taxes. Confirm the check to download both scenarios as CSV. Changing assumptions requires a fresh confirmation.

## Export Strategy Report

Open Market Opportunity Finder and choose Saved tea, Live comparison, or a detailed pair from Explore & rank. Scroll below the CSV download. Set a hypothetical reduction, optionally record sourced Assam retail observations for the India tea case, and download the HTML brief. Open it offline and use Print to save a PDF. The report uses the current interface language.

To include cost assumptions, first confirm the inputs in Market Entry & Landed Cost. Return to Finder with the same origin, HS code and two destinations, then select the cost checkbox. Only the latest checked pair is retained in the session. Review the file before sharing because it contains any notes and costs you include.

## Release quality check · 23 December 2026

The eight pages are Overview, Explorer, ASEAN partners, Mirror check, Market Opportunity Finder, Supply Chain Intelligence, Market Entry & Landed Cost and Methodology.

- The Finder, CSV, strategy brief and disruption choices use a shared named-supplier rule. World, the importer itself, residual groups such as Other Asia, nes and Europe EU, nes, and unrecognized codes cannot enter the named ranking. World totals and the reported-origin HHI still include grouped values as described in the methodology.
- A failed Finder comparison now waits for an explicit retry. Check the data source and select Compare markets again. No estimates replace unavailable observations.
- The mobile chart toolbar wraps to keep Replay accessible. Supplier labels wrap at narrow widths.
- 103 Python tests and five JavaScript motion tests passed. Ruff passed. Streamlit tests exercised all eight pages in English, Simplified Chinese and Traditional Chinese. Desktop and 390 × 844 browser checks covered all eight pages. The Finder was also inspected in both Chinese scripts and at 0.7× and 1×. Some official names and older explanations remain English.
- Live checks covered a public ASEAN corridor with partial coverage and a real connection failure in the Python client. HTTP 400, 401, 429 and server errors were simulated. Actual subscription access and live throttling remain unverified.
- The included Indian_Tea_Strategy_Brief.html was regenerated. Print styles repeat table headers and keep charts together. HTML structure and print rules were checked. PDF output was not visually verified. Before distribution, open the brief in a browser, choose Print → Save as PDF and inspect the charts, page breaks, source links and Chinese characters when applicable.

This archive contains source, sample data, tests and documentation. It has not been published.


## Indian Tea: Implications for an Assam Producer

Open either saved tea product in Finder and download the strategy brief for both pack sizes, verified USD/kg values and research priorities. See [case notes](docs/MARKET_FINDER.md). The supply disruption simulator remains available.
