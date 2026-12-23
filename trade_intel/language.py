"""Local user-facing translations. Data keys and ISO/HS codes stay stable."""

import streamlit as st

LANGUAGES = ("English", "简体中文", "繁體中文")


def tr(en, simplified, traditional):
    return (en, simplified, traditional)[
        LANGUAGES.index(st.session_state.get("language", "English"))
    ]


WORDS = {
    "Asia Trade Intelligence": ("亚洲贸易情报", "亞洲貿易情報"),
    "Overview": ("概览", "概覽"),
    "Explorer": ("数据探索", "數據探索"),
    "ASEAN partners": ("东盟伙伴", "東協夥伴"),
    "Mirror check": ("镜像核对", "鏡像核對"),
    "Market Opportunity Finder": ("市场机会分析", "市場機會分析"),
    "Methodology": ("研究方法", "研究方法"),
    "Who is reporting?": ("报告经济体", "報告經濟體"),
    "Trading with": ("贸易伙伴", "貿易夥伴"),
    "Frequency": ("统计频率", "統計頻率"),
    "Annual": ("年度", "年度"),
    "Monthly": ("月度", "月度"),
    "Year": ("年份", "年份"),
    "Years": ("年份范围", "年份範圍"),
    "Through month": ("截至月份", "截至月份"),
    "YTD": ("年初至今", "年初至今"),
    "Data source": ("数据来源", "資料來源"),
    "Connection mode": ("连接方式", "連線方式"),
    "Refresh cached data": ("刷新数据", "重新整理資料"),
    "Live (public preview)": ("实时（公开预览）", "即時（公開預覽）"),
    "Live (subscription key)": ("实时（订阅密钥）", "即時（訂閱金鑰）"),
    "Offline demo (synthetic)": ("离线演示（模拟）", "離線示範（模擬）"),
    "India": ("印度", "印度"),
    "China": ("中国", "中國"),
    "Singapore": ("新加坡", "新加坡"),
    "ASEAN-10": ("东盟十国", "東協十國"),
    "ASEAN-11": ("东盟十一国", "東協十一國"),
    "Viet Nam": ("越南", "越南"),
    "Malaysia": ("马来西亚", "馬來西亞"),
    "Philippines": ("菲律宾", "菲律賓"),
    "Myanmar": ("缅甸", "緬甸"),
    "Timor-Leste": ("东帝汶", "東帝汶"),
    "Cambodia": ("柬埔寨", "柬埔寨"),
    "Thailand": ("泰国", "泰國"),
    "Brunei Darussalam": ("文莱", "汶萊"),
    "Lao PDR": ("老挝", "寮國"),
    "Indonesia": ("印度尼西亚", "印尼"),
    "Sri Lanka": ("斯里兰卡", "斯里蘭卡"),
    "Kenya": ("肯尼亚", "肯亞"),
    "Morocco": ("摩洛哥", "摩洛哥"),
    "Poland": ("波兰", "波蘭"),
    "United Kingdom": ("英国", "英國"),
    "United Arab Emirates": ("阿联酋", "阿聯酋"),
    "Burundi": ("布隆迪", "蒲隆地"),
    "Complete": ("完整", "完整"),
    "Partial coverage": ("部分覆盖", "部分涵蓋"),
    "No data": ("无数据", "無資料"),
    "Exports": ("出口额", "出口額"),
    "Imports": ("进口额", "進口額"),
    "Trade balance": ("贸易差额", "貿易差額"),
    "Exports and imports": ("进出口额", "進出口額"),
    "Monthly total": ("月度合计", "月度合計"),
    "Total": ("合计", "合計"),
    "Balance": ("差额", "差額"),
    "Unknown": ("未知", "未知"),
    "Combined bilateral trade trend": ("双边贸易走势", "雙邊貿易走勢"),
    "Sold (Exports)": ("出口", "出口"),
    "Bought (Imports)": ("进口", "進口"),
    "Comparison year": ("比较年份", "比較年份"),
    "Flow direction": ("贸易方向", "貿易方向"),
    "Replay": ("重播", "重播"),
    "speed": ("速度", "速度"),
    "Guide": ("指南", "指南"),
    "Goods sold": ("出口商品", "出口商品"),
    "Goods bought": ("进口商品", "進口商品"),
    "Trade mix": ("贸易结构", "貿易結構"),
    "Surplus": ("顺差", "順差"),
    "Deficit": ("逆差", "逆差"),
    "Browse trade corridors": ("浏览贸易路线", "瀏覽貿易路線"),
    "Interactive annual chart": ("年度交互图表", "年度互動圖表"),
    "Year-by-year numbers": ("年度数据", "年度資料"),
    "Download observations (CSV)": ("下载数据 (CSV)", "下載資料 (CSV)"),
    "Download metadata (JSON)": ("下载元数据 (JSON)", "下載詮釋資料 (JSON)"),
}


def t(text):
    return tr(text, *WORDS.get(text, (text, text)))


def localize_panel(value):
    if isinstance(value, dict):
        return {k: localize_panel(v) for k, v in value.items()}
    if isinstance(value, list):
        return [localize_panel(v) for v in value]
    if isinstance(value, str):
        for separator in (" \xb7 ", " \u2192 ", " to ", ": "):
            if separator in value and value not in WORDS:
                return separator.join(
                    localize_panel(part) for part in value.split(separator)
                )
        return t(value)
    return value


WORDS.update(
    {
        "Line": ("折线", "折線"),
        "Bars": ("柱状", "柱狀"),
        "Bilateral trade explorer": ("双边贸易分析", "雙邊貿易分析"),
        "Data completeness": ("数据完整度", "資料完整度"),
        "Peak combined year": ("贸易总额最高年份", "貿易總額最高年份"),
        "Average annual gap": ("年均差额", "年均差額"),
        "Latest exports": ("最新出口额", "最新出口額"),
        "Range completeness": ("期间完整度", "期間完整度"),
        "Concentration (HHI)": ("集中度 (HHI)", "集中度 (HHI)"),
        "Share breakdown": ("份额明细", "佔比明細"),
        "Top 3 share": ("前三名占比", "前三名佔比"),
        "Countries reporting": ("已报告国家", "已申報國家"),
        "Seller report vs. buyer mirror report": (
            "出口方与进口方申报对比",
            "出口方與進口方申報對比",
        ),
        "Why they differ": ("差异原因", "差異原因"),
        "Matched years": ("可比年份", "可比年份"),
        "Methodology & data pipeline": ("研究方法与数据处理", "研究方法與資料處理"),
        "Active data pipeline stages": ("数据处理步骤", "資料處理步驟"),
        "Commodity scope": ("商品范围", "商品範圍"),
        "India area code": ("印度地区代码", "印度地區代碼"),
        "Historical bloc": ("历史成员组", "歷史成員組"),
        "Valuation basis": ("计价依据", "計價依據"),
        "Export data & research brief": ("导出数据与研究简报", "匯出資料與研究簡報"),
        "Mirror gap table": ("镜像差额表", "鏡像差額表"),
        "Side-by-side comparison bars": ("并列对比图", "並列比較圖"),
        "Which countries reported each year?": (
            "各年有哪些国家提交了数据？",
            "各年有哪些國家提交了資料？",
        ),
        "Current query context": ("当前查询", "目前查詢"),
        "Indicator formulas": ("指标公式", "指標公式"),
        "Missing data & mirror-statistics rules": (
            "数据缺失与镜像统计规则",
            "資料缺失與鏡像統計規則",
        ),
        "Latest reporter release": ("最新报告期", "最新申報期"),
        "reporters listed": ("个报告方已公布", "個申報方已公布"),
        "Availability checked": ("最近检查", "最近檢查"),
        "Economy": ("经济体", "經濟體"),
        "Published": ("已发布", "已發布"),
        "Not listed": ("未列出", "未列出"),
        "Latest release period": ("最新报告期", "最新申報期"),
        "Publication calendar · India, China and all 11 ASEAN economies": (
            "发布日历 · 印度、中国及东盟十一国",
            "發布日曆 · 印度、中國及東協十一國",
        ),
        "Synthetic annual example · No live observations or publication checks.": (
            "年度模拟示例，未查询实时数据。",
            "年度模擬範例，未查詢即時資料。",
        ),
        "Monthly merchandise trade in current USD. Missing months remain gaps.": (
            "月度货物贸易，以现价美元计。缺失月份留空。",
            "月度貨物貿易，以現價美元計。缺失月份留空。",
        ),
    }
)

WORDS.update({
    "Supply Chain Intelligence":("供应链分析","供應鏈分析"),
    "Rep. of Korea":("韩国","韓國"),
    "Other Asia, nes":("亚洲其他未列明地区","亞洲其他未列明地區"),
    "Japan":("日本","日本"),
    "Mexico":("墨西哥","墨西哥"),
})
WORDS.update({"Release date":("发布日期","發布日期"),"Download CSV":("下载 CSV","下載 CSV")})

WORDS.update({"Market Entry & Landed Cost":("市场准入与到岸成本","市場准入與到岸成本")})
