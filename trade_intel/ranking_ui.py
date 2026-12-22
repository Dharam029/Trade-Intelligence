"""Product search and sortable, matched market rankings inside the Finder."""

from datetime import date

import pandas as pd
import streamlit as st

from trade_intel import ui_state
from trade_intel.comtrade_client import ComtradeError, ComtradeRateLimitError
from trade_intel.constants import (
    ECONOMY_NAMES,
    MODE_OFFLINE_DEMO,
    MODE_SUBSCRIPTION_API,
)
from trade_intel.language import t, tr
from trade_intel.market import TEA_CODES, window
from trade_intel.ranking import (
    CATALOG,
    OPTIONS,
    destinations,
    ranked,
    saved_ranking,
    split_period,
)
from trade_intel.ranking_table import ranking_table


def product_search(container, key, manual=False):
    options = ["090230", "090240", *(c for c in OPTIONS if c not in TEA_CODES)]
    names = OPTIONS.copy()
    if manual:
        options.insert(2, "other")
        names["other"] = tr(
            "Other HS revision · enter code",
            "其他HS版本 · 输入代码",
            "其他HS版本 · 輸入代碼",
        )
    code = container.selectbox(
        tr(
            "Search HS 2022 · English keyword or six digits",
            "搜索 HS 2022 · 英文关键词或六位代码",
            "搜尋 HS 2022 · 英文關鍵字或六位代碼",
        ),
        options,
        key=key,
        format_func=names.__getitem__,
        filter_mode="fuzzy",
        icon=":material/search:",
    )
    if code in CATALOG:
        container.caption(f"HS 2022 (H6) · {code} · {CATALOG[code]}")
    return code


def span(periods):
    return str(periods[0]) if len(periods) == 1 else f"{periods[0]}–{periods[-1]}"


def fetch_rankings(markets, exporter, hs, periods, mode):
    key = ui_state.get_effective_api_key()[0] if mode == MODE_SUBSCRIPTION_API else None
    bar = st.progress(
        0, text=tr("Checking release dates…", "正在查询发布日期…", "正在查詢發布日期…")
    )
    try:
        try:
            dates = ui_state.release_details("A" if periods[0] < 10000 else "M")[2]
        except ComtradeRateLimitError:
            raise
        except ComtradeError:
            dates = {}
        out = {}
        for i, period in enumerate(periods):
            bar.progress(
                i / len(periods),
                text=f"UN Comtrade · {period} · {i + 1}/{len(periods)}",
            )
            raw = ui_state.cached_ranking(markets, exporter, hs, period, mode, key)
            out.update(split_period(raw, markets, period, dates))
        return out
    finally:
        bar.empty()


def explorer(country):
    state = st.session_state
    today = date.today()
    st.markdown(
        "### "
        + tr(
            "Product Explorer and Market Ranking",
            "商品搜索与市场排名",
            "商品搜尋與市場排名",
        )
    )
    st.caption(
        tr(
            "Search official English product names, e.g. smartphones, tea or 090230. Selected Chinese aliases are search aids. Only HS 2022 records enter the ranking.",
            "可用英文商品名称、部分中文别名或六位代码搜索。排名仅使用 HS 2022 数据。",
            "可用英文商品名稱、部分中文別名或六位代碼搜尋。排名僅使用 HS 2022 資料。",
        )
    )
    with st.container(border=True):
        hs = product_search(st, "rank_hs")
        source_labels = {
            "sample": tr("Saved tea data", "茶叶存档", "茶葉存檔"),
            "api": tr("Live ranking", "实时排名", "即時排名"),
        }
        if hs in TEA_CODES:
            saved = (
                st.segmented_control(
                    t("Data source"),
                    list(source_labels),
                    format_func=source_labels.__getitem__,
                    required=True,
                    default="sample",
                    key="rank_source",
                )
                == "sample"
            )
        else:
            saved = False
        left, right = st.columns(2)
        names = {m: country(m) for m in ECONOMY_NAMES}
        exporter = left.selectbox(
            tr("Exporter", "出口方", "出口方"),
            [699] if saved else list(names),
            format_func=names.__getitem__,
            disabled=saved,
            key=f"rank_export_{saved}",
        )
        if saved:
            periods = [2025, 202601] if hs == "090230" else [2025]
            period = right.selectbox(
                tr("Saved period", "存档日期", "存檔日期"),
                periods,
                format_func={
                    2025: t("Annual") + " · 2025",
                    202601: t("Monthly") + " · 2026-01",
                }.__getitem__,
                key=f"rank_sample_{hs}",
            )
            kind, year, month = (
                ("Annual", 2025, 1) if period == 2025 else ("Monthly", 2026, 1)
            )
        else:
            kinds = {k: t(k) for k in ("Annual", "Monthly", "YTD")}
            kind = right.segmented_control(
                t("Frequency"),
                list(kinds),
                format_func=kinds.__getitem__,
                required=True,
                default="Annual",
                key="rank_kind",
            )
            year = left.selectbox(
                t("Year"),
                range(today.year - int(kind == "Annual"), 2021, -1),
                key=f"rank_year_{kind}",
            )
            month = (
                1
                if kind == "Annual"
                else right.selectbox(
                    t("Through month")
                    if kind == "YTD"
                    else tr("Month", "月份", "月份"),
                    range(today.month if year == today.year else 12, 0, -1),
                    key=f"rank_month_{year}",
                )
            )
    current, prior = window(kind, year, month, today)
    markets = destinations(exporter)
    mode = state.data_mode
    signature = (hs, exporter, kind, current, "saved" if saved else mode)
    source = "UN Comtrade · HS 2022 · " + (
        tr("saved extract", "存档", "存檔") if saved else t(mode)
    )
    st.caption(
        f"{source} · {country(exporter)} · {t(kind)} · {span(current)} / {span(prior)} · USD"
    )
    if exporter == 699:
        st.caption(
            tr(
                "India-wide figures. Assam origin cannot be identified.",
                "印度全国数据，无法识别阿萨姆邦原产地。",
                "印度全國資料，無法識別阿薩姆邦原產地。",
            )
        )
    if saved:
        batches = saved_ranking(hs, current, prior)
    else:
        if mode == MODE_OFFLINE_DEMO or (
            mode == MODE_SUBSCRIPTION_API and not ui_state.get_effective_api_key()[0]
        ):
            st.info(
                tr(
                    "Choose public preview in Data source to rank live markets. Saved samples cover 090230 and 090240.",
                    "请选择公开预览进行实时排名。存档包含 090230 和 090240。",
                    "請選擇公開預覽進行即時排名。存檔包含 090230 和 090240。",
                )
            )
            return
        st.caption(
            tr(
                "One request per period across all destinations, plus a release check. Longer YTD windows take more time.",
                "每个时期对所有市场发出一次请求，另查询发布日期。年初至今查询耗时较长。",
                "每個時期對所有市場發出一次請求，另查詢發布日期。年初至今查詢耗時較長。",
            )
        )
        if st.button(
            tr("Rank markets", "查询排名", "查詢排名"),
            key="rank_submit",
            type="primary",
        ):
            state.rank_query = signature
            state.pop("rank_pair", None)
        if state.get("rank_query") != signature:
            return
        try:
            batches = fetch_rankings(markets, exporter, hs, current + prior, mode)
        except ComtradeError as exc:
            state.pop("rank_query", None)
            state.pop("rank_pair", None)
            st.error(
                tr(
                    "Ranking paused. Wait before retrying. Successful periods are cached.",
                    "查询暂停。请稍后重试，成功的请求已缓存。",
                    "查詢暫停。請稍後重試，成功的請求已快取。",
                )
            )
            st.caption(str(exc))
            return
    return rank_table(
        country,
        signature,
        batches,
        markets,
        exporter,
        hs,
        kind,
        current,
        prior,
        source,
        saved,
    )


def rank_table(
    country,
    signature,
    batches,
    markets,
    exporter,
    hs,
    kind,
    current,
    prior,
    source,
    saved,
):
    state = st.session_state
    metrics = {
        "world": tr("World imports", "全球进口额", "全球進口額"),
        "growth": tr("Import growth YoY", "进口同比", "進口同比"),
        "share": tr("Exporter share", "出口方份额", "出口方佔比"),
    }
    a, b = st.columns([2, 1])
    metric = a.selectbox(
        tr("Rank by", "排名指标", "排名指標"),
        list(metrics),
        format_func=metrics.__getitem__,
        key="rank_metric",
    )
    ascending = b.toggle(tr("Lowest first", "从低到高", "由低到高"), key="rank_asc")
    rows = ranked(batches, exporter, current, prior, metric, ascending)
    st.caption(
        "   ·   ".join(
            f"{label} {sum(pd.notna(r[k]) for r in rows)}/{len(markets)}"
            for k, label in metrics.items()
        )
    )
    n = len(current)
    data = []
    for r in rows:
        data.append(
            {
                "#": str(r["rank"]) if r["rank"] else "—",
                tr("Market", "市场", "市場"): country(r["market"]),
                metrics["world"]: f"${r['world']:,.2f}"
                if r["world"] is not None
                else t("Unknown"),
                metrics["growth"]: f"{r['growth']:+.2f}%"
                if pd.notna(r["growth"])
                else t("Unknown"),
                metrics["share"]: f"{r['share']:.2f}%"
                if r["share"] is not None
                else t("Unknown"),
                tr(
                    "World now / prior", "全球 当期 / 上期", "全球 當期 / 上期"
                ): f"{r['world_n']}/{n} · {r['prior_n']}/{n}",
                tr(
                    "Origin now / prior", "来源 当期 / 上期", "來源 當期 / 上期"
                ): f"{r['origin_n']}/{n} · {r['prior_origin_n']}/{n}",
            }
        )
    ranking_table(data, metrics[metric], ascending, t("Unknown"))
    st.caption(
        tr(
            "Coverage counts refer to observed periods for World and exporter, current then prior. A missing month invalidates that series. Growth and share require a positive denominator. Unknown entries stay unranked.",
            "覆盖数依次为当期和上年同期的全球及出口方有效期数。缺月则不汇总。分母须为正，未知项不排名。",
            "涵蓋數依次為當期和上年同期的全球及出口方有效期數。缺月則不彙總。分母須為正，未知項不排名。",
        )
    )
    dates = [str(d["retrieved"]) for d in batches.values()]
    st.caption(
        tr("Retrieved", "获取时间", "擷取時間")
        + " · "
        + min(dates)
        + (" – " + max(dates) if min(dates) != max(dates) else "")
    )
    with st.expander(
        tr("Period coverage and sources", "期间覆盖和来源", "期間涵蓋與來源")
    ):
        st.write(
            tr(
                "Only H6 is retained. Other or unknown revisions are excluded. Missing observations do not prove zero trade. A release date describes the reporter dataset.",
                "只保留 H6，排除其他或未知版本。缺失不代表零贸易。日期为报告方数据集发布日期。",
                "只保留 H6，排除其他或未知版本。缺失不代表零貿易。日期為申報方資料集發布日期。",
            )
        )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        tr("Market", "市场", "市場"): country(m),
                        tr("Period", "期间", "期間"): str(p),
                        metrics["world"]: d["values"].get(0),
                        country(exporter): d["values"].get(exporter),
                        tr("Excluded rows", "排除行数", "排除列數"): d["excluded"],
                        tr("Released", "发布日期", "發布日期"): d["released"]
                        or t("Unknown"),
                    }
                    for (m, p), d in batches.items()
                ]
            ),
            hide_index=True,
        )
        st.markdown(
            "[UN Comtrade API](https://comtrade.un.org/en/api-docs) · [HS 2022](https://comtradeapi.un.org/files/v1/app/reference/H6.json)"
        )
    records = []
    for r in rows:
        records.append(
            {
                "source": source,
                "hs6": hs,
                "product": CATALOG[hs],
                "classification": "H6",
                "exporter": ECONOMY_NAMES[exporter],
                "market": ECONOMY_NAMES[r["market"]],
                "frequency": kind,
                "current": span(current),
                "prior": span(prior),
                "sort": metric,
                "ascending": ascending,
                **{
                    k: r[k]
                    for k in (
                        "rank",
                        "world",
                        "origin",
                        "base",
                        "prior_origin",
                        "growth",
                        "share",
                        "world_n",
                        "origin_n",
                        "prior_n",
                        "prior_origin_n",
                        "excluded",
                    )
                },
                "world_gaps": "|".join(map(str, r["gaps"][0])),
                "origin_gaps": "|".join(map(str, r["gaps"][exporter])),
                "retrieved_first": min(dates),
                "retrieved_last": max(dates),
            }
        )
    st.download_button(
        tr("Download ranking (CSV)", "下载排名 (CSV)", "下載排名 (CSV)"),
        pd.DataFrame(records).to_csv(index=False).encode("utf-8-sig"),
        f"ranking_{exporter}_{hs}_{kind}_{current[-1]}.csv",
        "text/csv",
        on_click="ignore",
    )
    st.markdown("#### " + tr("Compare two markets", "对比两个市场", "比較兩個市場"))
    if saved:
        st.caption(
            tr(
                "Saved supplier lists cover China and Singapore annually. For other markets or months, use live mode for supplier rankings.",
                "存档仅含中国和新加坡年度供应方排名，其他市场或月份请使用实时模式。",
                "存檔僅含中國和新加坡年度供應方排名，其他市場或月份請使用即時模式。",
            )
        )
    options = {m: country(m) for m in markets}
    a, b = st.columns(2)
    preferred = [c for c in (156, 702, 699) if c in markets]
    pair = tuple(
        col.selectbox(
            label,
            markets,
            format_func=options.__getitem__,
            index=markets.index(preferred[i]),
            key=f"rank_pick_{exporter}_{i}",
        )
        for i, (col, label) in enumerate(
            [
                (a, tr("Market A", "市场 A", "市場 A")),
                (b, tr("Market B", "市场 B", "市場 B")),
            ]
        )
    )
    if pair[0] == pair[1]:
        st.warning(
            tr("Choose different markets.", "请选择不同市场。", "請選擇不同市場。")
        )
        return
    if st.button(
        tr("Open Finder comparison", "打开详细对比", "開啟詳細比較"),
        key="rank_open",
        type="primary",
    ):
        state.rank_pair = (signature, pair)
    if state.get("rank_pair") != (signature, pair):
        return
    return (
        pair,
        exporter,
        hs,
        kind,
        current,
        prior,
        source,
        saved,
        {(m, p): batches[m, p] for m in pair for p in current + prior},
    )
