"""Viewport-driven blueprint charts and page reveals for Streamlit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit as st

from trade_intel.language import localize_panel, t

_BLUEPRINT_CSS = """
:host {
  display: block;
  width: 100%;
  font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --paper: #f4f2ec;
  --card: #fcfbf8;
  --ink: #121417;
  --mid: #52565e;
  --muted: #7d828c;
  --line: #dfddd4;
  --plot: #2e6fff;
  --positive: #16834a;
  --positive-soft: #e6f5ec;
  --well: #eceae3;
  --previous: #c7c4ba;
  --blue-1: #dbe5ff;
  --blue-2: #b2c7ff;
  --blue-3: #7c9fff;
  --blue-4: #3d6ef5;
  --blue-5: #1d47c8;
  color: var(--ink);
  -webkit-font-smoothing: antialiased;
}

* { box-sizing: border-box; }

.bp-shell {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 6px 2px 4px;
}

.bp-topbar {
  position: relative;
  min-height: 44px;
  padding: 4px 2px;
}

.bp-heading {
  margin: 0;
  font-size: 21px;
  font-weight: 600;
  letter-spacing: -0.022em;
  color: var(--ink);
}

.bp-sub {
  margin: 2px 0 0;
  font-size: 13px;
  color: var(--mid);
}

.bp-actions {
  display: flex;
  flex-wrap: wrap;
  max-width: 100%;
  min-width: 0;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.bp-pill {
  display: inline-flex;
  align-items: center;
  height: 30px;
  padding: 0 11px;
  border-radius: 9999px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--mid);
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 10.5px;
  letter-spacing: 0.03em;
  white-space: nowrap;
}

.bp-speed {
  display: inline-flex;
  align-items: center;
  height: 30px;
  padding: 0 10px;
  border-radius: 9999px;
  border: 1px solid var(--line);
  background: var(--card);
  color: var(--mid);
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 11px;
  cursor: pointer;
  transition: background 140ms ease, color 140ms ease, border-color 140ms ease;
}
.bp-speed:hover { border-color: var(--plot); color: var(--plot); }
.bp-speed.is-slow {
  background: var(--blue-1);
  border-color: var(--blue-3);
  color: var(--blue-5);
}

.bp-replay {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 13px 0 11px;
  border-radius: 9999px;
  border: none;
  background: var(--ink);
  color: var(--paper);
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 140ms ease, opacity 140ms ease;
}
.bp-replay:hover { opacity: 0.88; }
.bp-replay:active { transform: scale(0.96); }

.bp-panel {
  position: relative;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 22px 24px;
  box-shadow: 0 1px 2px rgb(18 20 23 / 0.03), 0 6px 20px -10px rgb(18 20 23 / 0.08);
  overflow: visible;
}

.bp-content {
  position: relative;
  z-index: 1;
}

.bp-panel[data-bp-state="pending"] .bp-content,
.bp-topbar[data-bp-state="pending"] .bp-content {
  opacity: 0;
}
.bp-panel[data-bp-state="pending"] {
  border-style: dashed;
  border-color: rgba(46, 111, 255, 0.28);
}

.bp-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
  z-index: 3;
}


.bp-counting,
.bp-metric-value.bp-counting,
.bp-tile-value.bp-counting,
.bp-funnel-num.bp-counting,
.bp-share-val.bp-counting {
  display: inline-grid;
  justify-items: start;
  font-variant-numeric: tabular-nums;
}
.bp-counting::before, .bp-counting > span { grid-area: 1 / 1; white-space: nowrap; }
.bp-counting::before { content: attr(data-count); visibility: hidden; }
.bp-hero-metric-wrap .bp-metric-value.bp-counting,
.bp-hero-metric-wrap .bp-counting { justify-items: end; }
.bp-panel:is([data-bp-state="drafting"],[data-bp-state="paused"]) .bp-content :is(div,span,li):not(.bp-dot):not(.bp-sq):not(.bp-vertex):not(.bp-info-dot) {
  -webkit-text-stroke: calc(var(--sketch) * 0.65px) #2e6fff;
  -webkit-text-fill-color: color-mix(in srgb, currentColor, transparent calc(var(--sketch) * 100%));
}
[data-plot-bar], .bp-funnel-ramp { transform-origin: left bottom; }
.bp-stack-seg { transform-origin: left center; }
.bp-panel:is([data-bp-state="drafting"],[data-bp-state="paused"]) [data-plot-bar] {
  outline: 1px solid rgb(46 111 255 / var(--sketch));
  outline-offset: -1px;
}
.bp-panel { container-type: inline-size; }
@container (max-width: 475px) {
  .bp-x-labels:has(span:nth-child(8)) span:not(:first-child):not(:last-child):not(:nth-child(4n)) { visibility:hidden; }
  .bp-x-labels:has(span:nth-child(8)) span:nth-last-child(2) { visibility:hidden; }
}
@container (max-width: 320px) {
  .bp-col-labels span { font-size: 9px; min-width: 0; }
  .bp-x-labels span:nth-child(even):not(:last-child) { visibility: hidden; }
}
.bp-hatch {
  background-image: repeating-linear-gradient(
    135deg,
    rgb(255 255 255 / 0.36) 0 1.5px,
    transparent 1.5px 6px
  );
}

.bp-hero-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.bp-title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  font-weight: 600;
  color: var(--ink);
}

.bp-info-dot {
  display: inline-grid;
  place-items: center;
  width: 15px;
  height: 15px;
  border-radius: 9999px;
  border: 1.4px solid var(--muted);
  color: var(--muted);
  font-size: 9px;
  font-weight: 700;
  line-height: 1;
}

.bp-legend {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 6px;
  font-size: 12.5px;
  color: var(--mid);
  flex-wrap: wrap;
}

.bp-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.bp-dot {
  width: 8px;
  height: 8px;
  border-radius: 9999px;
  display: inline-block;
}

.bp-hero-metric-wrap { text-align: right; }

.bp-metric-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.bp-hero-metric-wrap .bp-metric-row { justify-content: flex-end; }

.bp-metric-value {
  font-size: 30px;
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.028em;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  display: inline-block;
}

.bp-tile-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
  display: inline-block;
}

.bp-chip {
  display: inline-flex;
  align-items: center;
  border-radius: 6px;
  padding: 2px 7px;
  font-size: 12px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  background: var(--positive-soft);
  color: var(--positive);
}
.bp-chip-muted { background: var(--well); color: var(--mid); }
.bp-chip-blue { background: var(--blue-1); color: var(--blue-5); }

.bp-prev {
  margin-top: 4px;
  font-size: 12.5px;
  color: var(--mid);
}

.bp-chart-wrap {
  position: relative;
  margin-left: 58px;
  width: calc(100% - 58px);
  height: 162px;
}

.bp-chart-svg {
  width: 100%;
  height: 100%;
  display: block;
  overflow: visible;
}

.bp-y-labels {
  position: absolute;
  inset: 0 auto 0 -58px;
  width: 54px;
  pointer-events: none;
  z-index: 2;
}

.bp-y-label {
  position: absolute;
  left: 0;
  transform: translateY(-50%);
  padding: 0 4px 0 0;
  background: color-mix(in srgb, var(--card) 86%, transparent);
  border-radius: 3px;
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 10px;
  line-height: 1;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.bp-vertex {
  position: absolute;
  width: 9px;
  height: 9px;
  border-radius: 9999px;
  background: var(--card);
  border: 2px solid var(--blue-4);
  transform: translate(-50%, -50%);
  pointer-events: none;
  z-index: 3;
}
.bp-vertex.is-secondary {
  width: 7px;
  height: 7px;
  border-width: 1.8px;
  border-color: #9e9b91;
}

.bp-x-labels span { position:absolute; transform:translateX(-50%); white-space:nowrap; }
.bp-x-labels span.is-first { transform:translateX(0); }
.bp-x-labels span.is-last { transform:translateX(-100%); }
.bp-x-labels {
  margin-left: 58px;
  position:relative;
  height:16px;
  margin-top: 8px;
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 11px;
  color: var(--mid);
}

.bp-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

@media (max-width: 1100px) {
  .bp-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 560px) {
  .bp-grid { grid-template-columns: 1fr; }
}

.bp-tile {
  display: flex;
  flex-direction: column;
  min-height: 242px;
}

.bp-tile-body {
  min-height: 132px;
  margin-top: auto;
  padding-top: 16px;
}

.bp-cols {
  display: flex;
  align-items: flex-end;
  gap: 6px;
  height: 92px;
}

.bp-col-well {
  flex: 1;
  height: 100%;
  background: var(--well);
  border-radius: 7px;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
}

.bp-col-fill {
  width: 100%;
  border-radius: 7px;
  background: var(--blue-2);
}
.bp-col-fill.is-peak { background: var(--blue-4); }

.bp-col-labels {
  display: flex;
  gap: 6px;
  margin-top: 6px;
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 10px;
  color: var(--mid);
  text-align: center;
}
.bp-col-labels span { flex: 1; }

.bp-stack-bar {
  display: flex;
  gap: 3px;
  height: 22px;
  width: 100%;
  margin-bottom: 12px;
}

.bp-stack-seg {
  border-radius: 5px;
  min-width: 0;
}

.bp-share-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 12px;
}

.bp-share-list li {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--ink);
}

.bp-sq {
  width: 9px;
  height: 9px;
  border-radius: 2.5px;
  flex-shrink: 0;
}

.bp-share-val {
  margin-left: auto;
  font-family: "JetBrains Mono", ui-monospace, monospace;
  color: var(--mid);
  font-variant-numeric: tabular-nums;
}

.bp-ticks {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 78px;
}

.bp-tick {
  flex: 1;
  border-radius: 3px;
  background: var(--well);
}
.bp-tick.is-on { background: var(--blue-4); }
.bp-tick.is-soft { background: var(--blue-2); }

.bp-tick-foot {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
  font-family: "JetBrains Mono", ui-monospace, monospace;
  font-size: 10px;
  color: var(--mid);
}

.bp-funnel {
  display: flex;
  align-items: flex-end;
  width: 100%;
  height: 150px;
}

.bp-funnel-stage {
  flex: 1;
  display: flex;
  flex-direction: column;
  border-left: 1px solid var(--line);
  min-width: 0;
}
.bp-funnel-stage:first-child { border-left: none; }

.bp-funnel-meta { padding: 0 8px 10px; }

.bp-funnel-label {
  font-size: 11px;
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.bp-funnel-num {
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
  margin-top: 2px;
}

.bp-funnel-bar-row {
  display: flex;
  align-items: flex-end;
  height: 102px;
}

.bp-funnel-bar {
  flex: 1;
  border-radius: 8px 8px 0 0;
}

.bp-funnel-ramp {
  width: 10px;
  height: 102px;
  flex-shrink: 0;
  display: block;
}

@media (max-width: 560px) {
  .bp-actions .bp-pill { white-space: normal; height: auto; min-height: 30px; overflow-wrap: anywhere; }
  .bp-funnel { height: auto; min-height: 150px; }
  .bp-funnel-meta { padding: 0 2px 10px; text-align: center; }
  .bp-funnel-label { white-space: normal; overflow-wrap: anywhere; }
  .bp-funnel-num { font-size: clamp(10px, 2.9vw, 14px); overflow-wrap: anywhere; }
}
@media (prefers-reduced-motion: reduce) {
  .bp-layer { display: none !important; }
  .bp-panel[data-bp-state="pending"] .bp-content,
  .bp-topbar[data-bp-state="pending"] .bp-content { opacity: 1 !important; }
  .bp-panel[data-bp-state="pending"] { border-style: solid !important; border-color: var(--line) !important; }
}
"""

_BLUEPRINT_HTML = '<div id="bp-root"></div>'


def _script(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding="utf-8-sig")


_CLOCK = _script("viewport.js")
_BLUEPRINT_JS = (
    """
export default function (component) {
  const { data, parentElement } = component;
  const root = parentElement.querySelector("#bp-root");
  if (!root || !data) return;

  const BLUE_RAMP = ["#dbe5ff", "#b2c7ff", "#7c9fff", "#3d6ef5", "#1d47c8"];
  const STACK_RAMP = ["#1d47c8", "#96b2ff", "#3d6ef5", "#dbe5ff", "#c7d6ff"];
  const SVG_NS = "http://www.w3.org/2000/svg";

  const formatAxisUsd = (val) => {
    const n = Number(val);
    if (!Number.isFinite(n)) return "";
    const sign = n < 0 ? "−" : "";
    const abs = Math.abs(n);
    if (abs >= 1e12) return `${sign}$${(abs / 1e12).toFixed(abs >= 1e13 ? 0 : 1)}T`;
    if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(abs >= 1e10 ? 0 : 1)}B`;
    if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(0)}M`;
    if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(0)}K`;
    return `${sign}$${abs.toFixed(0)}`;
  };
"""
    + _CLOCK
    + """
  const escapeHtml = (str) =>
    String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  const buildSmoothPath = (pts, closeToHeight = null) => {
    if (!pts.length) return "";
    let d = "";
    let prev = null, first = null;
    const close = () => {
      if (closeToHeight !== null && prev)
        d += ` L${prev.x.toFixed(2)} ${closeToHeight} L${first.x.toFixed(2)} ${closeToHeight} Z`;
    };
    for (const pt of pts) {
      if (!pt) {
        close();
        prev = null;
        continue;
      }
      if (!prev) {
        first = pt;
        d += (d ? " " : "") + `M${pt.x.toFixed(2)} ${pt.y.toFixed(2)}`;
      } else {
        const mid = (prev.x + pt.x) / 2;
        d += ` C${mid.toFixed(2)} ${prev.y.toFixed(2)} ${mid.toFixed(2)} ${pt.y.toFixed(2)} ${pt.x.toFixed(2)} ${pt.y.toFixed(2)}`;
      }
      prev = pt;
    }
    close();
    return d;
  };

  const computePoints = (vals, w, h, maxVal, minVal) => {
    const clean = vals.map((v) => (v === null || Number.isNaN(v) ? null : Number(v)));
    const valid = clean.filter((v) => v !== null);
    if (!valid.length) return { pts: [], flatPts: [], last: null };
    const span = maxVal - minVal || 1;
    const avg = valid.reduce((a, b) => a + b, 0) / valid.length;
    const padTop = 14;
    const padBot = 14;
    const usableH = h - padTop - padBot;
    const step = clean.length > 1 ? w / (clean.length - 1) : 0;
    const avgY = padTop + usableH * (1 - (avg - minVal) / span);

    const pts = [];
    const flatPts = [];
    let last = null;
    clean.forEach((v, i) => {
      if (v === null) {
        pts.push(null);
        flatPts.push(null);
        return;
      }
      const x = clean.length > 1 ? i * step : w / 2;
      const y = padTop + usableH * (1 - (v - minVal) / span);
      pts.push({ x, y });
      flatPts.push({ x, y: avgY });
      last = { x, y };
    });
    return { pts, flatPts, last };
  };

  const renderHeroChart = (hero, uid) => {
    if (hero.kind === "funnel") {
      const stages = hero.stages || [];
      if (!stages.length) {
        return `<div class="bp-sub" style="padding:28px 0">${escapeHtml(data.empty || "Unknown")}</div>`;
      }
      const maxV = Math.max(...stages.map((s) => Number(s.value) || 0), 1);
      const fills = ["#1d47c8", "#3d6ef5", "#5d87fa", "#7c9fff", "#96b2ff", "#b2c7ff", "#dbe5ff"];
      const barH = (v) => Math.max(0, v) / maxV * 98;
      return `<div class="bp-funnel">${stages
        .map((s, i) => {
          const next = hero.independent ? null : stages[i + 1];
          const h1 = barH(Number(s.value) || 0);
          const h2 = next ? barH(Number(next.value) || 0) : 0;
          const color = fills[i % fills.length];
          const ramp = next
            ? `<svg class="bp-funnel-ramp" viewBox="0 0 10 102" preserveAspectRatio="none" aria-hidden="true">
                <polygon points="0,${102 - h1} 10,${102 - h2} 10,102 0,102" fill="#dbe5ff" />
               </svg>`
            : "";
          return `<div class="bp-funnel-stage">
            <div class="bp-funnel-meta">
              <div class="bp-funnel-label">${escapeHtml(s.label)}</div>
              <div class="bp-funnel-num" data-count="${escapeHtml(s.display)}">${escapeHtml(s.display)}</div>
            </div>
            <div class="bp-funnel-bar-row">
              <div class="bp-funnel-bar bp-hatch" data-plot-bar data-h="${h1}px" style="height:${h1}px;background:${color}"></div>
              ${ramp}
            </div>
          </div>`;
        })
        .join("")}</div>`;
    }

    const w = 960;
    const h = 162;
    const labels = hero.labels || [];
    const primary = hero.primary || [];
    const secondary = hero.secondary || [];
    const allNums = [...primary, ...secondary].filter((v) => v !== null && !Number.isNaN(v)).map(Number);
    if (!allNums.length) {
      return `<div class="bp-sub" style="padding:28px 0">${escapeHtml(data.empty || "Unknown")}</div>`;
    }
    const maxV = Math.max(...allNums, hero.includeZero ? 0 : -Infinity);
    const minV = Math.min(...allNums, hero.includeZero ? 0 : Infinity);
    const pData = computePoints(primary, w, h, maxV, minV);
    const sData = secondary.length ? computePoints(secondary, w, h, maxV, minV) : { pts: [], flatPts: [] };
    const pRealD = buildSmoothPath(pData.pts);
    const pAreaD = buildSmoothPath(pData.pts, h);
    const sRealD = sData.pts.length ? buildSmoothPath(sData.pts) : "";
    const zeroLineY =
      minV < 0 && maxV > 0 ? 14 + (h - 28) * (1 - (0 - minV) / (maxV - minV)) : null;

    const midV = (maxV + minV) / 2;
    const yTicks = maxV === minV ? [{ y:h-14, label:formatAxisUsd(minV) }] : [
      { y: 14, label: formatAxisUsd(maxV) },
      { y: h / 2, label: formatAxisUsd(midV) },
      { y: h - 14, label: formatAxisUsd(minV) },
    ];
    const yLabelsHtml = `<div class="bp-y-labels">${yTicks
      .map(
        (tk) =>
          `<span class="bp-y-label" style="top:${(tk.y / h * 100).toFixed(2)}%">${escapeHtml(tk.label)}</span>`
      )
      .join("")}</div>`;

    const dotsHtml = [pData, sData]
      .map((series, sIdx) =>
        series.pts
          .map((pt, i) =>
            pt
              ? `<span class="bp-vertex ${sIdx ? "is-secondary" : ""}" data-series="${
                  sIdx ? "secondary" : "primary"
                }" data-index="${i}" style="left:${(pt.x / w * 100).toFixed(3)}%;top:${(
                  pt.y / h * 100
                ).toFixed(3)}%"></span>`
              : ""
          )
          .join("")
      )
      .join("");

    const svg = `<div class="bp-chart-wrap" data-chart-h="${h}">
      <svg class="bp-chart-svg" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
        <defs>
          <linearGradient id="area-${uid}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#3d6ef5" stop-opacity="0.22" />
            <stop offset="100%" stop-color="#3d6ef5" stop-opacity="0" />
          </linearGradient>
        </defs>
        ${[14, h / 2, h - 14]
          .map(
            (yy) =>
              `<line x1="0" x2="${w}" y1="${yy}" y2="${yy}" stroke="#e4e1d8" stroke-width="1" vector-effect="non-scaling-stroke" />`
          )
          .join("")}
        ${
          zeroLineY !== null
            ? `<line x1="0" x2="${w}" y1="${zeroLineY}" y2="${zeroLineY}" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="4 3" vector-effect="non-scaling-stroke" />`
            : ""
        }
        ${
          sRealD
            ? `<path data-curve="secondary" data-pts='${JSON.stringify(sData.pts)}' data-flat-pts='${JSON.stringify(sData.flatPts)}' data-real="${sRealD}" d="${sRealD}" fill="none" stroke="#b6b2a8" stroke-width="2" stroke-dasharray="5 5" vector-effect="non-scaling-stroke" />`
            : ""
        }
        ${pAreaD ? `<path data-area data-real-area="${pAreaD}" d="${pAreaD}" fill="url(#area-${uid})" />` : ""}
        ${
          pRealD
            ? `<path data-curve="primary" data-pts='${JSON.stringify(pData.pts)}' data-flat-pts='${JSON.stringify(pData.flatPts)}' data-real="${pRealD}" d="${pRealD}" fill="none" stroke="#2e6fff" stroke-width="2.5" stroke-linecap="round" vector-effect="non-scaling-stroke" />`
            : ""
        }
      </svg>
      ${yLabelsHtml}
      ${dotsHtml}
    </div>`;
    const xRow = `<div class="bp-x-labels">${labels
      .map((l, i) => {
        const isFirst = labels.length > 1 && i === 0;
        const isLast = labels.length > 1 && i === labels.length - 1;
        const cls = isFirst ? "is-first" : isLast ? "is-last" : "";
        const left = labels.length === 1 ? 50 : (100 * i) / (labels.length - 1);
        return `<span class="${cls}" style="left:${left}%">${escapeHtml(l)}</span>`;
      })
      .join("")}</div>`;
    return svg + xRow;
  };

  const renderTileBody = (tile) => {
    if (tile.kind === "bars") {
      const vals = tile.values || [];
      const labels = tile.labels || [];
      const clean = vals.map((v) => (v == null || !Number.isFinite(Number(v)) ? null : Math.max(0, Number(v))));
      const maxV = Math.max(...clean, 1);
      const peakIdx = clean.indexOf(Math.max(...clean));
      return `
        <div class="bp-cols">
          ${clean
            .map((v, i) => {
              if (v === null) return '<div class="bp-col-well" style="justify-content:center;align-items:center" title="Missing observation" aria-label="Missing observation">–</div>';
              const pct = v > 0 ? v / maxV * 100 : 0;
              return `<div class="bp-col-well" data-plot-box>
                <div class="bp-col-fill bp-hatch ${i === peakIdx && v > 0 ? "is-peak" : ""}" data-plot-bar data-h="${pct}%" style="height:${pct}%"></div>
              </div>`;
            })
            .join("")}
        </div>
        <div class="bp-col-labels">${labels.map((l) => `<span>${escapeHtml(l)}</span>`).join("")}</div>`;
    }

    if (tile.kind === "stack") {
      const segs = tile.segments || [];
      if (!segs.length) return '<div class="bp-sub">No observed shares</div>';
      return `
        <div class="bp-stack-bar">
          ${segs
            .map((s, i) => {
              const color = STACK_RAMP[i % STACK_RAMP.length] || "#dbe5ff";
              const grow = Math.max(0, Number(s.share) || 0);
              return `<span class="bp-stack-seg bp-hatch" data-plot-bar data-grow="${grow}" style="display:${grow ? "block" : "none"};flex-grow:${grow};background:${color}"></span>`;
            })
            .join("")}
        </div>
        <ul class="bp-share-list">
          ${segs
            .slice(0, 4)
            .map((s, i) => {
              const color = STACK_RAMP[i % STACK_RAMP.length] || "#dbe5ff";
              return `<li>
                <span class="bp-sq" style="background:${color}"></span>
                <span>${escapeHtml(s.label)}</span>
                <span class="bp-share-val" data-count="${escapeHtml(s.display)}">${escapeHtml(s.display)}</span>
              </li>`;
            })
            .join("")}
        </ul>`;
    }

    if (tile.kind === "ticks") {
      const items = tile.ticks || [];
      return `
        <div class="bp-ticks">
          ${items
            .map((t) => {
              const cls = t.state === "complete" ? "is-on" : t.state === "partial" ? "is-soft" : "";
              const hPct = t.state === "complete" ? 92 : t.state === "partial" ? 56 : 20;
              return `<span class="bp-tick ${cls}" data-plot-bar data-h="${hPct}%" style="height:${hPct}%"></span>`;
            })
            .join("")}
        </div>
        <div class="bp-tick-foot">
          <span>${escapeHtml(tile.footLeft || "")}</span>
          <span>${escapeHtml(tile.footRight || "")}</span>
        </div>`;
    }

    if (tile.note) {
      return `<div class="bp-sub" style="line-height:1.5">${escapeHtml(tile.note)}</div>`;
    }
    return "";
  };

  const svgEl = (tag, attrs = {}) => {
    const el = document.createElementNS(SVG_NS, tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  };

"""
    + _script("panel_motion.js")
    + """
  function mountPlot(panel) {
    const slot = panel.querySelector("[data-lazy-plot]");
    if (!slot) return;
    const index = slot.dataset.lazyPlot;
    slot.innerHTML = index === "hero" ?
      renderHeroChart(data.hero || {}, slot.id) : renderTileBody(data.tiles[Number(index)]);
    slot.removeAttribute("data-lazy-plot");
  }

  const renderAll = () => {
    const uid = Math.random().toString(36).slice(2, 8);
    const hero = data.hero || {};
    const tiles = data.tiles || [];
    const chipClass =
      hero.chipTone === "blue" ? "bp-chip bp-chip-blue" : hero.chipTone === "muted" ? "bp-chip bp-chip-muted" : "bp-chip";

    root.innerHTML = `
      <div class="bp-shell">
        <div class="bp-topbar" data-bp-state="done">
          <div class="bp-content" style="display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;flex-wrap:wrap">
            <div>
              <h2 class="bp-heading">${escapeHtml(data.title || "")}</h2>
              ${data.subtitle ? `<p class="bp-sub">${escapeHtml(data.subtitle)}</p>` : ""}
            </div>
            <div class="bp-actions">
              ${data.badge ? `<span class="bp-pill">${escapeHtml(data.badge)}</span>` : ""}
              <button type="button" class="bp-speed" id="bp-speed-btn" title="Toggle animation speed">0.7× speed</button>
              <button type="button" class="bp-replay" id="bp-replay-btn">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
                  <path d="M3 3v5h5" />
                </svg>
                ${escapeHtml(data.replayLabel || "Replay")}
              </button>
            </div>
          </div>
        </div>

        <article class="bp-panel" data-bp-state="pending">
          <div class="bp-content">
            <div class="bp-hero-head">
              <div>
                <div class="bp-title-row">
                  <span>${escapeHtml(hero.title || "")}</span>
                  <span class="bp-info-dot" title="${escapeHtml(hero.help || "")}">i</span>
                </div>
                <div class="bp-legend">
                  ${(hero.legend || [])
                    .map(
                      (item) => `<span class="bp-legend-item">
                        <span class="bp-dot" style="background:${escapeHtml(item.color || "#3d6ef5")}"></span>
                        <span>${escapeHtml(item.label)}</span>
                      </span>`
                    )
                    .join("")}
                </div>
              </div>
              <div class="bp-hero-metric-wrap">
                <div class="bp-metric-row">
                  <span class="bp-metric-value" data-count="${escapeHtml(hero.value || "")}">${escapeHtml(hero.value || "")}</span>
                  ${hero.chip ? `<span class="${chipClass}">${escapeHtml(hero.chip)}</span>` : ""}
                </div>
                ${hero.caption ? `<div class="bp-prev">${escapeHtml(hero.caption)}</div>` : ""}
              </div>
            </div>
            <div id="plot-${uid}" data-lazy-plot="hero" style="min-height:${hero.kind === "funnel" ? 150 : 186}px"></div>
          </div>
        </article>

        <div class="bp-grid">
          ${tiles
            .map((t, index) => {
              const tChip =
                t.chipTone === "blue"
                  ? "bp-chip bp-chip-blue"
                  : t.chipTone === "muted"
                  ? "bp-chip bp-chip-muted"
                  : "bp-chip";
              return `
                <article class="bp-panel bp-tile" data-bp-state="pending">
                  <div class="bp-content" style="display:flex;flex-direction:column;height:100%">
                    <div class="bp-title-row">
                      <span>${escapeHtml(t.title)}</span>
                      <span class="bp-info-dot" title="${escapeHtml(t.help || "")}">i</span>
                    </div>
                    <div class="bp-metric-row" style="margin-top:12px">
                      <span class="bp-tile-value" ${t.identifier ? "data-identifier" : ""} data-count="${escapeHtml(t.value)}">${escapeHtml(t.value)}</span>
                      ${t.chip ? `<span class="${tChip}">${escapeHtml(t.chip)}</span>` : ""}
                    </div>
                    ${t.caption ? `<div class="bp-prev">${escapeHtml(t.caption)}</div>` : ""}
                    <div class="bp-tile-body" data-lazy-plot="${index}"></div>
                  </div>
                </article>`;
            })
            .join("")}
        </div>
      </div>`;

    const replayBtn = root.querySelector("#bp-replay-btn");
    const replay = () => {
      armScrollReveal();
      root.dispatchEvent(new CustomEvent("trade-replay", {
        bubbles:true, composed:true, detail:tempo
      }));
    };
    if (replayBtn) replayBtn.onclick = replay;

    const speedBtn = root.querySelector("#bp-speed-btn");
    if (speedBtn) {
      speedBtn.textContent = (tempo === 1 ? "1\u00d7 " : "0.7\u00d7 ") + (data.speedLabel || "speed");
      speedBtn.classList.toggle("is-slow", tempo === 0.7);
      speedBtn.onclick = () => {
        tempo = tempo === 1 ? 0.7 : 1;
        speedBtn.textContent = (tempo === 1 ? "1\u00d7 " : "0.7\u00d7 ") + (data.speedLabel || "speed");
        speedBtn.classList.toggle("is-slow", tempo === 0.7);
        try { sessionStorage.setItem("trade-speed", String(tempo)); } catch {}
        motion.setSpeed(tempo);
        root.dispatchEvent(new CustomEvent("trade-speed", {
          bubbles:true, composed:true, detail:tempo
        }));
      };
    }
  };

  renderAll();
  armScrollReveal();
  return () => motion.dispose();
}
"""
)

_BLUEPRINT_COMPONENT = st.components.v2.component(
    "asia_trade_blueprint_reveal",
    html=_BLUEPRINT_HTML,
    css=_BLUEPRINT_CSS,
    js=_BLUEPRINT_JS,
)

_PAGE_SCROLL_HTML = '<div style="display:none"></div>'
_PAGE_SCROLL_JS = (
    "export default function ({parentElement}) {\n"
    + _CLOCK
    + _script("page_motion.js")
    + "}"
)

_PAGE_SCROLL_COMPONENT = st.components.v2.component(
    "asia_trade_page_scroll_blueprint",
    html=_PAGE_SCROLL_HTML,
    js=_PAGE_SCROLL_JS,
    isolate_styles=False,
)


def render_blueprint_dashboard(
    *,
    title: str,
    subtitle: str,
    badge: str,
    hero: dict[str, Any],
    tiles: list[dict[str, Any]],
    key: str,
) -> None:
    """Render the selected page’s chart and metric cards."""
    _BLUEPRINT_COMPONENT(
        data=localize_panel({
            "speedLabel":t("speed"), "replayLabel":t("Replay"), "empty":t("Unknown"),
            "title": title,
            "subtitle": subtitle,
            "badge": badge,
            "hero": hero,
            "tiles": tiles,
        }),
        key=key,
        width="stretch",
        height="content",
    )


def render_page_scroll_blueprint() -> None:
    """Attach the strict scroll-triggered blueprint observer to the active page."""
    _PAGE_SCROLL_COMPONENT(key="ati_page_scroll_bp", width="stretch", height=0)
