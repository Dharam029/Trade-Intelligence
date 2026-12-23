# Asia Trade Intelligence · Product requirements

This project revision supersedes the fixed annual range in the original PRD and architecture blueprint. It retains the existing Streamlit dashboard, data client, coverage-aware calculations, research brief and the original five pages.

## Decision the product supports

A user comparing two trading partners should be able to answer three questions before using a number. Which economy reported it? How recent is that report? Is it comparable with the earlier figure?

## Acceptance criteria

| Area | Required behaviour |
| --- | --- |
| Source | Query UN Comtrade merchandise trade, HS TOTAL, in nominal USD. Keep synthetic examples explicitly separate and annual only. |
| Publication | Check public availability per frequency and index releases separately for India, China and each of the eleven ASEAN economies. Show selected-period publication count and latest listed period. |
| Annual | Start at 2015. Advance with eligible published years. Exclude the current calendar year and never construct annual data from months. Include 2025 where reported. |
| Monthly | Select year and through month, including 2026 where available. Show latest observed month, monthly table, comparable month-over-month changes and YTD coverage. |
| Geography | Keep ASEAN-10 constant. Offer ASEAN-11 separately for full post-admission periods. Disallow overlapping reporter and partner groups. |
| Accuracy | Preserve explicit zeros, mark gaps, label partial totals and withhold growth when observed pairs differ or the base is nonpositive. |
| Interaction | Keep controls available during animation. Use 0.7× by default, a 1× toggle, Replay, visibility gating and reduced motion. |
| Refresh | Cache releases for 6 hours and observations for 24 hours. Manual refresh invalidates both. Surface API errors and show observation dates separately from release checks. |
| Export | Preserve annual CSV, metadata and briefs. Export monthly observations with frequency and YYYYMM. Exclude credentials. |
| Testing | Cover calendar rollover, release differences, missing months, genuine zero, aggregation, cache reuse, refresh, page switching, animation progress and request validation. |

## Boundaries

No forecasting, invented records, daily interpolation, automatic substitution of a partner’s mirror values or retroactive ASEAN-11 group totals. A live verification requires access to UN Comtrade. Mock tests validate behaviour and cannot establish which months a reporter has published.

See [data methodology](DATA_METHODOLOGY.md), [API contract](API.md) and [architecture](ARCHITECTURE.md).

## Market Opportunity Finder

Keep the original five pages and add a sixth for a supplier and two distinct reporting markets. Support HS6, identical annual, monthly and YTD windows, World and origin imports, shares, both YoY rates, named supplier rankings, coverage and CSV. Include separate saved 2025 tea examples for HS 090230 and 090240. Provide English and both Chinese scripts for the Finder and shared controls. Keep shared 0.7x and 1x controls and horizontal chart reveals. See [sources and example](MARKET_FINDER.md).

## Product and supplier decisions

Phase 1 adds searchable H6 names and sortable market comparisons inside Finder. Phase 2 adds a seventh page for supplier dependency, matched changes, reported-origin HHI, hypothetical exposure and CSV. Preserve incomplete observations, label grouped origins and separate hypothetical values from observed trade. The saved India electronics case must work offline. Phase 3 compares two hypothetical shipment costs and margins with explicit tariff verification before CSV export. 

Phase 4 delivers a printable multilingual strategy brief within Finder. Include the matched trade windows, origin concentration, sensitivity assumptions, optional checked costs, source links, limitations and buyer research questions. Keep Assam retail evidence separate from national imports.
