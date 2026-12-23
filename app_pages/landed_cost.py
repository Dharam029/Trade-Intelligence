"""Two independent planning scenarios. No trade observations or tariff lookup."""

import pandas as pd
import streamlit as st

from trade_intel.blueprint_ui import render_blueprint_dashboard
from trade_intel.constants import ECONOMY_NAMES
from trade_intel.landed import estimate
from trade_intel.language import t, tr
from trade_intel.ranking_ui import product_search

st.subheader(t("Market Entry & Landed Cost"))
st.caption(
    tr(
        "Hypothetical estimates in USD using your inputs only. Blank means unknown. Enter 0 only for a confirmed zero.",
        "仅根据您的输入以美元估算。留空代表未知，确认无费用才填 0。",
        "僅根據您的輸入以美元估算。留空代表未知，確認無費用才填 0。",
    )
)
names = {c: t(v) for c, v in ECONOMY_NAMES.items()}
a, b = st.columns([1, 2])
origin = a.selectbox(
    tr("Country of origin", "原产国", "原產國"),
    list(names),
    format_func=names.__getitem__,
    key="cost_origin",
)
hs = product_search(b, "cost_product")
choices = [c for c in names if c != origin]
cols = st.columns(2)
markets = []
for j, col in enumerate(cols):
    opts = [c for c in choices if c not in markets]
    markets.append(
        col.selectbox(
            tr("Destination", "目的地", "目的地") + " " + "AB"[j],
            opts,
            index=opts.index(702) if j and 702 in opts else 0,
            format_func=names.__getitem__,
            key=f"cost_destination_{j}",
        )
    )
st.markdown(
    "[WTO · Tariff & Trade Data](https://ttd.wto.org/en)　 /　 [ITC · Market Access Map](https://www.macmap.org/)"
)
st.info(
    tr(
        "Check the national tariff line, applicable rate, origin eligibility and taxes for both markets. This model applies a percentage duty to goods plus freight and insurance. Include nonrecoverable taxes in fees. No rates are fetched.",
        "请核实两地的税号、适用税率、原产地资格和税费。按货值加运费及保险费计算从价关税。不可抵扣税费计入其他费用。税率需手动输入。",
        "請核實兩地的稅號、適用稅率、原產地資格和稅費。按貨值加運費及保險費計算從價關稅。不可抵扣稅費計入其他費用。稅率需手動輸入。",
    )
)
fields = [
    tr("Units per shipment", "每批数量", "每批數量"),
    tr("Product cost per unit", "单位产品成本", "單位產品成本"),
    tr("Freight per shipment", "每批运费", "每批運費"),
    tr("Insurance per shipment", "每批保险费", "每批保險費"),
    tr("Duty rate (%)", "关税率 (%)", "關稅率 (%)"),
    tr("Other fees and taxes per shipment", "每批其他费用及税费", "每批其他費用及稅費"),
    tr("Net selling price per unit", "单位净售价", "單位淨售價"),
]
rows = []
for col, market in zip(st.columns(2), markets):
    with col.container(border=True):
        st.markdown("#### " + names[market])
        prefix = f"cost_{origin}_{hs}_{market}"
        vals = [
            st.number_input(
                label,
                min_value=0.0 if i else 1,
                value=None,
                key=f"{prefix}_{i}",
                **({"format": "%.4f"} if i else {}),
            )
            for i, label in enumerate(fields)
        ]
        rows.append(estimate(*vals))

st.markdown("### " + tr("Scenario comparison", "情景比较", "情境比較"))
st.caption(
    tr(
        "Break-even covers landed costs only. Margin uses net selling price and is undefined at zero price. Selling expenses and overhead are excluded.",
        "盈亏平衡价仅覆盖到岸成本。毛利率按净售价计算，售价为零时无定义。不含销售及管理费用。",
        "損益平衡價僅涵蓋到岸成本。毛利率按淨售價計算，售價為零時無定義。不含銷售及管理費用。",
    )
)
labels = [
    tr("Duty base", "计税基础", "計稅基礎"),
    tr("Duty amount", "关税额", "關稅額"),
    tr("Shipment total", "整批总成本", "整批總成本"),
    tr("Landed cost per unit", "单位到岸成本", "單位到岸成本"),
    tr("Break-even per unit", "单位盈亏平衡价", "單位損益平衡價"),
    tr("Gross margin", "毛利率", "毛利率"),
]


def fmt(x, i):
    if x is None:
        return t("Unknown")
    return f"{x:,.2f}%" if i == 5 else f"${x:,.4f}"


st.table(
    pd.DataFrame(
        {
            names[m]: [fmt(x, i) for i, x in enumerate(list(row.values())[-6:])]
            for m, row in zip(markets, rows)
        },
        index=labels,
    )
)
if all(r["landed_unit_usd"] is not None for r in rows):
    stages = [
        {
            "label": names[m],
            "display": fmt(r["landed_unit_usd"], 3),
            "value": float(r["landed_unit_usd"]),
        }
        for m, r in zip(markets, rows)
    ]
    render_blueprint_dashboard(
        title=labels[3],
        subtitle=f"{names[origin]} / HS 2022 {hs}",
        badge="USD",
        key="cost_panel",
        hero={
            "kind": "funnel",
            "independent": True,
            "title": labels[3],
            "value": stages[0]["display"],
            "caption": names[markets[0]],
            "help": labels[4],
            "stages": stages,
        },
        tiles=[
            {
                "kind": "note",
                "title": names[m],
                "value": fmt(r[k], i),
                "note": labels[i],
                "caption": "",
            }
            for m, r in zip(markets, rows)
            for i, k in [(4, "break_even_usd"), (5, "gross_margin_pct")]
        ],
    )
verified = st.checkbox(
    tr(
        "I checked both markets’ applicable rates, origin eligibility and taxes for these inputs before export.",
        "导出前，我已核实两地适用税率、原产地资格和税费。",
        "匯出前，我已核實兩地適用稅率、原產地資格和稅費。",
    ),
    key=f"verify_{origin}_{hs}_{markets}_{[list(r.values())[:7] for r in rows]}",
)
export = pd.DataFrame(
    [
        {
            "scenario": "Hypothetical USD",
            "origin": ECONOMY_NAMES[origin],
            "destination": ECONOMY_NAMES[m],
            "HS2022": hs,
            "basis": "Goods + freight + insurance",
            "user_checked": verified,
            **r,
        }
        for m, r in zip(markets, rows)
    ]
)
st.download_button(
    t("Download CSV"),
    export.to_csv(index=False, na_rep="Unknown").encode("utf-8-sig"),
    f"landed_{hs}.csv",
    "text/csv",
    disabled=not verified,
)

if verified:
    st.session_state.strategy_cost = (
        (origin, hs, tuple(sorted(markets))),
        dict(zip(markets, rows)),
    )
else:
    st.session_state.pop("strategy_cost", None)
