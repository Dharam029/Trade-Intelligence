"""Interpretation notes and fixed, separately labelled 2025 tea evidence."""

from html import escape
from math import isfinite

from trade_intel.language import t, tr
from trade_intel.market import TEA, saved_batches

UN_NOTE = "https://uncomtrade.org/docs/taiwan-province-of-china-trade-data/"
SG_NOTE = "https://www.singstat.gov.sg/find-data/explore-data-themes/trade-investment/merchandise-trade/our-data-explained"


def note490():
    return tr(
        "Partner 490 · Other Asia, nes (not elsewhere specified) includes Taiwan, Province of China, separately from China. Other unspecified Asian territories may also be included. The total cannot be attributed exclusively to Taiwan.",
        "伙伴代码 490（亚洲其他未列明地区）包括中国台湾省，与中国数据分列，也可能包含其他未指明的亚洲地区，不能全部归于台湾。",
        "夥伴代碼 490（亞洲其他未列明地區）包括中國臺灣省，與中國資料分列，也可能包含其他未指明的亞洲地區，不能全部歸於臺灣。",
    )


def tea_title():
    return tr(
        "Indian Tea: Implications for an Assam Producer",
        "印度茶：对阿萨姆生产商的启示",
        "印度茶：對阿薩姆生產商的啟示",
    )


def unit(rows, code):
    weights = [r.get("kg", {}).get(code) for r in rows]
    values = [r["values"].get(code) for r in rows]
    if (
        not weights
        or any(
            type(x) not in (float, int) or not isfinite(x) or x <= 0 for x in weights
        )
        or any(x is None or not isfinite(x) or x < 0 for x in values)
    ):
        return t("Unknown")
    return f"{sum(values) / sum(weights):,.2f}"


def tea_summary():
    headers = tr(
        "HS / market|World USD|India USD|India %|World USD/kg|India USD/kg",
        "HS / 市场|全球美元|印度美元|印度占比|全球美元/kg|印度美元/kg",
        "HS / 市場|全球美元|印度美元|印度佔比|全球美元/kg|印度美元/kg",
    ).split("|")
    out = [
        "<h2>"
        + tea_title()
        + "</h2><p>"
        + tr(
            "2025 annual benchmark · India-wide black and partly fermented tea imports by destination. Assam origin cannot be identified.",
            "2025 年度基准 · 各市场从全印度进口红茶及部分发酵茶，无法识别阿萨姆产地。",
            "2025 年度基準 · 各市場從全印度進口紅茶及部分發酵茶，無法識別阿薩姆產地。",
        )
        + "</p>",
        "<table><thead><tr>"
        + "".join(f"<th>{x}</th>" for x in headers)
        + "</tr></thead><tbody>",
    ]
    for hs, size in [("090230", "≤ 3 kg"), ("090240", "&gt; 3 kg")]:
        data = saved_batches(hs)
        for m, label in [(156, "China"), (702, "Singapore")]:
            row = data[m, 2025]
            w, i = row["values"][0], row["values"][699]
            out.append(
                f"<tr><th>{hs} · {size}<br>{t(label)}</th><td>{w:,.0f}</td><td>{i:,.0f}</td><td>{100 * i / w:.2f}%</td><td>{unit([row], 0)}</td><td>{unit([row], 699)}</td></tr>"
            )
    out.append(
        "</tbody></table><aside>"
        + tr(
            "Investigate Singapore first for smaller packs and China first for larger packs. India has a higher share in each respective segment. Profitability is untested. Singapore may re-export imports. Ask distributors how much stays in the local market before estimating demand.",
            "小包装优先调研新加坡，大包装优先调研中国。印度在这两个细分市场的份额分别较高。盈利能力尚未验证。新加坡可能转口进口茶，估算需求前应向经销商核实本地销量。",
            "小包裝優先調研新加坡，大包裝優先調研中國。印度在這兩個細分市場的份額分別較高。獲利能力尚未驗證。新加坡可能轉口進口茶，估算需求前應向經銷商核實本地銷量。",
        )
        + "</aside>"
    )
    out.append(
        tr(
            "Unit value divides import USD by net kilograms. Estimated or missing weights stay unknown. Grade and mix affect averages. Retail prices are separate.",
            "进口单价为进口美元额除以净重公斤数。估算或缺失重量标为未知。均价受等级和组合影响，与零售价分列。",
            "進口單價為進口美元額除以淨重公斤數。估算或缺失重量標為未知。均價受等級和組合影響，與零售價分列。",
        )
    )
    out.append(
        f'<p><small><a href="{escape(TEA["weight_source"])}">UN Comtrade · {TEA["retrieved"]}</a> / <a href="{SG_NOTE}">Singapore Department of Statistics</a></small></p>'
    )
    return "".join(out)
