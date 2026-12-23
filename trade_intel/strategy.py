"""Self-contained printable briefs using the Finder's exact comparison."""

from datetime import date
from html import escape
from math import isfinite

import streamlit as st

from trade_intel.cases import UN_NOTE, note490, tea_summary, tea_title, unit
from trade_intel.constants import ECONOMY_NAMES
from trade_intel.language import LANGUAGES, t, tr
from trade_intel.market import SUPPLIERS, dependency
from trade_intel.supply import exposure

STYLE = """body{max-width:880px;margin:auto;padding:4%;font:16px/1.5 system-ui;color:#14294a}
header{border-top:6px solid #245ecc;padding-top:15px}h1,h2,p{margin:.45em 0}h1{font-size:clamp(24px,4vw,38px)}
h2{font-size:21px;color:#164999;margin-top:24px}small{color:#425780}
table{width:100%;border-collapse:collapse;font-size:.9em}th,td{padding:7px;text-align:right;border-bottom:1px solid #d7dfed;overflow-wrap:anywhere}
th:first-child{text-align:left}thead,aside{background:#eef4ff}aside{padding:14px;border-left:3px solid #2864cc;margin:14px 0;white-space:pre-wrap;overflow-wrap:anywhere}
section,tr,aside{break-inside:avoid}h2{break-after:avoid}a{color:#194fae}
.chart{display:grid;grid-template-columns:1fr 1fr;gap:18px}figure{margin:0}i{display:block;border-bottom:9px solid #2462ca;margin:5px 0 10px}
@media(max-width:580px){.chart{grid-template-columns:1fr}td,th{padding:4px;font-size:12px}body{font-size:14px}}
@media print{body{font-size:11pt;padding:0}h1{font-size:22pt}thead{display:table-header-group}figure,.chart{break-inside:avoid}aside{break-inside:auto}a{overflow-wrap:anywhere}@page{margin:15mm}}"""


def fmt(x, suffix=""):
    if x is None or not isfinite(x):
        return t("Unknown")
    return f"{x:,.2f}{suffix}"


def name(c):
    return escape(t(ECONOMY_NAMES.get(c, SUPPLIERS.get(c, str(c)))))


def tea_case(exporter, hs, markets):
    return exporter == 699 and hs in ("090230", "090240") and set(markets) == {156, 702}


def brief(
    results,
    batches,
    exporter,
    hs,
    kind,
    current,
    prior,
    source,
    cut,
    notes="",
    costs=None,
):
    markets = [r["market"] for r in results]
    lang = ["en", "zh-Hans", "zh-Hant"][
        LANGUAGES.index(st.session_state.get("language", "English"))
    ]
    title = tr("Export strategy brief", "出口策略简报", "出口策略簡報")
    heading = " / ".join(map(name, markets))

    def span(w):
        return str(w[0]) if len(w) == 1 else f"{w[0]}–{w[-1]}"

    html = [
        f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} · {hs}</title><style>{STYLE}</style><body>',
        f"<header>ASIA TRADE INTELLIGENCE · {title} · {date.today()}<h1>{name(exporter)} → {heading}</h1>HS {hs} · {t(kind)} · {span(current)} / {span(prior)} · USD<br><small>{escape(source)}</small></header>",
    ]
    add = html.append
    if tea_case(exporter, hs, markets):
        add(tea_summary())
        if notes.strip():
            add(
                "<aside>"
                + tr(
                    "Assam retail notes · user supplied, unverified",
                    "阿萨姆零售记录 · 用户提供，未经核实",
                    "阿薩姆零售記錄 · 使用者提供，未經核實",
                )
                + "\n"
                + escape(notes.strip() or t("Unknown"))
                + "</aside>"
            )
        add(f"<h2>{t(kind)} / HS {hs} / {span(current)}</h2>")
    world = tr("World imports", "全球进口额", "全球進口額")
    share = tr("Exporter share", "出口国占比", "出口國佔比")
    add('<div class="chart">')
    for key, label in [("world", world), ("share", share)]:
        maximum = max([r[key] or 0 for r in results] + [0]) if key == "world" else 100
        add(f"<figure><h2>{label}</h2>")
        for r in results:
            x = r[key]
            add(f"{name(r['market'])} · {fmt(x, '%' if key == 'share' else '')}")
            if x is not None and isfinite(x):
                add(
                    f'<i style="width:{min(100, max(0, 100 * x / (maximum or 1)))}%"></i>'
                )
            else:
                add("<br>")
        add("</figure>")
    add("</div>")

    if all(r["world"] is not None and r["share"] is not None for r in results):
        larger = max(results, key=lambda r: r["world"])
        stronger = max(results, key=lambda r: r["share"])
        if (
            results[0]["world"] != results[1]["world"]
            and results[0]["share"] != results[1]["share"]
        ):
            a, b = name(larger["market"]), name(stronger["market"])
            x = name(exporter)
            add(
                "<aside>"
                + tr(
                    f"{a} imported more from the world. {x} held a larger share in {b}. Check buyer requirements and delivered costs before choosing a market.",
                    f"{a}的全球进口额更高。{x}在{b}的份额更高。选择市场前请核实买方要求和交付成本。",
                    f"{a}的全球進口額更高。{x}在{b}的份額更高。選擇市場前請核實買方要求和交付成本。",
                )
                + "</aside>"
            )
    add(
        "<h2>"
        + tr("Trade and supplier concentration", "贸易与供应集中度", "貿易與供應集中度")
        + "</h2>"
    )

    def table(items):
        add(
            "<table><thead><tr><th>USD / %</th>"
            + "".join(f"<th>{name(m)}</th>" for m in markets)
            + "</tr></thead><tbody>"
        )
        for label, values in items:
            add(
                f"<tr><th>{label}</th>"
                + "".join(f"<td>{v}</td>" for v in values)
                + "</tr>"
            )
        add("</tbody></table>")

    def metric(key, suffix=""):
        return [fmt(r[key], suffix) for r in results]

    def coverage(a, b):
        return [f"{r[a]}/{len(current)} · {r[b]}/{len(prior)}" for r in results]

    hhis = []
    for m in markets:
        data = {p: batches[m, p] for p in current}
        complete = all(
            d.get("has_suppliers", True) and d.get("count") == len(d["values"])
            for d in data.values()
        )
        hhis.append(fmt(exposure(data, current).hhi if complete else None))

    origin = tr("Imports from ", "进口自", "進口自") + name(exporter)
    cov = tr("Coverage · current / prior", "覆盖 · 本期 / 上期", "涵蓋 · 本期 / 上期")
    table(
        [
            (world + " " + span(current), metric("world")),
            (world + " " + span(prior), metric("base")),
            (world + " YoY", metric("growth", "%")),
            (origin + " " + span(current), metric("origin")),
            (origin + " " + span(prior), metric("prior_origin")),
            (origin + " YoY", metric("origin_growth", "%")),
            (share, metric("share", "%")),
            (cov + " · " + world, coverage("world_n", "prior_n")),
            (cov + " · " + name(exporter), coverage("origin_n", "prior_origin_n")),
            (
                tr("Top three named suppliers", "前三个具名供应国", "前三個具名供應國"),
                [fmt(dependency(r, 3), "%") for r in results],
            ),
            ("HHI", hhis),
        ]
    )
    add(
        "<p>"
        + tr(
            "Top three share uses World as denominator. HHI sums squared percentage shares of all origin categories, including grouped origins. Groups can inflate concentration. Partial extracts or unreconciled totals leave HHI unknown. Missing observations are never zeros.",
            "前三名占比以全球进口为分母。HHI 为各来源百分比的平方和。合并地区可能高估集中度。摘录不全或总额不符时 HHI 未知。缺失不等于零。",
            "前三名佔比以全球進口為分母。HHI 為各來源百分比的平方和。合併地區可能高估集中度。摘錄不全或總額不符時 HHI 未知。缺失不等於零。",
        )
        + "</p>"
    )
    if any(490 in d["values"] for d in batches.values()):
        add(f'<p><small>{note490()} <a href="{UN_NOTE}">UN Comtrade</a></small></p>')
    for r in results:

        def supplier_label(c, v, r=r):
            label = f"{name(c)} {fmt(v)}"
            if tea_case(exporter, hs, markets):
                label += (
                    " USD ("
                    + unit([batches[r["market"], p] for p in current], c)
                    + " USD/kg)"
                )
            return label

        add(
            "<p><b>"
            + name(r["market"])
            + "</b> · "
            + (" · ".join(supplier_label(c, v) for c, v in r["top"]) or t("Unknown"))
            + "</p>"
        )
    add(
        "<h2>"
        + tr(
            "Hypothetical reduction in imports from ",
            "假设减少进口自",
            "假設減少進口自",
        )
        + name(exporter)
        + f" · {cut}%</h2>"
    )
    add(
        tr(
            "Constant prices, no substitution. Exposure equals exporter imports times the reduction. No forecast of loss, prices or replacement capacity.",
            "假设价格不变且无替代。受影响金额为进口自该国的金额乘以减少比例。无法预测损失、价格或替代能力。",
            "假設價格不變且無替代。受影響金額為進口自該國的金額乘以減少比例。無法預測損失、價格或替代能力。",
        )
    )

    def affected(k, s):
        return [fmt(r[k] * cut / 100 if r[k] is not None else None, s) for r in results]

    table(
        [
            (tr("Affected value", "受影响金额", "受影響金額"), affected("origin", "")),
            (tr("Baseline share", "占原进口额", "佔原進口額"), affected("share", "%")),
        ]
    )
    if costs:
        add(
            "<h2>"
            + tr(
                "User assumptions · USD per planned shipment",
                "用户假设 · 每批美元",
                "使用者假設 · 每批美元",
            )
            + "</h2>"
        )
        add(
            tr(
                "Duty applies to goods plus freight and insurance. Break-even excludes overhead. Verify tariff, origin rules and taxes independently.",
                "关税按货值加运保费计算。盈亏平衡点不含管理费用。请核实关税、原产地规则和税费。",
                "關稅按貨值加運保費計算。損益平衡點不含管理費用。請核實關稅、原產地規則和稅費。",
            )
        )
        labels = tr(
            "Units|Product per unit|Freight|Insurance|Duty %|Fees and taxes|Net price per unit|Landed / break-even per unit|Margin %",
            "数量|单位成本|运费|保险|税率 %|其他税费|单位净售价|单位到岸成本及盈亏平衡价|毛利率 %",
            "數量|單位成本|運費|保險|稅率 %|其他稅費|單位淨售價|單位到岸成本及損益平衡價|毛利率 %",
        ).split("|")
        table(
            [
                (
                    label,
                    [
                        (
                            f"{costs[m][key]:,.4f}"
                            if costs[m][key] is not None
                            else t("Unknown")
                        )
                        for m in markets
                    ],
                )
                for label, key in zip(
                    labels,
                    (
                        "units",
                        "product",
                        "freight",
                        "insurance",
                        "duty_pct",
                        "fees",
                        "price",
                        "landed_unit_usd",
                        "gross_margin_pct",
                    ),
                )
            ]
        )
    add(
        "<h2>" + tr("Next research questions", "后续研究问题", "後續研究問題") + "</h2>"
    )
    add(
        tr(
            "Which buyers accept this specification and pack size? What origin documents and national tariff line apply? Can distributors confirm shelf prices, fees and minimum volumes?",
            "哪些买家接受该规格和包装？适用哪些原产地文件与税号？经销商能否确认零售价、费用和最低订货量？",
            "哪些買家接受該規格和包裝？適用哪些原產地文件與稅號？經銷商能否確認零售價、費用和最低訂貨量？",
        )
    )
    add(
        "<h2>UN Comtrade · "
        + tr(
            "Period / retrieved / released", "期间 / 获取 / 发布", "期間 / 取得 / 發布"
        )
        + "</h2>"
    )
    add(
        tr(
            "Importer reports can be revised. Check HS editions before comparing periods. Monthly releases may be provisional.",
            "进口数据可能修订。跨期比较前请核实 HS 版本。月度数据可能为初值。",
            "進口資料可能修訂。跨期比較前請核實 HS 版本。月度資料可能為初值。",
        )
    )
    for m in markets:
        for p in (*current, *prior):
            d = batches[m, p]
            url = f"https://comtradeapi.un.org/public/v1/preview/C/{'A' if kind == 'Annual' else 'M'}/HS?reporterCode={m}&period={p}&cmdCode={hs}&flowCode=M"
            add(
                f'<br><a href="{escape(url)}">{name(m)} · {p}</a> / '
                + escape(str(d["retrieved"]))
                + " / "
                + escape(str(d["released"] or t("Unknown")))
            )
    add("</body></html>")
    return "".join(html)


def report_controls(results, batches, exporter, hs, kind, current, prior, source):
    st.subheader(tr("Export Strategy Report", "出口策略报告", "出口策略報告"))
    markets = [r["market"] for r in results]
    cut = st.slider(
        tr(
            "Hypothetical reduction in imports from the exporter (%)",
            "假设来自该出口国的进口减少 (%)",
            "假設來自該出口國的進口減少 (%)",
        ),
        0,
        100,
        25,
        key="brief_cut",
    )
    notes = ""
    if tea_case(exporter, hs, markets):
        st.markdown("**" + tea_title() + "**")
        notes = st.text_area(
            tr(
                "Assam retail observations (optional) · Include location, date, pack size, price, currency and source. India-wide totals stay separate.",
                "阿萨姆零售观察（可选）· 请注明地点、日期、包装、价格、币种与来源。与全印度数据分列。",
                "阿薩姆零售觀察（選填）· 請註明地點、日期、包裝、價格、幣別與來源。與全印度資料分列。",
            ),
            max_chars=700,
            key="retail_" + hs,
        )
    costs = None
    sig = (exporter, hs, tuple(sorted(markets)))
    saved = st.session_state.get("strategy_cost")
    if saved and saved[0] == sig:
        if st.checkbox(
            tr(
                "Include the matching cost assumptions I checked",
                "加入已核对的匹配成本假设",
                "加入已核對的匹配成本假設",
            )
        ):
            costs = saved[1]
    else:
        st.caption(
            tr(
                "To include costs, confirm the same origin, product and destinations in Market Entry & Landed Cost first.",
                "如需加入成本，请先在市场准入与到岸成本页核实相同原产地、商品与目的地。",
                "如需加入成本，請先在市場准入與到岸成本頁核實相同原產地、商品與目的地。",
            )
        )
    st.caption(
        tr(
            "Open the downloaded HTML offline. Use Print to save a PDF.",
            "下载后可离线打开 HTML，通过打印保存为 PDF。",
            "下載後可離線開啟 HTML，透過列印儲存為 PDF。",
        )
    )
    st.download_button(
        tr(
            "Download strategy brief (HTML)",
            "下载策略简报 (HTML)",
            "下載策略簡報 (HTML)",
        ),
        brief(
            results,
            batches,
            exporter,
            hs,
            kind,
            current,
            prior,
            source,
            cut,
            notes,
            costs,
        ).encode(),
        f"strategy_{exporter}_{markets[0]}_{markets[1]}_{hs}_{kind}_{current[-1]}.html",
        "text/html",
        on_click="ignore",
    )
