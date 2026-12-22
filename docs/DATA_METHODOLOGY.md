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
