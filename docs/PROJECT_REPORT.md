# Asia Trade Intelligence | Phase 4 project report

23 December 2026 · India, China and ASEAN · Merchandise trade in current US dollars

## Export Strategy Report and Assam tea case

Market Opportunity Finder generates a printable HTML brief in the selected language. It includes two charts, current and previous import figures, coverage, concentration, a hypothetical disruption and optional confirmed shipment costs. It works from the displayed data without another API request.

For HS 090230 in 2025, China reported $25.88 million of imports from all origins versus Singapore's $18.79 million. India's shares were 0.75% and 9.22% respectively. The difference warrants checking retail positioning and distributor requirements in both markets. Neither statistic measures demand for Assam tea specifically. No verified local retail observations were supplied.

At a hypothetical 25% reduction in purchases from India, the exposed values are $48,587.00 for China and $433,169.39 for Singapore. The saved extracts support top-three named supplier shares but omit the full distribution needed for HHI. The sample brief links to each annual UN Comtrade request.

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

The largest 2025 category was Other Asia, nes ($5.93B). The index treats this group as one origin, which can overstate country concentration. China was the largest individually named foreign supplier. A lower index alone cannot establish that the supply chain became more resilient.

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

99 Python tests and five JavaScript motion tests passed. Streamlit tests covered scenario changes in all three languages, a partial real API excerpt, missing observations and simulated rate limiting. The source responses were checked independently. The local browser connection timed out, so full visual and mobile rendering and animation playback were not verified. Live end-to-end subscription requests and actual rate-limit timing remain unverified. The strategy brief was checked through automated tests. Printed pagination remains unverified.

## Sources

- [UN Comtrade annual imports, 2024](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2024&cmdCode=854231&flowCode=M)
- [UN Comtrade annual imports, 2025](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2025&cmdCode=854231&flowCode=M)
- [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs)

