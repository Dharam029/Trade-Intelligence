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

Open [the sixth page](http://localhost:8501/market_opportunity) directly after starting Streamlit. The saved India tea example works without live requests. Switch between HS 090230 and 090240, inspect the regional trade map, largest supplier share, top-three share and supplier rankings and export the figures. Live comparison uses the selected source for identical annual, monthly or year-to-date windows. Read the [two-minute demo and methodology](docs/MARKET_FINDER.md).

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
