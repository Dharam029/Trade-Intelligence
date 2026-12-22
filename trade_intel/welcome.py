"""Welcome visitors before starting any live data requests."""

from pathlib import Path

import streamlit as st

from trade_intel.constants import LOGO_IMAGE_PATH
from trade_intel.language import LANGUAGES, tr

STYLE = Path(__file__).with_suffix(".css").read_text(encoding="utf-8-sig")


def enter():
    st.session_state.welcome_seen = True
    st.session_state.language = st.session_state.get("intro_language", LANGUAGES[0])


def welcome():
    if st.session_state.get("welcome_seen"):
        return

    @st.dialog("Asia Trade Intelligence", width=1000, on_dismiss=enter)
    def intro():
        st.session_state.language = st.segmented_control(
            "Language / 语言 / 語言",
            LANGUAGES,
            default=LANGUAGES[0],
            required=True,
            key="intro_language",
            label_visibility="collapsed",
            width="stretch",
        )
        heading = tr("Explore trade across Asia", "探索亚洲贸易", "探索亞洲貿易")
        tagline = tr(
            "Follow trade between India, China and ASEAN, from annual trends to individual products.",
            "了解印度、中国和东盟的贸易商品、主要供应方及历年变化。",
            "瞭解印度、中國和東協的貿易商品、主要供應方及歷年變化。",
        )
        with st.container(key="ati_banner", gap=None):
            st.html(f"""<style>{STYLE}</style><div class="ati-intro">
            <small>UN COMTRADE &nbsp; / &nbsp; USD</small>
            <strong>{heading}</strong><span>{tagline}</span></div>""")
            if LOGO_IMAGE_PATH.exists():
                st.image(str(LOGO_IMAGE_PATH), width=116, alt="Asia Trade Intelligence")
        steps = [
            (
                tr("Choose a trade pair", "选择贸易双方", "選擇貿易雙方"),
                tr(
                    "Select a reporter and partner. Compare exports, imports and trade balances by year or month.",
                    "选择报告方和贸易伙伴，按年或按月查看出口、进口和贸易差额。",
                    "選擇申報方和貿易夥伴，按年或按月查看出口、進口和貿易差額。",
                ),
            ),
            (
                tr("Compare markets", "比较市场", "比較市場"),
                tr(
                    "Try the saved tea example in Market Opportunity Finder. Compare India’s share in China and Singapore.",
                    "在市场机会查找器中打开茶叶示例，比较印度在中国和新加坡的市场份额。",
                    "在市場機會搜尋器中開啟茶葉範例，比較印度在中國和新加坡的市場佔比。",
                ),
            ),
            (
                tr("Check the figures", "核对数据", "核對資料"),
                tr(
                    "Review coverage, compare both sides in Mirror check and export the figures as a CSV.",
                    "查看已公布的月份，使用镜像核对比较双方的报告，然后导出 CSV。",
                    "查看已公布的月份，使用鏡像核對比較雙方的報告，然後匯出 CSV。",
                ),
            ),
        ]
        tip = tr(
            "After changing filters, give UN Comtrade a few seconds to respond. Longer date ranges can take a minute or more.",
            "更改筛选条件后，请稍候几秒，等待联合国商品贸易统计数据库返回数据。时间跨度较大的查询可能需要一分钟或更久。",
            "變更篩選條件後，請稍候幾秒，等待聯合國商品貿易統計資料庫回傳資料。時間跨度較大的查詢可能需要一分鐘或更久。",
        )
        cards = "".join(
            f"<section><i>0{i}</i><b>{title}</b>{detail}</section>"
            for i, (title, detail) in enumerate(steps, 1)
        )
        st.html(f'<div class="ati-how">{cards}</div><div class="ati-wait">{tip}</div>')
        if st.button(
            tr("Enter dashboard", "进入仪表板", "進入儀表板"),
            key="welcome_enter",
            type="primary",
            width="stretch",
            icon=":material/arrow_forward:",
        ):
            enter()
            st.rerun()

    intro()
    st.stop()
