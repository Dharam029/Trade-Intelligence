# UN Comtrade API contract

Checked against [UN Comtrade API documentation](https://comtrade.un.org/en/api-docs), [availability guidance](https://uncomtrade.org/docs/data-availability/), [API guidance](https://uncomtrade.org/docs/un-comtrade-api/), the [UN Comtrade Python client](https://github.com/uncomtrade/comtradeapicall/blob/main/src/comtradeapicall/PreviewGet.py) and [reporter codes](https://comtradeapi.un.org/files/v1/app/reference/Reporters.json).

## Requests

Host `https://comtradeapi.un.org`. All requests use GET with JSON responses. Replace F with A for annual or M for monthly. C denotes goods and HS denotes the HS search classification.

| Route | Parameters and credentials |
| --- | --- |
| `/public/v1/getDA/C/F/HS` | Public release index. No query parameters. Read period and reporterCode separately for each frequency. |
| `/public/v1/preview/C/F/HS` | Public preview. Use reporterCode, partnerCode, period, cmdCode and flowCode. One period per call and one commodity. |
| `/data/v1/get/C/F/HS` | Authenticated observations. Add partner2Code=0, customsCode=C00, motCode=0, includeDesc=true and maxRecords. Send the configured key via the Ocp-Apim-Subscription-Key header. |

Use comma-separated reporter and partner codes, flowCode=X,M and cmdCode=TOTAL. Annual periods are YYYY and monthly periods are YYYYMM. Authenticated requests may combine periods of one frequency. The preview applies the aggregate dimension filters locally. The client rejects malformed, mixed-frequency, mismatched and potentially truncated observation responses. The public cap is checked locally at 500 rows. A failed catalogue request leaves availability unknown.

## Reproducible checks

Open the [annual catalogue](https://comtradeapi.un.org/public/v1/getDA/C/A/HS) and [monthly catalogue](https://comtradeapi.un.org/public/v1/getDA/C/M/HS). Inspect data entries with reporterCode 699 for India or 156 for China. A listed dataset may lack the requested partner or flow.

Example requests for India reporting trade with China, without any guarantee of a returned record

- [Annual 2025](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&partnerCode=156&period=2025&cmdCode=TOTAL&flowCode=X,M)
- [January 2026](https://comtradeapi.un.org/public/v1/preview/C/M/HS?reporterCode=699&partnerCode=156&period=202601&cmdCode=TOTAL&flowCode=X,M)

Compare non-null primaryValue for each flow with the downloaded CSV. Reverse reporter and partner to check the other perspective. Record the retrieval timestamp and coverage when quoting results. Never assume the current month or year is published.

## Market Opportunity Finder

The Finder queries a single reporter and period with cmdCode equal to a six-digit HS string and flowCode=M. Omit partnerCode to request World and every supplier together. Use the same frequency for both markets and their year-earlier baselines. The availability service supplies lastReleased where present. Never infer product coverage from a release alone. See [sources and example](MARKET_FINDER.md).

## HS 2022 product views

Finder rankings and Supply Chain Intelligence share the product autocomplete. Supply Chain Intelligence reuses fetch_market_imports and cached_product for one importer, product and period at a time, omitting partnerCode to return all origins plus World. It validates H6, importer, period, frequency, M, HS6, second partner 0, C00 and transport 0. Duplicate origins fail the period. A persistent 429 stops the remaining requests. An ordinary failure leaves the period unknown. Availability release dates are separate from retrieval dates.

The saved extract in trade_intel/electronics.json preserves partnerCode and primaryValue from the [2024 response](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2024&cmdCode=854231&flowCode=M) and [2025 response](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=699&period=2025&cmdCode=854231&flowCode=M), retrieved 23 December 2026. The fixture india_processors_excerpt.json retains only World, China and Other Asia, nes from 2025 for incomplete-coverage testing.
