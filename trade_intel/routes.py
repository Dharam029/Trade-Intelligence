"""Offline regional schematic for the current Finder selection."""

from html import escape

import streamlit as st

from trade_intel.language import t, tr
from trade_intel.market import dependency

# Approximate interior label anchors (longitude, latitude), not ports.
ANCHORS = {
    699: (78, 22),
    156: (105, 35),
    96: (114.9, 4.6),
    116: (104.8, 12.5),
    360: (118, -2.5),
    418: (102.8, 19.7),
    458: (102, 4.5),
    104: (96, 21),
    608: (122, 13),
    702: (103.8, 1.3),
    764: (100.6, 15.5),
    704: (108.5, 15.5),
    626: (125.8, -8.8),
}
# Stylized coastlines, deliberately omit political boundaries.
LAND = [
    "M58 53H145L142 48 137 47 135 43 130 42 129 36 126 34 126 38 124 40 122 39 120 41 118 39 119 37 122 37 120 35 122 31 121 28 118 24 114 22 110 21 108 22 106 21 106 18 109 14 109 11 105 8.5 104 11 102 12 100 13.5 100 9 103 5 104 1.3 102 2.5 100 5 98 9 98 14 97 16 95 15.7 94 18 92 21 90 22 88 21.5 85 19 82 16 80 15 79 10 77 8 75 12 73 16 72 21 70 20 68 23 65 25 58 25Z",
    "M79.8 9.7L81 9 81.9 7 80 6 79.6 7Z",
    "M109 20L111 19 110 18 108.6 18.5Z",
    "M121 25L122 24 120.7 22 120 23Z",
    "M95 5.6L98 4 102 1 106 -5 104 -6 100 -2 97 2Z",
    "M105 -6L111 -6.5 115 -8.5 109 -8 105 -7Z",
    "M109 2L113 3 117 7 119 5 117 2 117 -3 114 -4 110 -3 108 0Z",
    "M119 -5L119 0 121 1 125 1 121 -1 123 -4 121 -3 120 -5Z",
    "M123 -10L125 -8.3 127 -8.4 125 -9.6Z",
    "M116 -8L122 -8 121 -8.8 116 -8.6Z",
    "M120 18L122 18.5 122 15 124 13 121 14 120 16Z",
    "M122 11L125 12 124 9 123 9Z",
    "M122 7L126 10 126.5 6 125 5.5 124 7Z",
    "M118 8L120 11 119 8Z",
    "M130 32L134 34 140 39 141 41 141 36 139 34 134 33 131 31Z",
    "M131 -1L135 -3 138 -2 141 -3 145 -4 145 -10 140 -8 137 -5 133 -4Z",
    "M124 -16L130 -12 136 -12 138 -16Z",
]
COLORS = ("#1f59cb", "#00796e")


def percent(value):
    return t("Unknown") if value is None else f"{value:.2f}%"


def project(code):
    lon, lat = ANCHORS[code]
    return (lon - 60) * 10, (50 - lat) * 8


def route_svg(exporter, results, country):
    x, y = project(exporter)
    lines = []
    pins = []
    for i, row in enumerate(results):
        market = row["market"]
        u, v = project(market)
        color = COLORS[i]
        # Only draw links for positive, fully observed exporter imports.
        if row["origin"] is None or row["origin"] <= 0:
            continue
        cx = (x + u) / 2 + (v - y) * (0.29 if i == 0 else -0.29)
        cy = (y + v) / 2 - (u - x) * (0.29 if i == 0 else -0.29)
        label = escape(
            f"{country(exporter)} → {country(market)} · {percent(row['share'])}"
        )
        lines.append(
            f'<path class="ati-link" d="M{x} {y} Q{cx} {cy} {u} {v}" stroke="{color}" stroke-width="4" fill="none" pathLength="1"><title>{label}</title></path>'
        )
    for i, code in enumerate([exporter, *(row["market"] for row in results)]):
        u, v = project(code)
        color = ("#172e54", *COLORS)[i]
        pins.append(
            f'<g transform="translate({u} {v})"><title>{escape(country(code))}</title><circle r="17" fill="{color}" opacity=".14"/><circle r="12" stroke="white" stroke-width="2" fill="{color}"/><text text-anchor="middle" y="5" fill="white" font-size="14" font-weight="700">{"EAB"[i]}</text></g>'
        )
    land = "".join(f'<path d="{path}"/>' for path in LAND)
    alt = escape(
        country(exporter)
        + " → "
        + " / ".join(country(row["market"]) for row in results)
    )
    return f"""<svg class="ati-region" viewBox="0 0 800 510" role="img" aria-label="{alt}" style="width:100%;display:block;background:#e9f2fa;border-radius:16px">
    <g transform="matrix(10 0 0 -8 -600 400)" fill="#fcfbf5" stroke="#bdcccf" stroke-width=".14">{land}</g>
    <path d="M0 80H800M0 160H800M0 240H800M0 320H800M0 400H800M0 480H800 M100 0V510M200 0V510M300 0V510M400 0V510M500 0V510M600 0V510M700 0V510" stroke="#7b96b0" opacity=".17"/>
    <path d="M0 400H800" stroke="#9eb6cc" stroke-dasharray="5 5"/>
    {"".join(lines)}{"".join(pins)}</svg>"""


def render_routes(exporter, results, country, hs, period):
    st.subheader(
        tr(
            "Trade routes and supplier dependency",
            "贸易路线与供应依赖度",
            "貿易路線與供應依賴度",
        ),
        anchor=False,
    )
    with st.container(border=True):
        left, right = st.columns([1.28, 1], vertical_alignment="center")
        with left:
            st.markdown(f"**E · {country(exporter)}**　 /　 HS {hs}　 /　 {period}")
            st.html(route_svg(exporter, results, country))
            st.caption(
                tr(
                    "Schematic trade links, not shipping paths. A line appears only for positive reported imports from the selected exporter.",
                    "示意图显示贸易关系，并非实际运输路线。仅当从所选出口国进口的金额为正时显示连线。",
                    "示意圖顯示貿易關係，並非實際運輸路線。僅當從所選出口國進口的金額為正時顯示連線。",
                )
            )
        with right:
            for i, row in enumerate(results):
                name = country(row["market"])
                leading = country(row["top"][0][0]) if row["top"] else t("Unknown")
                labels = [
                    country(exporter),
                    tr("Largest supplier", "最大供应方", "最大供應方")
                    + " · "
                    + leading,
                    tr("Top three combined", "前三名合计", "前三名合計"),
                ]
                bars = []
                for label, pct in zip(
                    labels, [row["share"], dependency(row, 1), dependency(row, 3)]
                ):
                    bar = (
                        ""
                        if pct is None
                        else f'<div style="background:#e5e9ef;border-radius:5px;height:7px"><div class="ati-share" style="height:100%;border-radius:5px;background:{COLORS[i]};width:{min(100, max(0, pct))}%"></div></div>'
                    )
                    bars.append(
                        f'<div style="margin:10px 0"><div style="display:flex;justify-content:space-between;gap:8px;font-size:14px;margin-bottom:5px"><span>{escape(label)}</span><b>{escape(percent(pct))}</b></div>{bar}</div>'
                    )
                st.html(
                    f'<strong style="font-size:19px;color:{COLORS[i]}">{"AB"[i]} · {escape(name)}</strong>'
                    + "".join(bars)
                )
            st.caption(
                tr(
                    "Each bar is a share of the market’s World imports. Named suppliers need all selected months. The rows overlap and should not be added.",
                    "各项均以该市场全球进口额为分母。仅统计所选月份完整的具名供应方。各项可能重叠，请勿相加。",
                    "各項均以該市場全球進口額為分母。僅統計所選月份完整的具名供應方。各項可能重疊，請勿相加。",
                )
            )
