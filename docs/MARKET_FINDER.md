# Market Opportunity Finder

## Two-minute walkthrough

- **0–25 seconds** Open Market Opportunity Finder and leave Saved example selected. Identify India as the supplier, China and Singapore as the reporting markets and 2025 as the completed year. Explain that the records cover all of India and cannot identify Assam.
- **25–55 seconds** Select HS 090230. In immediate packings of up to 3 kg, India supplied 0.75% of China's reported imports by value and 9.22% of Singapore's. Compare the World and India rows to explain the denominator.
- **55–90 seconds** Change only the product to HS 090240. For the larger packing category the shares are 33.22% and 9.82%. India ranks second among named suppliers to China and fifth in Singapore. This describes past trade, with no prediction about profitability.
- **90–120 seconds** Expand reporting periods to check the 2024 comparison, coverage and retrieval date. Download the CSV. Switch to Live comparison to show Annual, Monthly and YTD controls. Run a query if connectivity allows.

## Sources and reproducibility

The [UN Comtrade API](https://comtrade.un.org/en/api-docs) supplies market-reported merchandise imports in current US dollars. The two [HS categories](https://unstats.un.org/unsd/classifications/Econ/Detail/EN/32/090230) include black (fermented) and partly fermented tea. The packing threshold refers to immediate packings. Custom products require a six-digit code valid for the reporting classification. HS revisions can affect comparisons.

The saved view uses a dated extract in trade_intel/tea_snapshot.json, collected 23 December 2026. It remains fixed when caches refresh. Eight public responses cover both products, markets and years. Each entry stores HS, market, period, original response row count, and selected partner values. The selection preserves World and India for both years and the leading named suppliers for 2025. It is insufficient to reconstruct the full supplier distribution. A blank release date means the publication date was unavailable. Retrieval date tells when the extract was collected.

Reproduce [China, 090230](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=156&period=2025&cmdCode=090230&flowCode=M) or [Singapore, 090240](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=702&period=2025&cmdCode=090240&flowCode=M). Change reporterCode between 156 and 702, cmdCode between 090230 and 090240 and period between 2024 and 2025. Later revisions may change the results.

## Calculation rules

- Each market is a reporter. Use import flow M and primaryValue, partner 0 for World and the selected exporter code for origin (699 for India). Both markets use the identical window. The comparison does not use the exporter's mirror exports.
- Share is 100 times origin imports divided by positive World imports. Growth for each series is 100 times (current / corresponding previous year minus 1), with a positive prior denominator. No cross-market averaging or substitution.
- Annual uses only completed calendar years. Monthly uses one month and the same month a year earlier. YTD uses January through the selected month in both years. An open month may lack data. Each series requires all requested months. One missing value makes that series unknown, while reported zero remains zero. A complete observation count does not imply final data.
- Rank named origins with observations throughout the selected window by total value, breaking ties by partner code. Exclude World, the market itself and residuals such as Other Asia, nes. Keep them in the published World denominator. The supplier dictionary derives from the [UN partner table](https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json). Rankings cover observed named partners only. A missing supplier can affect the ordering.
- Release dates come from reporter-period availability metadata where available. They concern the dataset, not a product-specific publication. Revisions, confidential origins and changes of classification can affect results. Trade value does not measure demand growth in physical units, market accessibility or margins.
- CSV contains two markets, raw USD, percentages, coverage counts, suppliers, retrieval and release information. Missing cells are blank. Import hs_code as text to retain leading zeros. In the saved view, eligible and seen refer only to retained named records. Count refers to source rows.
- Live mode covers India, China and eleven ASEAN economies. Press Compare markets to request data. A cold annual or monthly comparison uses four product calls. YTD through month N uses up to 4N calls plus a shared availability check. A transport error stops the comparison. An empty successful response stays unknown. Public preview is capped at 500 records. Refresh cached data clears live results.

## Validation notes

On 23 December 2026 direct preview responses for India reporting with China returned imports of 149494920196.202 and exports of 18085971449.002 USD in 2025, then imports of 14148443984.452 and exports of 1633977787.663 in January 2026. The two observations were checked separately. This is a spot check, not a claim of latest coverage for every economy.

The shared chart component was exercised in a browser harness at both speeds. Streamlit AppTest covers page navigation, language switching and a mocked empty response. Running the entire live dashboard, subscription access and timing native charts under real scrolling still require a connected browser and server.


## Regional map and supplier dependency

The schematic shows the chosen exporter (E) and two markets (A and B). Pin positions are approximate regional anchors. Curves represent positive importer-reported values for the selected origin and period. They carry no information about ports, transit countries, transport modes or route lengths. For unknown or zero flows see the comparison table. No external map service or additional API request is needed.

The exporter share, largest named supplier share and combined share of the three largest named suppliers use the same positive World import denominator. Each supplier must have observations for the full chosen window. The top-three metric is unknown when fewer than three qualify. The three bars overlap. They measure concentration by value and do not predict supply disruptions. CSV columns top_supplier_share_pct and top_three_share_pct use a 0 to 100 percentage scale. Both are derived from the ranked values in the same extract.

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
