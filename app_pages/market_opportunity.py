"""Market Opportunity Finder, using importer records rather than mirror exports."""

import re
from datetime import date

import pandas as pd
import streamlit as st

from trade_intel.analytics import format_usd_compact
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.comtrade_client import ComtradeError, ComtradeRateLimitError
from trade_intel.constants import (
    ECONOMY_NAMES,
    MIN_YEAR,
    MODE_OFFLINE_DEMO,
    MODE_SUBSCRIPTION_API,
)
from trade_intel.language import t, tr
from trade_intel.market import (
    SUPPLIERS,
    TEA_CODES,
    batch,
    compare,
    comparison_csv,
    saved_batches,
    window,
)
from trade_intel.ranking import classified_batch
from trade_intel.ranking_ui import explorer, product_search
from trade_intel.routes import render_routes
from trade_intel.strategy import report_controls
from trade_intel.ui_state import cached_product, get_effective_api_key, release_details


def country(code):
    return t(ECONOMY_NAMES.get(code, SUPPLIERS.get(code, str(code))))


def money(value):
    return format_usd_compact(value) if pd.notna(value) else t("Unknown")


def pct(value):
    return f"{value:,.2f}%" if pd.notna(value) else t("Unknown")


def tea_label(code):
    size = "≤ 3 kg" if code == "090230" else "> 3 kg"
    return (
        f"{code} · "
        + tr("Black and partly fermented tea", "红茶及半发酵茶", "紅茶及半發酵茶")
        + f" · {size}"
    )


def live_data(markets, hs, periods, mode, strict=False):
    key = get_effective_api_key()[0] if mode == MODE_SUBSCRIPTION_API else None
    dates = {}
    try:
        dates = release_details("A" if periods[0] < 10000 else "M")[2]
    except ComtradeRateLimitError:
        raise
    except ComtradeError:
        st.caption(
            tr(
                "Release dates unavailable. Checking trade records directly.",
                "发布日期不可用，直接查询贸易记录。",
                "發布日期無法取得，直接查詢貿易紀錄。",
            )
        )
    results = {}
    progress = st.progress(0)
    try:
        for i, period in enumerate(periods):
            for j, market in enumerate(markets):
                progress.progress(
                    (i * 2 + j) / (len(periods) * 2),
                    text=f"UN Comtrade · {country(market)} · {period}",
                )
                raw = cached_product(market, hs, period, mode, key)
                results[market, period] = (classified_batch if strict else batch)(
                    raw, dates.get((market, period))
                )
    finally:
        progress.empty()
    return results


def labels(options, formatter):
    # Capture display labels in the current session, even if the language changes later.
    return {value: formatter(value) for value in options}.__getitem__


def show():
    state = st.session_state
    today = date.today()
    st.subheader(t("Market Opportunity Finder"), anchor=False)
    view_names = {
        "saved": tr(
            "Saved tea", "\u8336\u53f6\u793a\u4f8b", "\u8336\u8449\u7bc4\u4f8b"
        ),
        "live": tr(
            "Live comparison", "\u5b9e\u65f6\u5bf9\u6bd4", "\u5373\u6642\u6bd4\u8f03"
        ),
        "rank": tr(
            "Explore & rank",
            "\u5546\u54c1\u4e0e\u6392\u540d",
            "\u5546\u54c1\u8207\u6392\u540d",
        ),
    }
    st.html("""<style>
    .st-key-finder_view [data-testid="stButtonGroup"] {flex-wrap:wrap}
    .st-key-finder_view button {min-height:38px}
    @media(max-width:520px){
      .st-key-finder_view button {padding-inline:8px}
      .st-key-finder_view button p {font-size:13px}
    }
    </style>""")
    view = st.segmented_control(
        tr("Comparison", "\u5bf9\u6bd4", "\u6bd4\u8f03"),
        list(view_names),
        default="saved",
        required=True,
        format_func=view_names.__getitem__,
        key="finder_view",
    )
    if view == "rank":
        selection = explorer(country)
        if selection:
            markets, exporter, hs, kind, current, prior, source, saved, batches = (
                selection
            )
            if not saved:
                try:
                    detail = live_data(
                        markets, hs, current + prior, state.data_mode, strict=True
                    )
                except ComtradeError as exc:
                    state.pop("rank_pair", None)
                    st.error(str(exc))
                    return
                if any(
                    d["values"].get(c) != batches[k]["values"].get(c)
                    for k, d in detail.items()
                    for c in (0, exporter)
                ):
                    st.warning(
                        tr(
                            "The detailed query differs from the ranking. Refresh the cache before comparing.",
                            "\u6570\u636e\u4e0d\u4e00\u81f4\uff0c\u8bf7\u5237\u65b0",
                            "\u8cc7\u6599\u4e0d\u4e00\u81f4\uff0c\u8acb\u91cd\u65b0\u6574\u7406",
                        )
                    )
                    return
                batches = detail
            render_details(
                markets, exporter, hs, kind, current, prior, source, saved, batches
            )
        return
    with st.container(border=True):
        saved = view == "saved"
        a, b, c = st.columns(3)
        codes = list(ECONOMY_NAMES)

        def select(col, label, default, name):
            return col.selectbox(
                label,
                [default] if saved else codes,
                format_func=labels(codes, country),
                index=0 if saved else codes.index(default),
                disabled=saved,
                key=f"finder_{name}_{view}",
            )

        exporter = select(
            a, tr("Exporting country", "出口国", "出口國"), 699, "exporter"
        )
        markets = (
            select(b, tr("Market A", "市场甲", "市場甲"), 156, "a"),
            select(c, tr("Market B", "市场乙", "市場乙"), 702, "b"),
        )
        product_col, time_col = st.columns([1.25, 1])
        hs = (
            product_col.selectbox(
                "HS 2022",
                TEA_CODES,
                format_func=labels(TEA_CODES, tea_label),
                key="finder_product_saved",
            )
            if saved
            else product_search(product_col, "finder_product_live", manual=True)
        )
        if hs == "other":
            hs = product_col.text_input(
                tr("Six digits", "六位数字", "六位數字"),
                max_chars=6,
                key="finder_custom",
            ).strip()
        if saved:
            kind, year, month = "Annual", 2025, 1
            time_col.selectbox(t("Frequency"), ["2025 · " + t("Annual")], disabled=True)
        else:
            kind = time_col.segmented_control(
                t("Frequency"),
                ["Annual", "Monthly", "YTD"],
                format_func=labels(["Annual", "Monthly", "YTD"], t),
                default="Annual",
                required=True,
                key="finder_kind",
            )
            year = product_col.selectbox(
                t("Year"),
                range(today.year - int(kind == "Annual"), MIN_YEAR - 1, -1),
                key=f"finder_year_{kind}",
            )
            month = (
                1
                if kind == "Annual"
                else time_col.selectbox(
                    t("Through month")
                    if kind == "YTD"
                    else tr("Month", "月份", "月份"),
                    range(today.month if year == today.year else 12, 0, -1),
                    key=f"finder_month_{year}",
                )
            )
    if len({exporter, *markets}) < 3:
        st.warning(
            tr(
                "Select three different economies.",
                "请选择三个不同的经济体。",
                "請選擇三個不同的經濟體。",
            )
        )
        return
    if not re.fullmatch("[0-9]{6}", hs):
        st.info(
            tr(
                "Enter a six-digit HS product code, including leading zeros.",
                "请输入六位HS编码，保留开头的零。",
                "請輸入六位HS編碼，保留開頭的零。",
            )
        )
        return
    current, prior = window(kind, year, month, today)
    mode = state.data_mode
    if exporter == 699:
        st.caption(
            tr(
                "India-wide figures. These records cannot identify Assam origin.",
                "印度全国数据，无法单独识别阿萨姆邦的产地。",
                "印度全國資料，無法單獨識別阿薩姆邦的產地。",
            )
        )
    if saved:
        source = "UN Comtrade · " + tr(
            "saved public extract", "公开数据快照", "公開資料快照"
        )
        batches = saved_batches(hs)
    else:
        if mode == MODE_OFFLINE_DEMO or (
            mode == MODE_SUBSCRIPTION_API and not get_effective_api_key()[0]
        ):
            st.info(
                tr(
                    "Choose public preview under Data source, or use the saved example.",
                    "请在数据来源中选择公开预览，或使用已保存示例。",
                    "請在資料來源中選擇公開預覽，或使用已儲存範例。",
                )
            )
            return
        source = "UN Comtrade · " + t(mode)
        st.caption(
            tr(
                "Live comparison uses HS as reported. For matched HS 2022 records, choose Explore & rank.",
                "\u5b9e\u65f6\u5bf9\u6bd4\u4f7f\u7528\u539f\u59cb HS \u7248\u672c\u3002HS 2022 \u8bf7\u9009\u62e9\u5546\u54c1\u4e0e\u6392\u540d\u3002",
                "\u5373\u6642\u6bd4\u8f03\u4f7f\u7528\u539f\u59cb HS \u7248\u672c\u3002HS 2022 \u8acb\u9078\u64c7\u5546\u54c1\u8207\u6392\u540d\u3002",
            )
        )
        signature = (exporter, markets, hs, kind, current, mode)
        if st.button(
            tr("Compare markets", "比较市场", "比較市場"),
            type="primary",
            key="finder_run",
        ):
            state.finder_query = signature
        if state.get("finder_query") != signature:
            st.caption(
                tr(
                    "Uses matching periods in both markets and the previous year. Public preview requests one period at a time.",
                    "两个市场使用相同期间及上年同期。公开预览每次查询一个期间。",
                    "兩個市場使用相同期間及上年同期。公開預覽每次查詢一個期間。",
                )
            )
            return
        try:
            batches = live_data(markets, hs, (*current, *prior), mode)
        except ComtradeError as exc:
            state.pop('finder_query', None)
            st.error(
                tr(
                    "The comparison could not be retrieved. No estimates were substituted.",
                    "查询失败，未使用估算值。",
                    "查詢失敗，未使用估算值。",
                )
            )
            st.caption(str(exc))
            return
    render_details(markets, exporter, hs, kind, current, prior, source, saved, batches)


def render_details(markets, exporter, hs, kind, current, prior, source, saved, batches):
    period = str(current[0]) if len(current) == 1 else f"{current[0]}-{current[-1]}"
    results = compare(batches, markets, exporter, current, prior)
    for row in results:
        if any(
            not batches[row["market"], p].get("has_suppliers", True) for p in current
        ):
            row.update(top=[], eligible=None, seen=None)
    world = tr("World imports", "全球进口额", "全球進口額")
    origin = tr("Imports from ", "进口自", "進口自") + country(exporter)
    share = tr("Exporter share", "出口国份额", "出口國占比")
    yoy = tr("World imports YoY", "全球进口同比", "全球進口年增率")
    from_yoy = tr("Exporter YoY", "来自出口国的进口同比", "來自出口國的進口年增率")
    tiles = []
    for r in results:
        name = country(r["market"])
        for k, label, n in [
            ("world", world, "world_n"),
            ("origin", origin, "origin_n"),
        ]:
            tiles.append(
                {
                    "kind": "note",
                    "title": name + " · " + label,
                    "value": money(r[k]),
                    "caption": period,
                    "chip": f"{r[n]}/{len(current)}",
                    "chipTone": "blue" if r[n] == len(current) else "muted",
                    "note": (yoy if k == "world" else from_yoy)
                    + " · "
                    + pct(r["growth" if k == "world" else "origin_growth"]),
                }
            )
    stages = [
        {"label": country(r["market"]), "value": r["share"], "display": pct(r["share"])}
        for r in results
        if pd.notna(r["share"])
    ]
    render_blueprint_dashboard(
        title=country(exporter) + " → " + " / ".join(map(country, markets)),
        subtitle=f"HS {hs} · {t(kind)} · {period} · USD",
        badge=source,
        hero={
            "kind": "funnel",
            "title": share,
            "value": "",
            "caption": tr(
                "Share of each market’s reported imports",
                "占各市场报告进口额的比例",
                "占各市場申報進口額的比例",
            ),
            "stages": stages,
            "independent": True,
        },
        tiles=tiles,
        key=f"bp_finder_{hs}_{period}_{exporter}_{markets[0]}_{markets[1]}",
    )
    left, right = results
    a, b = map(country, markets)
    if len(stages) == 2:
        st.info(
            tr(
                f"{country(exporter)} supplied {pct(left['share'])} of {a}’s imports and {pct(right['share'])} of {b}’s imports for HS {hs} in {period}.",
                f"{period}，{country(exporter)}在{a}和{b}的HS {hs}进口中分别占{pct(left['share'])}和{pct(right['share'])}。",
                f"{period}，{country(exporter)}在{a}和{b}的HS {hs}進口中分別占{pct(left['share'])}和{pct(right['share'])}。",
            )
        )
    else:
        st.warning(
            tr(
                "Both shares require complete partner data and positive World totals for the same period.",
                "份额比较需要同期完整的伙伴数据及正的全球进口总额。",
                "占比比較需要同期完整的夥伴資料及正的全球進口總額。",
            )
        )
    st.table(
        pd.DataFrame(
            {
                tr("Indicator", "指标", "指標"): [world, origin, share, yoy, from_yoy],
                **{
                    country(r["market"]): [
                        money(r["world"]),
                        money(r["origin"]),
                        pct(r["share"]),
                        pct(r["growth"]),
                        pct(r["origin_growth"]),
                    ]
                    for r in results
                },
            }
        ),
        hide_index=True,
    )
    render_routes(exporter, results, country, hs, period)
    st.subheader(
        tr("Top five named suppliers", "前五大供应国及地区", "前五大供應國及地區"),
        anchor=False,
    )
    for col, r in zip(st.columns(2), results):
        with col, st.container(border=True):
            st.markdown("**" + country(r["market"]) + "**")
            if r["top"]:
                st.table(
                    pd.DataFrame(
                        [
                            {
                                "#": i,
                                tr("Supplier", "供应方", "供應方"): country(code),
                                "USD": f"{v:,.2f}",
                            }
                            for i, (code, v) in enumerate(r["top"], 1)
                        ]
                    ),
                    hide_index=True,
                )
            else:
                st.caption(t("Unknown"))
            if not saved:
                st.caption(
                    tr(
                        "Suppliers with every period reported",
                        "期间完整的供应方",
                        "期間完整的供應方",
                    )
                    + f" · {r['eligible']}/{r['seen']}"
                )
    st.caption(
        tr(
            "Importer-reported USD. World totals include unspecified origins. Rankings exclude World, the market itself and unallocated categories such as Other Asia, nes. Missing periods stay unknown. Smaller supplier lists may reflect reporting gaps.",
            "按进口方报告的美元金额。全球总额含未指定来源。排名不含全球、市场自身及其他亚洲等未分类项目。缺失期间保留为未知，名单可能因漏报而缩短。",
            "按進口方申報的美元金額。全球總額含未指定來源。排名不含全球、市場本身及其他亞洲等未分類項目。缺失期間保留為未知，名單可能因漏報而縮短。",
        )
    )
    dates = [d["retrieved"] for d in batches.values()]
    st.caption(
        f"{source} · {tr('Retrieved', '获取时间', '擷取時間')} {min(dates)}"
        + (f" – {max(dates)}" if min(dates) != max(dates) else "")
    )
    with st.expander(
        tr(
            "Reporting periods, sources and coverage",
            "报告期间、来源和覆盖情况",
            "報告期間、來源和涵蓋情況",
        )
    ):
        st.write(
            tr(
                "YoY compares the identical window one year earlier. YTD requires every month from January. Release date is for the reporter dataset, when available. Saved figures are selected records from the public responses.",
                "同比采用上年同期。年初至今要求从一月起每月完整。发布日期为报告方数据集的日期。保存的数据来自公开响应中的选定记录。",
                "年增率採用上年同期。年初至今要求從一月起每月完整。發布日期為報告方資料集的日期。儲存的資料來自公開回應中的選定紀錄。",
            )
        )
        details = []
        for m in markets:
            for p in (*current, *prior):
                d = batches[m, p]
                details.append(
                    {
                        tr("Market", "市场", "市場"): country(m),
                        tr("Period", "期间", "期間"): str(p),
                        world: money(d["values"].get(0)),
                        origin: money(d["values"].get(exporter)),
                        tr("Released", "发布日期", "發布日期"): d["released"]
                        or t("Unknown"),
                        tr("Rows", "记录数", "紀錄數"): d["count"],
                    }
                )
        st.dataframe(pd.DataFrame(details), hide_index=True)
        for m in markets:
            st.markdown(
                f"[{country(m)} · {current[-1]}](https://comtradeapi.un.org/public/v1/preview/C/{'A' if kind == 'Annual' else 'M'}/HS?reporterCode={m}&period={current[-1]}&cmdCode={hs}&flowCode=M)"
            )
        st.markdown("[UN Comtrade API](https://comtrade.un.org/en/api-docs)")
    st.download_button(
        tr("Download comparison (CSV)", "下载比较结果 (CSV)", "下載比較結果 (CSV)"),
        comparison_csv(results, batches, exporter, hs, kind, current, prior, source),
        file_name=f"imports_{exporter}_{markets[0]}_{markets[1]}_{hs}_{kind}_{current[-1]}.csv",
        mime="text/csv",
        on_click="ignore",
    )

    report_controls(results, batches, exporter, hs, kind, current, prior, source)

show()
