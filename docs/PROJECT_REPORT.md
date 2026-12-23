# Asia Trade Intelligence | Phase 4 project report

23 December 2026 · India, China and ASEAN · Merchandise trade in current US dollars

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

## Market Entry & Landed Cost

The eighth page compares two destinations for one origin and HS 2022 product. It keeps user assumptions separate from reported trade. Blank costs remain unknown. A user check of duty, origin and taxes is required to export the comparison.

### Worked example with hypothetical USD inputs

Assume 100 units at $8 each, $50 insurance, $100 other fees, 10% duty and a $15 net selling price in both markets. These figures illustrate the calculator only. They are unrelated to actual market tariffs or product prices.

| Scenario | Freight | Duty | Shipment | Unit break-even | Gross margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | $150 | $100 | $1,200 | $12.00 | 20.00% |
| B | $250 | $110 | $1,310 | $13.10 | 12.67% |

The extra $100 freight also increases assumed duty by $10. Confirm how each destination values freight and insurance before using the comparison. The model omits overhead and selling expenses. Neither destination is a recommendation.

Phase 3 tests cover missing and zero values, negative margins, invalid units, all three languages and confirmation reset after edits. Desktop and phone layouts were inspected during release checks. The WTO reference opened successfully. The ITC site could not be opened during testing.

## How dependent is India on China for processors and controllers?

India reported $16.58 billion in imports under HS 854231 in 2025. China accounted for 30.53%, down 6.23 percentage points from 2024. The decline reflects both lower imports from China and an increase in India's total imports of the product. These are national figures. They cannot establish an individual manufacturer's exposure.

| Measure | 2024 | 2025 |
| --- | ---: | ---: |
| World imports | $14.49B | $16.58B |
| Imports from China | $5.33B | $5.06B |
| China share | 36.75% | 30.53% |
| Reported origin categories | 75 | 72 |
| HHI across those categories | 2,808.4 | 2,510.5 |

UN Comtrade reported both years under HS 2022 (H6). The saved extract includes World and all returned origins. Their sums reconcile to World within one cent each year. Release dates remain unknown in the saved extract. Source links appear below.

The largest 2025 category was Other Asia, nes ($5.93B). The index treats this group as one origin, which can overstate country concentration. A lower index alone cannot establish that the supply chain became more resilient.

## Two-minute demonstration

1. Open Supply Chain Intelligence with the saved example selected. Compare the World totals and concentration across the two completed years.
2. Select China and set the reduction to 25%. At constant prices and with no replacement, $1,264,965,505.59 of imports would be affected, or 7.63% of the original World total. This is a hypothetical calculation. It predicts neither loss nor price movements.
3. Move the slider to 50% to show the exposure doubling. Review South Korea, Japan and Malaysia as existing origins. A buyer would still need to verify specifications, qualification, capacity and lead times.
4. Inspect the origin table, year-over-year changes and period counts. Download the CSV. Turn off the example to choose a different importer, product and window.

## Platform scope

Overview, Explorer and ASEAN partners track exports, imports, total trade, balance and growth. Mirror check compares reports from both sides of a trade relationship. Methodology explains definitions and coverage. Annual observations remain separate from monthly and year-to-date figures.

Market Opportunity Finder adds HS 2022 autocomplete and sortable destination rankings for import value, growth and exporter share. Two markets can be compared over matched periods. The saved tea examples distinguish HS 090230 and 090240. They describe India as a whole. The trade map shows economic connections, without identifying shipping routes.

Supply Chain Intelligence adds a seventh page using the same Streamlit app, product search, caches and animated charts. The user can compare a year, month or YTD window with the same window a year earlier. Missing observations stay unknown. A complete HHI requires matching totals and origin coverage throughout each window. The language controls support English and both Chinese scripts. Some reference names remain in English.

## Verification and limits

103 Python tests and five JavaScript motion tests passed. Streamlit tests covered scenario changes in all three languages, a partial real API excerpt, missing observations and simulated rate limiting. The source responses were checked independently. The earlier release check covered eight pages on desktop and mobile. Live end-to-end subscription requests and actual rate-limit timing remain unverified. The strategy brief was checked through automated tests. Printed pagination remains unverified.

## Sources

- [UN Comtrade annual imports, 2024](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2024&cmdCode=854231&flowCode=M)
- [UN Comtrade annual imports, 2025](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2025&cmdCode=854231&flowCode=M)
- [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs)

