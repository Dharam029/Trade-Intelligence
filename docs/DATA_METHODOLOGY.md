# Data Methodology & Limitations

This document records the statistical definitions, regional scope, UN Comtrade query rules, missing-data policies, and analytical caveats used by **Asia Trade Intelligence**.

## 1. Release calendar and observations

UN Comtrade publishes datasets by reporting economy and period. The [API contract](API.md) describes the public release index and public and authenticated observation requests. All amounts use nominal USD `primaryValue`, goods (`C`), HS TOTAL, exports (`X`) and imports (`M`). The app keeps aggregate second partner, customs and transport rows when these dimensions exist.

- Annual periods use YYYY. The current calendar year is excluded even if a dataset is listed. As of December 2026, 2025 is eligible for annual analysis wherever published.
- Monthly periods use YYYYMM. Select a year and a through month. The chart shows the latest observed month in that window. The cumulative panel uses the selected cutoff, so a missing final month remains visible in its denominator.
- Complete means every expected pair has non-null exports and imports. Partial means at least one observation exists but others are absent. No data means no usable observations. A dataset listing alone establishes none of these. Coverage does not certify finality. Monthly figures may be revised.
- The YTD denominator is January through the selected month inclusive. Only months with full coverage contribute to the four cumulative metrics. Missing months are skipped and explicitly counted as gaps. Without a complete month the subtotal is unavailable. An incomplete subtotal must not be compared with a full year. For ASEAN-11 in 2025, January through October lie outside membership and a full YTD figure is unavailable.
- Monthly growth uses the preceding calendar month within the selected year, a positive base and identical observed pairs. January is blank. Annual growth remains year over year. Monthly observations never supplement annual totals.
- The catalogue check and observation retrieval are separate timestamps. For a multi-request preview the dashboard conservatively shows the oldest batch time. A failed check leaves publication unknown and allows direct observation requests within the calendar window. An API error is not evidence of zero trade.

## 2. Regional Scope & UN Comtrade Codes

Historical comparisons cover **2015 onward** using a fixed **ASEAN-10** definition so year-over-year totals remain comparable:

| Economy | UN Comtrade Code | Group |
| --- | ---: | --- |
| India | 699 | Single economy |
| China | 156 | Single economy |
| Brunei Darussalam | 96 | ASEAN-10 |
| Cambodia | 116 | ASEAN-10 |
| Indonesia | 360 | ASEAN-10 |
| Lao PDR | 418 | ASEAN-10 |
| Malaysia | 458 | ASEAN-10 |
| Myanmar | 104 | ASEAN-10 |
| Philippines | 608 | ASEAN-10 |
| Singapore | 702 | ASEAN-10 |
| Thailand | 764 | ASEAN-10 |
| Viet Nam | 704 | ASEAN-10 |

- **Code caveat:** UN Comtrade reporting-area codes differ from UN M49 codes in several cases. India is **699** in UN Comtrade (whereas `356` is its UN M49 code).
- **Timor-Leste (code 626):** Admitted as ASEAN's 11th member on 26 October 2025. The fixed ASEAN-10 group excludes Timor-Leste. The separate ASEAN-11 option starts with the first full month after admission (November 2025) and the first full calendar year (2026).

## 3. Reporter Perspective & Mirror Statistics

All figures represent **one side's officially reported records**:

- Selecting **India** as reporter and **China** as partner displays India's reported exports (`X`) to China and India's reported imports (`M`) from China.
- Selecting **ASEAN-10** as reporter sums the observed declarations of the ten ASEAN member reporters for the chosen partner.

Mirror statistics (e.g., India's exports to China vs. China's imports from India) are **never** silently blended into a single series because they frequently differ due to CIF vs. FOB valuation, shipping/recording timing, partner attribution, re-exports, and reporting coverage.

## 4. Indicator Formulas

Let `X` be reported exports and `M` be reported imports from the selected reporting bloc's perspective:

| Indicator | Formula | Notes |
| --- | --- | --- |
| Total bilateral trade | `X + M` | Computed only when **both** `X` and `M` are observed. |
| Trade balance | `X - M` | Positive = surplus; negative = deficit (reporter perspective). |
| Export growth (%) | `(X_t / X_(t-1) - 1) × 100` | Requires contiguous years, `X_(t-1) > 0`, and identical observed pair coverage. |
| Import growth (%) | `(M_t / M_(t-1) - 1) × 100` | Same comparability rules as export growth. |
| Total trade growth (%) | `(T_t / T_(t-1) - 1) × 100` | Requires both X and M comparable across `t` and `t-1`. |
| Partner share (%) | `member value / observed group sum × 100` | Denominator is explicitly the sum of observed values in the selected slice. |
| Reporter/pair coverage | `observed usable pairs / expected pairs` | Displayed as numerator/denominator (e.g., `8/10`). |

## 5. Missing Data & Zero-Value Rules

1. A missing API row is **not** proof of zero trade and is preserved as `NaN` (blank).
2. Only explicit numeric `0` values reported by the source count as observed zero trade.
3. Aggregates with fewer observed pairs than expected are labelled **Partial coverage**.
4. Missing flows prevent calculating `total_trade_usd` or `trade_balance_usd` so partial sums are never misread as full bilateral totals.
5. Year-over-year growth rates are suppressed when prior-year data is missing, zero, non-contiguous, or differs in reporter–partner pair coverage.

## 6. Offline Demo Fixture

When running in **Offline Demo Mode**, the dashboard loads `tests/fixtures/sample_comtrade_response.json`. These values are **synthetic illustrative data**, not official UN Comtrade statistics, and include deliberate reporting gaps (e.g., missing 2020 India–China imports and missing Lao PDR/Myanmar/Brunei entries in selected years) to demonstrate coverage handling.

## 7. Responsible Interpretation

- Values are **current US dollars** (nominal) — price and exchange-rate changes affect totals, so changes must not be described as "real growth."
- UN Comtrade historical series can be revised as national statistical agencies submit updates.
- Trade balance alone is not a complete measure of economic welfare or competitiveness.
- Descriptive patterns in charts do not establish causal explanations or forecasts.

## 8. Official References

- UN Comtrade API documentation: <https://comtrade.un.org/en/api-docs>
- UN Comtrade subscription limits: <https://comtrade.un.org/en/subscriptions>
- UN Comtrade reference tables: <https://comtrade.un.org/en/reference-tables>
- UN Comtrade country-code notes: <https://uncomtrade.org/docs/reporter-country-codes-and-their-custom-areas/>
- UN Statistics Division M49: <https://unstats.un.org/unsd/methodology/M49/>
- ASEAN announcement on Timor-Leste's admission (26 Oct 2025): <https://asean.org/forging-a-new-era-timor-leste-admitted-into-asean/>

## Market Opportunity Finder

Use the importing economy's World and origin series for one HS6 product. Missing values invalidate only dependent aggregates. Calculate both growth rates against identical year-earlier periods. Keep the Finder's strict YTD rule separate from partial subtotals on the corridor pages. See [sources and example](MARKET_FINDER.md).

## Supplier exposure and product ranking

Finder ranks eligible destinations using HS 2022 only and shows unavailable metrics separately. Growth compares World imports with the same period one year earlier. The exporter share is imports from that origin divided by World imports. Changing the sort metric changes the order without combining metrics into a score.

Supply Chain Intelligence uses the importing economy's current USD import values. The two windows are a completed calendar year and its predecessor, a month and the same month last year, or January through the chosen month in each year. The first selectable year is 2022. A comparison year without H6 data stays unknown. Monthly data can be provisional. Missing values, absent rows and failed requests never become zeros. For each origin, the coverage fraction counts observed values over required periods. A total requires every period. A zero World total makes shares undefined.

For origin i, share = 100 × imports from i / World imports. Change in percentage points = current share minus prior share. HHI is the sum of squared percentage shares (0 to 10,000). It covers reported origin categories, including own-origin entries and residual groups. World is the denominator only. Grouping several suppliers can inflate concentration. The chart and hypothetical choices exclude the importer, residual categories and codes outside the supplier reference list. The table retains these entries and prior-only origins.

Each period must reconcile to World within USD 0.001 per record to allow for source rounding. HHI is withheld when an edition is excluded, values are missing, or a supplier has gaps within a multi-month window. This conservative test can leave YTD HHI unknown even if each month reconciles. Values can be revised. Reconciliation cannot establish that every shipment was observed.

For a user-selected reduction r percent, affected USD = supplier imports × r / 100. Divide by original World imports and multiply by 100 for baseline exposure. Prices and all other origins remain fixed. No substitution, capacity, downtime or price response is modelled. Other observed suppliers are research leads only. Maps show trading relationships, never physical itineraries.

## Phase 3 planning assumptions

The calculator uses decimal arithmetic in USD. The assumed customs base is units times unit product cost plus shipment freight and insurance. Duty equals this base times the entered percentage divided by 100. Add the base, duty and other fees including nonrecoverable taxes, then divide by positive whole units for landed cost per unit. With no selling costs, this is the model break-even price. Gross margin percent equals 100 times (net unit price minus landed unit cost) divided by net unit price. A zero or missing price leaves margin undefined. Missing costs propagate to dependent outputs. Display rounding does not feed back into calculations.

The model excludes exchange rates, specific duties, quotas, recoverable tax financing, overhead and distribution expenses. Actual customs valuation may differ. Verify both national tariff lines, origin qualifications, taxes and effective dates independently. CSV confirmation records user acknowledgement only. All inputs are hypothetical and isolated from UN Comtrade records.

## Strategy brief

The HTML brief reuses the current and preceding Finder windows. World import bars scale to the larger reported value. Exporter shares use a 100% scale. The top-three measure divides the three largest eligible named origins by World imports. HHI needs full, reconciled origin records for every selected period. Selected tea extracts and ranking-only records cannot establish HHI. Reporter publication dates can be unknown even where trade values exist.

The hypothetical reduction applies to imports from the chosen exporter in each destination. It assumes unchanged prices and no replacement. Cost inputs are optional, user-confirmed shipment assumptions and have no implied historical date. Matching origin, code and destination pair does not establish preferential eligibility. Retail notes are unverified text and never enter calculations. A national customs aggregate cannot identify Assam-specific exports or shelf prices.

## Indian Tea: Implications for an Assam Producer

The worked example compares 2025 annual imports of black and partly fermented tea. It uses India-wide data and cannot establish Assam origin. The fixed benchmark is separate from the selected HS code and period used for the detailed analysis and disruption simulator. Blank retail notes are omitted.

| HS / immediate pack | Market | India share | From India (USD/kg) | World (USD/kg) |
| --- | --- | ---: | ---: | ---: |
| 090230 up to 3 kg | China | 0.75% | 10.92 | Unknown |
| 090230 up to 3 kg | Singapore | 9.22% | 6.87 | Unknown |
| 090240 over 3 kg | China | 33.22% | 3.05 | Unknown |
| 090240 over 3 kg | Singapore | 9.82% | 2.64 | 4.71 |

Investigate Singapore first for smaller packs and China first for larger packs, based on India's relative share. Profitability is untested. Singapore may re-export imported goods. Check local sell-through with distributors before inferring domestic demand. See [Singapore Department of Statistics](https://www.singstat.gov.sg/find-data/explore-data-themes/trade-investment/merchandise-trade/our-data-explained).

The [UN Comtrade 2025 extract](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=156,702&period=2025&cmdCode=090230,090240&flowCode=M) was checked on 23 December 2026. Divide total primaryValue by total netWgt in kg for the same importer, partner, product and periods. Require positive net weight and isNetWgtEstimated explicitly false throughout. No alternate quantity or gross weight substitution. Averages reflect product mix and cannot establish shelf prices or margins.

**Origin footnote.** [UN Comtrade](https://uncomtrade.org/docs/taiwan-province-of-china-trade-data/) records Taiwan, Province of China under 490 (Other Asia, nes) separately from China. Other unspecified Asian territories may also appear there. Keep the category in reported-origin HHI and outside named supplier lists. Do not attribute its entire value to Taiwan.
