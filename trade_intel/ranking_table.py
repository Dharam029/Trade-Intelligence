"""Responsive, keyboard-scrollable table for the Finder's ranked output."""

from html import escape

import streamlit as st

from trade_intel.language import tr

CSS = """
.ati-rank {overflow-x:auto;border:1px solid #deded6;border-radius:14px;background:#fcfbf8;color:#15354a}
.ati-rank table {border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
.ati-rank th,.ati-rank td {padding:10px 12px;text-align:right;white-space:nowrap;border:none;border-bottom:1px solid #e5e5dc}
.ati-rank th {background:#eef2f4;color:#28475c;font-size:13px}
.ati-rank :is(th,td):nth-child(2){text-align:left;font-weight:600}
.ati-rank tr:last-child td {border-bottom:none}
.ati-rank .ordered {background:#eaf0fc;color:#1e52a1;font-weight:600}
.ati-rank th.ordered {background:#dce8fb}
.ati-rank tbody tr:hover td {background:#def1ed}
.ati-rank td.unknown {color:#66717b;font-weight:400}
.ati-rank td:first-child {width:3em;color:#587180}
.ati-rank:focus-visible {outline:2px solid #2e6fff;outline-offset:-2px}
@media(max-width:760px){
 .ati-rank {max-height:58vh;overflow:auto}
 .ati-rank th {position:sticky;top:0;z-index:2}
 .ati-rank th,.ati-rank td {padding:9px;font-size:13px}
 .ati-rank :is(th,td):nth-child(2){position:sticky;left:0;background:#f2f4ee;box-shadow:1px 0 #deded6}
 .ati-rank th:nth-child(2){z-index:3}
}
"""


def ranking_table(data, selected, ascending, unknown):
    direction = "ascending" if ascending else "descending"
    headers = []
    for label in data[0]:
        attr = f' class="ordered" aria-sort="{direction}"' if label == selected else ""
        arrow = (" ↑" if ascending else " ↓") if label == selected else ""
        headers.append(f'<th scope="col"{attr}>{escape(label)}{arrow}</th>')
    body = []
    for row in data:
        cells = []
        for key, value in row.items():
            css = ("ordered " if key == selected else "") + (
                "unknown" if value == unknown else ""
            )
            cells.append(f'<td class="{css}">{escape(value)}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    label = tr("Market ranking", "市场排名", "市場排名")
    st.html(
        f'<style>{CSS}</style><div class="ati-rank" role="region" tabindex="0" aria-label="{label}"><table><thead><tr>{"".join(headers)}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'
    )
