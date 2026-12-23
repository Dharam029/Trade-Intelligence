"""Supplier concentration and hypothetical exposure."""

from datetime import date

import pandas as pd
import streamlit as st

from trade_intel import supply as sc
from trade_intel import ui_state
from trade_intel.analytics import format_usd_compact
from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.cases import UN_NOTE, note490
from trade_intel.comtrade_client import ComtradeError, ComtradeRateLimitError
from trade_intel.constants import (
    ECONOMY_NAMES,
    MODE_OFFLINE_DEMO,
    MODE_SUBSCRIPTION_API,
)
from trade_intel.language import t, tr
from trade_intel.market import SUPPLIERS, window
from trade_intel.ranking_ui import product_search, span


def name(c):
    if c == 490:
        return t("Other Asia, nes")
    return t(ECONOMY_NAMES.get(c, SUPPLIERS.get(c, f"UN {c}")))


def pct(x):
    return t("Unknown") if x is None else f"{x:.2f}%" if not 0 < x < 0.01 else "<0.01%"


def money(x):
    return format_usd_compact(x) if x is not None else t("Unknown")


def index(x):
    return f"{x:,.1f}" if x is not None else t("Unknown")


def live(importer, hs, periods, mode):
    key = ui_state.get_effective_api_key()[0] if mode == MODE_SUBSCRIPTION_API else None
    if mode == MODE_OFFLINE_DEMO or (mode == MODE_SUBSCRIPTION_API and not key):
        st.info(
            tr(
                "Choose public preview or enter an API key under Data source.",
                "请在数据源中选择公开预览或输入密钥。",
                "請在資料來源中選擇公開預覽或輸入金鑰。",
            )
        )
        st.stop()
    sig = (importer, hs, periods, mode)
    if st.button(tr("Load imports", "加载进口数据", "載入進口資料"), type="primary"):
        batches = {}
        bar = st.progress(0)
        try:
            try:
                dates = ui_state.release_details("A" if periods[0] < 10000 else "M")[2]
            except ComtradeRateLimitError:
                raise
            except ComtradeError:
                dates = {}
            for i, p in enumerate(periods):
                bar.progress(
                    i / len(periods), text=f"UN Comtrade · {p} · {i + 1}/{len(periods)}"
                )
                try:
                    raw = ui_state.cached_product(importer, hs, p, mode, key)
                    batches[p] = sc.parse(
                        raw, importer, hs, p, dates.get((importer, p))
                    )
                except ComtradeRateLimitError:
                    raise
                except (ComtradeError, KeyError, ValueError, TypeError):
                    batches[p] = {"values": {}, "error": True}
        except ComtradeRateLimitError:
            st.session_state.pop("supply_result", None)
            st.warning(
                tr(
                    "UN Comtrade rate limit reached. Retry later.",
                    "已达到请求上限，请稍后重试。",
                    "已達到請求上限，請稍後重試。",
                )
            )
            st.stop()
        finally:
            bar.empty()
        st.session_state.supply_result = (sig, batches)
    last, data = st.session_state.get("supply_result", (None, None))
    if last != sig:
        st.stop()
    return data


st.subheader(t("Supply Chain Intelligence"))
sample = st.toggle(
    tr(
        "Saved example · India’s processor and controller imports",
        "保存示例 · 印度处理器和控制器进口",
        "儲存範例 · 印度處理器和控制器進口",
    ),
    value=True,
    key="supply_example",
)
if sample:
    importer, hs, kind = 699, "854231", "Annual"
    current, prior = (2025,), (2024,)
    batches = sc.saved()
else:
    today = date.today()
    with st.container(border=True):
        left, right = st.columns([1, 2])
        importer = left.selectbox(
            tr("Importer", "进口国", "進口國"),
            list(ECONOMY_NAMES),
            format_func={c: name(c) for c in ECONOMY_NAMES}.__getitem__,
        )
        st.session_state.setdefault("supply_hs", "854231")
        hs = product_search(right, "supply_hs")
        a, b, c = st.columns(3)
        kind = a.selectbox(
            t("Frequency"),
            ["Annual", "Monthly", "YTD"],
            format_func={k: t(k) for k in ("Annual", "Monthly", "YTD")}.__getitem__,
        )
        year = b.selectbox(
            t("Year"), range(today.year - int(kind == "Annual"), 2021, -1)
        )
        month = c.selectbox(
            t("Month"),
            range(1, (today.month if year == today.year else 12) + 1),
            disabled=kind == "Annual",
        )
        current, prior = window(kind, year, month, today)
        if kind != "Annual":
            st.caption(
                tr(
                    "Monthly releases may be provisional.",
                    "月度数据可能为初步数据。",
                    "月度資料可能為初步資料。",
                )
            )
        batches = live(importer, hs, current + prior, st.session_state.data_mode)

now, old = (sc.exposure(batches, w) for w in (current, prior))
rows = list(sc.changes(now, old))
suppliers = [c for c, a, _, _ in rows if sc.named(c, importer) and a and a > 0]
label = f"{name(importer)} · HS 2022 {hs} · {t(kind)} · {span(current)} / {span(prior)}"
st.caption(f"UN Comtrade · {label} · USD")
if now.hhi is None or old.hhi is None:
    st.warning(
        tr(
            "HHI requires a positive World total and matching origin values in every period. Check coverage below.",
            "计算 HHI 需要各期全球总额为正且来源数据完整匹配。请查看覆盖情况。",
            "計算 HHI 需要各期全球總額為正且來源資料完整匹配。請查看涵蓋情況。",
        )
    )


top = tr("Leading named suppliers", "主要供应国", "主要供應國")
share = tr("Share of imports", "进口占比", "進口佔比")
origin = tr("Origin", "来源地", "來源地")
world = tr("World imports", "全球进口额", "全球進口額")
coverage = tr("Coverage", "覆盖情况", "涵蓋情況")
if suppliers:
    render_blueprint_dashboard(
        title=top,
        subtitle=label,
        badge="H6",
        key="supply_panel",
        hero={
            "kind": "funnel",
            "independent": True,
            "title": share,
            "value": pct(now.shares[suppliers[0]]),
            "help": world,
            "caption": name(suppliers[0]),
            "stages": [
                {
                    "label": name(c),
                    "display": pct(now.shares[c]),
                    "value": now.shares[c],
                }
                for c in suppliers[:5]
            ],
        },
        tiles=[
            {
                "kind": "note",
                "title": f"{title} · {span(periods)}",
                "value": v,
                "note": note,
                "caption": "",
            }
            for result, periods in [(now, current), (old, prior)]
            for title, v, note in [
                (world, money(result.world), "USD"),
                ("HHI", index(result.hhi), "0 – 10,000"),
            ]
        ],
    )
st.caption(
    tr(
        "HHI sums squared percentage shares across all reported origins, including self-imports and grouped categories such as Other Asia, nes. Groups can overstate country concentration. The chart and scenarios use named foreign economies only.",
        "HHI 为全部来源占比（百分数）的平方和，含本国和亚洲其他未列明地区等合并项。合并项可能高估集中度。图表和情景仅列具名外国经济体。",
        "HHI 為全部來源佔比（百分數）的平方和，含本國和亞洲其他未列明地區等合併項。合併項可能高估集中度。圖表和情境僅列具名外國經濟體。",
    )
)


if 490 in now.values or 490 in old.values:
    st.caption(note490() + f" [UN Comtrade]({UN_NOTE})")


@st.fragment
def scenario():
    st.markdown(
        "### " + tr("Hypothetical supply disruption", "假设供应中断", "假設供應中斷")
    )
    a, b = st.columns(2)
    selected = a.selectbox(
        tr("Supplier", "供应国", "供應國"),
        suppliers,
        index=suppliers.index(156) if 156 in suppliers else 0,
        format_func={c: name(c) for c in suppliers}.__getitem__,
        key="supply_origin",
    )
    reduction = b.slider(
        tr("Reduction (%)", "减少比例 (%)", "減少比例 (%)"),
        0,
        100,
        25,
        key="supply_cut",
    )
    value, portion = sc.disruption(now, selected, reduction)
    a.metric(tr("Affected imports", "受影响进口额", "受影響進口額"), f"${value:,.2f}")
    b.metric(
        tr("Share of baseline imports", "占原进口总额", "佔原進口總額"), pct(portion)
    )
    st.caption(
        f"{name(selected)} · {money(now.values[selected])} × {reduction}% · "
        + tr(
            "Constant prices and no substitution. This measures exposure only. Prices and replacement capacity are unknown.",
            "假设价格不变且无替代。仅衡量风险敞口，未来价格与替代能力未知。",
            "假設價格不變且無替代。僅衡量風險敞口，未來價格與替代能力未知。",
        )
    )
    others = [f"{name(c)} ({pct(now.shares[c])})" for c in suppliers if c != selected][
        :5
    ]
    st.markdown(
        "**"
        + tr(
            "Other existing suppliers to research",
            "其他可研究的现有供应国",
            "其他可研究的現有供應國",
        )
        + "**  \n"
        + (" · ".join(others) or t("Unknown"))
    )


if suppliers:
    with st.container(border=True):
        scenario()
else:
    st.info(
        tr(
            "No named supplier has a usable positive share for this scenario.",
            "暂无具备有效正占比的供应国。",
            "暫無具備有效正佔比的供應國。",
        )
    )

st.markdown("### " + tr("Dependency by origin", "各来源依赖度", "各來源依賴度"))
st.caption(
    tr(
        "Change is in percentage points. Unknown means a value is missing or the denominator is unavailable. Coverage counts observations in each window.",
        "变化以百分点表示。未知代表缺失或分母不可用。覆盖情况为各期观测数。",
        "變化以百分點表示。未知代表缺失或分母不可用。涵蓋情況為各期觀測數。",
    )
)


def count(base, c):
    return f"{base.counts.get(c, 0)}/{len(current)}"


frame = pd.DataFrame(
    [
        [
            name(c),
            c,
            now.values.get(c),
            a,
            b,
            d,
            count(now, c),
            count(old, c),
            old.values.get(c),
        ]
        for c, a, b, d in rows
    ],
    columns=[
        origin,
        "UN",
        f"USD {span(current)}",
        f"% {span(current)}",
        f"% {span(prior)}",
        tr("Change (pp)", "变化（百分点）", "變化（百分點）"),
        f"{coverage} {span(current)}",
        f"{coverage} {span(prior)}",
        f"USD {span(prior)}",
    ],
)
if rows:
    st.dataframe(
        frame,
        placeholder=t("Unknown"),
        column_config={
            k: st.column_config.NumberColumn(format="%.3f")
            for k in frame.columns[[2, 3, 4, 5, 8]]
        },
        hide_index=True,
        width="stretch",
        height=320,
    )
    st.download_button(
        t("Download CSV"),
        frame.to_csv(index=False, na_rep="Unknown").encode("utf-8-sig"),
        f"origins_{importer}_{hs}_{kind}_{span(current)}.csv",
        "text/csv",
    )
st.markdown("#### " + coverage + " · UN Comtrade")
for p in current + prior:
    r = batches[p]
    status = (
        tr("Request failed", "请求失败", "請求失敗")
        if r.get("error")
        else tr("Retrieved", "获取日期", "取得日期")
        + " "
        + str(r.get("retrieved") or t("Unknown"))
    )
    st.caption(
        f"{p} · {world} {money(r['values'].get(0))} · {status} · {t('Release date')} {r.get('released') or t('Unknown')} · {tr('Excluded revisions', '排除的其他版本记录', '排除的其他版本紀錄')} {r.get('excluded', 0)}"
    )
if sample:
    st.markdown(
        " · ".join(
            f"[UN Comtrade {p}]({sc.SAMPLE['source'].format(period=p)})"
            for p in current + prior
        )
    )
