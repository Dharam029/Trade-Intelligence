"""Apache ECharts option builders — single-hue Blueprint Blue ramp (#DBE5FF → #1D47C8)."""

from __future__ import annotations

from typing import Any

import pandas as pd

# Single-hue blueprint blue ramp matching .streamlit/config.toml
BLUE_1 = "#DBE5FF"
BLUE_2 = "#B2C7FF"
BLUE_3 = "#7C9FFF"
BLUE_4 = "#3D6EF5"
BLUE_5 = "#1D47C8"
PREVIOUS = "#CBD5E1"
INK = "#121417"
MID = "#52565E"
MUTED = "#7D828C"
LINE = "#DFDDD4"

_LIGHT_TOOLTIP = {
    "backgroundColor": "#FCFBF8",
    "borderColor": LINE,
    "borderWidth": 1,
    "textStyle": {"color": INK},
}


def build_annual_trend_spec(
    annual_df: pd.DataFrame,
    view_mode: str = "line",
) -> dict[str, Any]:
    """Single-hue blue trend comparing goods sold (Exports) vs. bought (Imports)."""
    chart_df = pd.DataFrame(
        {
            "Year": annual_df["year"].astype(int).astype(str),
            "Sold (Exports)": annual_df["exports_usd"],
            "Bought (Imports)": annual_df["imports_usd"],
        }
    )

    if view_mode == "bar":
        series = [
            {
                "type": "bar",
                "name": "Sold (Exports)",
                "encode": {"x": "Year", "y": "Sold (Exports)"},
                "itemStyle": {"color": BLUE_4},
                "barMaxWidth": 28,
            },
            {
                "type": "bar",
                "name": "Bought (Imports)",
                "encode": {"x": "Year", "y": "Bought (Imports)"},
                "itemStyle": {"color": BLUE_2},
                "barMaxWidth": 28,
            },
        ]
    else:
        series = [
            {
                "type": "line",
                "name": "Sold (Exports)",
                "smooth": 0.35,
                "symbol": "circle",
                "symbolSize": 7,
                "connectNulls": False,
                "encode": {"x": "Year", "y": "Sold (Exports)"},
                "lineStyle": {"color": BLUE_4, "width": 2.4},
                "itemStyle": {"color": BLUE_4},
                "areaStyle": {
                    "color": {
                        "type": "linear",
                        "x": 0,
                        "y": 0,
                        "x2": 0,
                        "y2": 1,
                        "colorStops": [
                            {"offset": 0, "color": "rgba(61, 110, 245, 0.18)"},
                            {"offset": 1, "color": "rgba(61, 110, 245, 0.0)"},
                        ],
                    }
                },
            },
            {
                "type": "line",
                "name": "Bought (Imports)",
                "smooth": 0.35,
                "symbol": "circle",
                "symbolSize": 5,
                "connectNulls": False,
                "encode": {"x": "Year", "y": "Bought (Imports)"},
                "lineStyle": {"color": PREVIOUS, "width": 1.8, "type": "dashed"},
                "itemStyle": {"color": "#94A3B8"},
            },
        ]

    return {
        "animation": False,
        "legend": {"top": 0, "left": 0, "textStyle": {"color": MID}},
        "tooltip": {"trigger": "axis", "valueFormatter": "compact", **_LIGHT_TOOLTIP},
        "grid": {"left": 10, "right": 14, "top": 40, "bottom": 10, "containLabel": True},
        "dataset": {"source": chart_df},
        "xAxis": {
            "type": "category",
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"color": MUTED},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": "compact", "color": MUTED},
            "splitLine": {"lineStyle": {"color": LINE}},
        },
        "series": series,
    }


def build_trade_balance_spec(annual_df: pd.DataFrame) -> dict[str, Any]:
    """Single-hue diverging bar chart: deep blue surplus vs. cool pale blue deficit."""
    balance_series = annual_df["trade_balance_usd"]
    chart_df = pd.DataFrame(
        {
            "Year": annual_df["year"].astype(int).astype(str),
            "Sold more (Surplus)": balance_series.where(balance_series >= 0),
            "Bought more (Deficit)": balance_series.where(balance_series < 0),
        }
    )

    return {
        "animation": False,
        "legend": {"top": 0, "left": 0, "textStyle": {"color": MID}},
        "tooltip": {"trigger": "axis", "valueFormatter": "compact", **_LIGHT_TOOLTIP},
        "grid": {"left": 10, "right": 14, "top": 40, "bottom": 10, "containLabel": True},
        "dataset": {"source": chart_df},
        "xAxis": {
            "type": "category",
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"color": MUTED},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": "compact", "color": MUTED},
            "splitLine": {"lineStyle": {"color": LINE}},
        },
        "series": [
            {
                "type": "bar",
                "name": "Sold more (Surplus)",
                "stack": "balance",
                "barMaxWidth": 34,
                "encode": {"x": "Year", "y": "Sold more (Surplus)"},
                "itemStyle": {"color": BLUE_5},
                "markLine": {
                    "silent": True,
                    "symbol": "none",
                    "lineStyle": {"type": "solid", "color": "#CBD5E1", "width": 1.2},
                    "label": {"show": False},
                    "data": [{"yAxis": 0}],
                },
            },
            {
                "type": "bar",
                "name": "Bought more (Deficit)",
                "stack": "balance",
                "barMaxWidth": 34,
                "encode": {"x": "Year", "y": "Bought more (Deficit)"},
                "itemStyle": {"color": BLUE_2},
            },
        ],
    }


def build_partner_breakdown_spec(breakdown_df: pd.DataFrame) -> dict[str, Any]:
    """Horizontal grouped bar chart across ASEAN-10 economies in blueprint blues."""
    ordered = breakdown_df.iloc[::-1].copy()
    chart_df = pd.DataFrame(
        {
            "Economy": ordered["economy_name"].astype(str),
            "Sold (Exports)": ordered["exports_usd"],
            "Bought (Imports)": ordered["imports_usd"],
        }
    )

    return {
        "animation": False,
        "legend": {"top": 0, "left": 0, "textStyle": {"color": MID}},
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "valueFormatter": "compact",
            **_LIGHT_TOOLTIP,
        },
        "grid": {"left": 10, "right": 20, "top": 40, "bottom": 10, "containLabel": True},
        "dataset": {"source": chart_df},
        "xAxis": {
            "type": "value",
            "axisLabel": {"formatter": "compact", "color": MUTED},
            "splitLine": {"lineStyle": {"color": LINE}},
        },
        "yAxis": {
            "type": "category",
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"color": INK},
        },
        "series": [
            {
                "type": "bar",
                "name": "Sold (Exports)",
                "encode": {"x": "Sold (Exports)", "y": "Economy"},
                "itemStyle": {"color": BLUE_4},
                "barMaxWidth": 15,
            },
            {
                "type": "bar",
                "name": "Bought (Imports)",
                "encode": {"x": "Bought (Imports)", "y": "Economy"},
                "itemStyle": {"color": BLUE_2},
                "barMaxWidth": 15,
            },
        ],
    }


def build_partner_treemap_spec(breakdown_df: pd.DataFrame) -> dict[str, Any]:
    """Single-hue blue ramp treemap visualizing ASEAN-10 concentration."""
    observed = breakdown_df.loc[
        breakdown_df["total_trade_usd"].notna() & (breakdown_df["total_trade_usd"] > 0)
    ].copy()
    ramp = [BLUE_5, BLUE_4, "#5D87FA", BLUE_3, "#96B2FF", BLUE_2, BLUE_1, "#EEF3FF"]
    nodes = [
        {
            "name": str(row["economy_name"]),
            "value": float(row["total_trade_usd"]),
            "itemStyle": {
                "color": ramp[idx % len(ramp)],
                "borderColor": "#FFFFFF",
                "borderWidth": 2.5,
                "borderRadius": 6,
            },
            "label": {
                "color": "#FFFFFF" if idx < 3 else INK,
                "fontWeight": 600,
            },
        }
        for idx, (_, row) in enumerate(observed.iterrows())
    ]

    return {
        "animation": False,
        "tooltip": {"valueFormatter": "compact", **_LIGHT_TOOLTIP},
        "series": [
            {
                "type": "treemap",
                "roam": False,
                "breadcrumb": {"show": False},
                "left": 0,
                "right": 0,
                "top": 0,
                "bottom": 0,
                "data": nodes,
            }
        ],
    }


def build_mirror_comparison_spec(
    mirror_df: pd.DataFrame,
    side_a_label: str,
    side_b_label: str,
    direction: str = "forward",
) -> dict[str, Any]:
    """Grouped bar chart comparing seller's reported exports vs. buyer's reported imports."""
    if direction == "forward":
        col_a, name_a = "a_exports_usd", f"{side_a_label} reports selling"
        col_b, name_b = "b_imports_usd", f"{side_b_label} reports buying"
    else:
        col_a, name_a = "b_exports_usd", f"{side_b_label} reports selling"
        col_b, name_b = "a_imports_usd", f"{side_a_label} reports buying"

    chart_df = pd.DataFrame(
        {
            "Year": mirror_df["year"].astype(int).astype(str),
            name_a: mirror_df[col_a],
            name_b: mirror_df[col_b],
        }
    )

    return {
        "animation": False,
        "legend": {"top": 0, "left": 0, "textStyle": {"color": MID}},
        "tooltip": {"trigger": "axis", "valueFormatter": "compact", **_LIGHT_TOOLTIP},
        "grid": {"left": 10, "right": 14, "top": 40, "bottom": 10, "containLabel": True},
        "dataset": {"source": chart_df},
        "xAxis": {
            "type": "category",
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"color": MUTED},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {"formatter": "compact", "color": MUTED},
            "splitLine": {"lineStyle": {"color": LINE}},
        },
        "series": [
            {
                "type": "bar",
                "name": name_a,
                "encode": {"x": "Year", "y": name_a},
                "itemStyle": {"color": BLUE_5},
                "barMaxWidth": 32,
            },
            {
                "type": "bar",
                "name": name_b,
                "encode": {"x": "Year", "y": name_b},
                "itemStyle": {"color": BLUE_2},
                "barMaxWidth": 32,
            },
        ],
    }
