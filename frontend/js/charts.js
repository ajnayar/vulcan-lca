/**
 * VU.LCA.N Scientific SVG Charting & Publication Export Engine.
 * Colorblind-safe Okabe-Ito palette, crisp tabular typography, interactive tooltips,
 * and native SVG + 2x high-DPI PNG export.
 */

export const PALETTE = [
  "#0072B2", // scientific blue
  "#E69F00", // amber
  "#009E73", // emerald teal
  "#CC79A7", // muted magenta
  "#D55E00", // vermilion
  "#56B4E9", // sky cyan
  "#00205B", // deep navy
  "#6B7C93", // slate
];

export const STAGE_COLORS = {
  "A1-A3": "#0072B2",
  "A4-A5": "#E69F00",
  "B1-B7": "#CC79A7",
  "C1-C4": "#D55E00",
  "D": "#009E73",
  "UNASSIGNED": "#7B8CA0",
};

const NS = "http://www.w3.org/2000/svg";

export function fmtNum(v) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  const n = Number(v);
  if (n === 0) return "0";
  const a = Math.abs(n);
  if (a >= 1e5 || a < 1e-2) return n.toExponential(2);
  if (a >= 100) return n.toFixed(1);
  if (a >= 1) return n.toFixed(2);
  return n.toPrecision(3);
}

export function showTooltip(ev, html) {
  const tip = document.getElementById("chart-tooltip");
  if (!tip) return;
  tip.innerHTML = html;
  tip.classList.remove("hidden");
  const x = Math.min(window.innerWidth - 290, ev.clientX + 14);
  const y = Math.min(window.innerHeight - 100, ev.clientY + 14);
  tip.style.left = `${x}px`;
  tip.style.top = `${y}px`;
}

export function hideTooltip() {
  const tip = document.getElementById("chart-tooltip");
  if (tip) tip.classList.add("hidden");
}

function el(tag, attrs = {}, text = null) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    node.setAttribute(k, String(v));
  }
  if (text !== null) node.textContent = String(text);
  return node;
}

function makeSvg(w, h) {
  const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, xmlns: NS });
  svg.style.fontFamily = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
  return svg;
}

function truncate(s, max = 26) {
  const str = String(s || "");
  return str.length > max ? str.slice(0, max - 1) + "…" : str;
}

// ---------------------------------------------------------------------------
// Publication Export Helpers (SVG & 2x High-DPI PNG)
// ---------------------------------------------------------------------------
function serializeStandaloneSvg(svgEl) {
  const clone = svgEl.cloneNode(true);
  const cs = getComputedStyle(document.documentElement);
  const vars = ["--bg-app", "--bg-surface", "--bg-subtle", "--border", "--border-strong", "--text-primary", "--text-secondary", "--text-muted", "--accent", "--accent-cyan", "--positive", "--danger"];
  let raw = new XMLSerializer().serializeToString(clone);
  for (const v of vars) {
    const val = cs.getPropertyValue(v).trim() || "#333";
    raw = raw.replaceAll(`var(${v})`, val);
  }
  // Ensure clean background for standalone file
  const bg = cs.getPropertyValue("--bg-surface").trim() || "#ffffff";
  raw = raw.replace("<svg ", `<svg style="background:${bg}" `);
  return raw;
}

export function exportChartSVG(containerId, filename = "vulcan-chart.svg") {
  const svgEl = document.querySelector(`#${containerId} svg`);
  if (!svgEl) return;
  const raw = serializeStandaloneSvg(svgEl);
  const blob = new Blob([raw], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function exportChartPNG(containerId, filename = "vulcan-chart.png") {
  const svgEl = document.querySelector(`#${containerId} svg`);
  if (!svgEl) return;
  const raw = serializeStandaloneSvg(svgEl);
  const vb = (svgEl.getAttribute("viewBox") || "0 0 700 360").split(/\s+/).map(Number);
  const w = (vb[2] || 700) * 2;
  const h = (vb[3] || 360) * 2;
  const img = new Image();
  const blob = new Blob([raw], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  img.onload = () => {
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    const bg = getComputedStyle(document.documentElement).getPropertyValue("--bg-surface").trim() || "#ffffff";
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);
    const a = document.createElement("a");
    a.href = canvas.toDataURL("image/png");
    a.download = filename;
    a.click();
  };
  img.src = url;
}

// ---------------------------------------------------------------------------
// 1. Normalization & Weighted Single Score Bars + Multi-Category Radar
// ---------------------------------------------------------------------------
export function renderNormOrWeighted(container, categories, mode, singleScoreUnit) {
  if (mode === "radar") {
    return renderRadarChart(container, categories);
  }
  const isWeighted = mode === "weighted";
  const rows = categories
    .map((c) => ({
      label: c.short_name || c.name,
      full: c.name,
      val: isWeighted ? c.weighted : (c.normalized ?? c.characterized),
      unit: isWeighted ? singleScoreUnit : (c.normalized !== null ? "person-yr eq" : c.unit),
      raw: c.characterized,
      rawUnit: c.unit,
    }))
    .filter((r) => r.val !== null && r.val !== undefined);

  if (!rows.length) {
    container.innerHTML = `<div class="empty-state">Selected LCIA method does not define ${isWeighted ? "weighting" : "normalization"} factors. Switch to EF 3.1, ReCiPe 2016, BEES+, Swiss UBP, Environmental Prices, or EPS 2020d.</div>`;
    return;
  }

  const W = 640;
  const barH = 22;
  const gap = 8;
  const padL = 148;
  const padR = 76;
  const padT = 18;
  const H = Math.max(260, padT + rows.length * (barH + gap) + 24);
  const svg = makeSvg(W, H);

  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.val)), 1e-12);
  const chartW = W - padL - padR;

  rows.forEach((r, idx) => {
    const y = padT + idx * (barH + gap);
    const ratio = Math.abs(r.val) / maxAbs;
    const bw = Math.max(2, ratio * chartW);

    svg.appendChild(el("text", { x: padL - 8, y: y + barH * 0.72, "text-anchor": "end", "font-size": 11, fill: "var(--text-secondary)" }, truncate(r.label, 21)));
    svg.appendChild(el("rect", { x: padL, y, width: chartW, height: barH, rx: 3, fill: "var(--bg-subtle)" }));

    const bar = el("rect", {
      x: padL,
      y,
      width: bw,
      height: barH,
      rx: 3,
      fill: r.val < 0 ? "#009E73" : PALETTE[idx % PALETTE.length],
    });
    bar.style.cursor = "pointer";
    bar.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${r.full}</strong><br/>${isWeighted ? "Weighted" : "Normalized"}: ${fmtNum(r.val)} ${r.unit}<br/>Characterized: ${fmtNum(r.raw)} ${r.rawUnit}`));
    bar.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(bar);

    svg.appendChild(el("text", { x: padL + bw + 6, y: y + barH * 0.72, "font-size": 10.5, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, fmtNum(r.val)));
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

export function renderRadarChart(container, categories) {
  const usable = categories.filter((c) => (c.normalized ?? c.characterized) !== null).slice(0, 12);
  if (usable.length < 3) {
    container.innerHTML = `<div class="empty-state">Radar chart requires at least 3 impact categories. Select a multi-issue method such as EF 3.1, ReCiPe 2016, or TRACI 2.2.</div>`;
    return;
  }
  const vals = usable.map((c) => Math.abs(c.normalized !== null ? c.normalized : c.characterized));
  const maxV = Math.max(...vals, 1e-12);

  const W = 540, H = 370, cx = 270, cy = 185, R = 128;
  const svg = makeSvg(W, H);
  const n = usable.length;

  // Concentric rings
  for (const frac of [0.25, 0.5, 0.75, 1.0]) {
    const pts = [];
    for (let i = 0; i < n; i++) {
      const a = (Math.PI * 2 * i) / n - Math.PI / 2;
      pts.push(`${(cx + Math.cos(a) * R * frac).toFixed(1)},${(cy + Math.sin(a) * R * frac).toFixed(1)}`);
    }
    svg.appendChild(el("polygon", { points: pts.join(" "), fill: "none", stroke: "var(--border)", "stroke-width": frac === 1 ? 1.2 : 0.8 }));
  }

  // Axes & labels
  const dataPts = [];
  for (let i = 0; i < n; i++) {
    const a = (Math.PI * 2 * i) / n - Math.PI / 2;
    const ax = cx + Math.cos(a) * R;
    const ay = cy + Math.sin(a) * R;
    svg.appendChild(el("line", { x1: cx, y1: cy, x2: ax, y2: ay, stroke: "var(--border)", "stroke-width": 0.8 }));

    const lx = cx + Math.cos(a) * (R + 22);
    const ly = cy + Math.sin(a) * (R + 18);
    const anchor = Math.cos(a) > 0.2 ? "start" : Math.cos(a) < -0.2 ? "end" : "middle";
    svg.appendChild(el("text", { x: lx, y: ly, "text-anchor": anchor, "font-size": 10.5, fill: "var(--text-secondary)" }, truncate(usable[i].short_name || usable[i].name, 16)));

    const rFrac = vals[i] / maxV;
    dataPts.push([cx + Math.cos(a) * R * rFrac, cy + Math.sin(a) * R * rFrac]);
  }

  svg.appendChild(el("polygon", {
    points: dataPts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" "),
    fill: "rgba(0, 114, 178, 0.22)",
    stroke: "#0072B2",
    "stroke-width": 2,
  }));

  dataPts.forEach(([x, y], i) => {
    const dot = el("circle", { cx: x, cy: y, r: 4, fill: "#00205B", stroke: "#fff", "stroke-width": 1.2 });
    dot.style.cursor = "pointer";
    dot.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${usable[i].name}</strong><br/>Normalized: ${fmtNum(usable[i].normalized)}<br/>Characterized: ${fmtNum(usable[i].characterized)} ${usable[i].unit}`));
    dot.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(dot);
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 2. Interactive Sankey / Process Network Diagram
// ---------------------------------------------------------------------------
export function renderSankey(container, sankey, unit, onNodeClick) {
  const nodes = sankey?.nodes || [];
  const links = sankey?.links || [];
  if (!nodes.length) {
    container.innerHTML = `<div class="empty-state">No processes exceed the cut-off threshold. Lower the cut-off slider to reveal upstream pathways.</div>`;
    return;
  }

  // Assign topological columns (reverse BFS from target -> left-to-right flow)
  const targetNode = nodes.find((n) => n.is_target) || nodes[0];
  const revAdj = {};
  for (const l of links) {
    (revAdj[l.target] = revAdj[l.target] || []).push(l.source);
  }
  const distFromRight = { [targetNode.id]: 0 };
  const q = [targetNode.id];
  while (q.length) {
    const cur = q.shift();
    for (const prev of revAdj[cur] || []) {
      const nd = distFromRight[cur] + 1;
      if (distFromRight[prev] === undefined || nd > distFromRight[prev]) {
        if (nd <= 5) {
          distFromRight[prev] = nd;
          q.push(prev);
        }
      }
    }
  }
  const maxD = Math.max(...Object.values(distFromRight), 1);
  const cols = {};
  for (const n of nodes) {
    const d = distFromRight[n.id] ?? maxD;
    const col = maxD - d;
    (cols[col] = cols[col] || []).push(n);
  }

  const colKeys = Object.keys(cols).map(Number).sort((a, b) => a - b);
  const W = Math.max(920, colKeys.length * 230);
  const maxInCol = Math.max(...colKeys.map((c) => cols[c].length), 1);
  const H = Math.max(380, maxInCol * 84 + 60);
  const svg = makeSvg(W, H);

  const nodeW = 162;
  const maxImp = Math.max(...nodes.map((n) => Math.abs(n.cumulative_impact)), 1e-12);
  const pos = {};

  colKeys.forEach((cIdx, ci) => {
    const list = cols[cIdx].sort((a, b) => Math.abs(b.cumulative_impact) - Math.abs(a.cumulative_impact));
    const x = 24 + ci * ((W - 48 - nodeW) / Math.max(1, colKeys.length - 1));
    const slotH = (H - 40) / list.length;
    list.forEach((n, rowIdx) => {
      const h = Math.max(34, Math.min(64, 34 + (Math.abs(n.cumulative_impact) / maxImp) * 30));
      const y = 20 + rowIdx * slotH + (slotH - h) / 2;
      pos[n.id] = { x, y, w: nodeW, h, node: n };
    });
  });

  // Draw ribbons first
  for (const l of links) {
    const s = pos[l.source];
    const t = pos[l.target];
    if (!s || !t) continue;
    const x1 = s.x + s.w;
    const y1 = s.y + s.h / 2;
    const x2 = t.x;
    const y2 = t.y + t.h / 2;
    const mx = (x1 + x2) / 2;
    const sw = Math.max(2, Math.min(26, (l.abs_impact / maxImp) * 24));
    const stroke = l.is_avoided ? "#009E73" : "#0072B2";
    const path = el("path", {
      d: `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`,
      fill: "none",
      stroke,
      "stroke-opacity": l.is_avoided ? 0.45 : 0.34,
      "stroke-width": sw,
      "stroke-dasharray": l.is_avoided ? "6 4" : "none",
    });
    path.style.cursor = "pointer";
    path.addEventListener("mousemove", (e) => {
      showTooltip(e, `<strong>${l.flow_name}</strong><br/>${s.node.name} → ${t.node.name}<br/>Flow: ${fmtNum(l.amount)} ${l.unit}<br/>Impact: ${fmtNum(l.impact)} ${unit} (${l.share_pct.toFixed(1)}%)`);
    });
    path.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(path);
  }

  // Draw process cards
  for (const p of Object.values(pos)) {
    const n = p.node;
    const g = el("g", { transform: `translate(${p.x}, ${p.y})` });
    g.style.cursor = "pointer";
    const accent = n.is_credit ? "#009E73" : (STAGE_COLORS[n.stage] || "#0072B2");

    g.appendChild(el("rect", {
      width: p.w, height: p.h, rx: 6,
      fill: "var(--bg-surface)", stroke: n.is_target ? "#00205B" : "var(--border-strong)", "stroke-width": n.is_target ? 2.2 : 1.1,
    }));
    g.appendChild(el("rect", { width: 5, height: p.h, rx: 2, fill: accent }));
    g.appendChild(el("text", { x: 11, y: 15, "font-size": 10.5, "font-weight": 700, fill: "var(--text-primary)" }, truncate(n.name, 22)));
    g.appendChild(el("text", { x: 11, y: 29, "font-size": 10, fill: "var(--text-secondary)", "font-family": "var(--font-mono)" }, `${fmtNum(n.cumulative_impact)} (${n.share_pct.toFixed(1)}%)`));
    if (p.h >= 44) {
      g.appendChild(el("text", { x: 11, y: 42, "font-size": 9.5, fill: "var(--text-muted)" }, `${n.stage} · ${n.location}`));
    }

    g.addEventListener("mousemove", (e) => {
      showTooltip(e, `<strong>${n.name}</strong> (${n.location})<br/>Stage: ${n.stage}<br/>Cumulative: ${fmtNum(n.cumulative_impact)} ${unit} (${n.share_pct.toFixed(1)}%)<br/>Direct: ${fmtNum(n.direct_impact)} ${unit}`);
    });
    g.addEventListener("mouseleave", hideTooltip);
    g.addEventListener("click", () => onNodeClick && onNodeClick(n.id));
    svg.appendChild(g);
  }

  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 3. EN 15804 Stage Breakdown Bar Chart (supports negative Module D credits!)
// ---------------------------------------------------------------------------
export function renderStageBreakdown(container, stageMap, unit, categoryName) {
  const order = ["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D"];
  const items = order.map((st) => ({ stage: st, value: Number(stageMap?.[st] || 0) }));
  const net = items.reduce((acc, x) => acc + x.value, 0);
  items.push({ stage: "NET TOTAL", value: net, isNet: true });

  const W = 560, H = 290, padL = 62, padR = 24, padT = 24, padB = 42;
  const svg = makeSvg(W, H);
  const maxVal = Math.max(...items.map((i) => i.value), 0, 1e-12);
  const minVal = Math.min(...items.map((i) => i.value), 0);
  const span = (maxVal - minVal) || 1;
  const chartH = H - padT - padB;
  const zeroY = padT + (maxVal / span) * chartH;

  // Baseline zero axis
  svg.appendChild(el("line", { x1: padL, y1: zeroY, x2: W - padR, y2: zeroY, stroke: "var(--border-strong)", "stroke-width": 1.2 }));

  const step = (W - padL - padR) / items.length;
  const barW = Math.min(54, step * 0.62);

  items.forEach((item, idx) => {
    const cx = padL + idx * step + step / 2;
    const x = cx - barW / 2;
    const h = (Math.abs(item.value) / span) * chartH;
    const y = item.value >= 0 ? zeroY - h : zeroY;
    const fill = item.isNet ? "#00205B" : (STAGE_COLORS[item.stage] || "#0072B2");

    const rect = el("rect", { x, y, width: barW, height: Math.max(2, h), rx: 3, fill });
    rect.style.cursor = "pointer";
    rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${item.stage}</strong><br/>${categoryName}: ${fmtNum(item.value)} ${unit}`));
    rect.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(rect);

    const lblY = item.value >= 0 ? y - 5 : y + h + 12;
    svg.appendChild(el("text", { x: cx, y: lblY, "text-anchor": "middle", "font-size": 10, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, fmtNum(item.value)));
    svg.appendChild(el("text", { x: cx, y: H - 14, "text-anchor": "middle", "font-size": 10.5, "font-weight": item.isNet ? 700 : 500, fill: "var(--text-secondary)" }, item.stage));
  });

  svg.appendChild(el("text", { x: 10, y: padT - 8, "font-size": 10, fill: "var(--text-muted)" }, unit));

  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 4. Hotspot Pareto / Substance Bars & Interactive Treemap
// ---------------------------------------------------------------------------
export function renderHotspotChart(container, mode, procContribs, substContribs, unit) {
  if (mode === "treemap") {
    return renderTreemap(container, procContribs, unit);
  }
  const src = mode === "substances"
    ? substContribs.slice(0, 10).map((s) => ({ name: `${s.name} (${s.compartment})`, value: s.impact, share: s.share_pct, color: s.impact < 0 ? "#009E73" : "#0072B2" }))
    : procContribs.slice(0, 10).map((p) => ({ name: `${p.name} [${p.location}]`, value: p.direct_impact, share: p.direct_share_pct, color: p.direct_impact < 0 ? "#009E73" : (STAGE_COLORS[p.stage] || "#0072B2") }));

  if (!src.length) {
    container.innerHTML = `<div class="empty-state">No hotspot contributions available for this category.</div>`;
    return;
  }

  const W = 580, barH = 21, gap = 7, padL = 178, padR = 76, padT = 14;
  const H = Math.max(260, padT + src.length * (barH + gap) + 22);
  const svg = makeSvg(W, H);
  const maxAbs = Math.max(...src.map((s) => Math.abs(s.value)), 1e-12);
  const chartW = W - padL - padR;

  src.forEach((item, idx) => {
    const y = padT + idx * (barH + gap);
    const bw = Math.max(2, (Math.abs(item.value) / maxAbs) * chartW);
    svg.appendChild(el("text", { x: padL - 8, y: y + 14, "text-anchor": "end", "font-size": 10.5, fill: "var(--text-secondary)" }, truncate(item.name, 26)));
    svg.appendChild(el("rect", { x: padL, y, width: chartW, height: barH, rx: 3, fill: "var(--bg-subtle)" }));
    const bar = el("rect", { x: padL, y, width: bw, height: barH, rx: 3, fill: item.color });
    bar.style.cursor = "pointer";
    bar.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${item.name}</strong><br/>Impact: ${fmtNum(item.value)} ${unit} (${item.share.toFixed(1)}%)`));
    bar.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(bar);
    svg.appendChild(el("text", { x: padL + bw + 6, y: y + 14, "font-size": 10, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, `${item.share.toFixed(1)}%`));
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

function renderTreemap(container, procContribs, unit) {
  const items = procContribs.filter((p) => Math.abs(p.direct_impact) > 1e-12).slice(0, 14);
  if (!items.length) {
    container.innerHTML = `<div class="empty-state">No positive process impacts to map.</div>`;
    return;
  }
  const W = 560, H = 290;
  const svg = makeSvg(W, H);
  const total = items.reduce((s, p) => s + Math.abs(p.direct_impact), 0) || 1;

  // Recursive binary slice-and-dice layout
  function layout(list, x, y, w, h) {
    if (!list.length) return;
    if (list.length === 1) {
      const p = list[0];
      const fill = p.direct_impact < 0 ? "#009E73" : (STAGE_COLORS[p.stage] || "#0072B2");
      const rect = el("rect", { x: x + 1, y: y + 1, width: Math.max(0, w - 2), height: Math.max(0, h - 2), rx: 4, fill, "fill-opacity": 0.86, stroke: "var(--bg-surface)", "stroke-width": 1.5 });
      rect.style.cursor = "pointer";
      rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${p.name}</strong> (${p.location})<br/>Stage: ${p.stage}<br/>Direct: ${fmtNum(p.direct_impact)} ${unit} (${p.direct_share_pct.toFixed(1)}%)`));
      rect.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(rect);
      if (w > 64 && h > 32) {
        svg.appendChild(el("text", { x: x + 7, y: y + 17, "font-size": 10.5, "font-weight": 700, fill: "#fff" }, truncate(p.name, Math.floor(w / 7))));
        svg.appendChild(el("text", { x: x + 7, y: y + 31, "font-size": 9.5, fill: "rgba(255,255,255,0.9)", "font-family": "var(--font-mono)" }, `${p.direct_share_pct.toFixed(1)}% · ${p.location}`));
      }
      return;
    }
    const sum = list.reduce((a, b) => a + Math.abs(b.direct_impact), 0);
    let acc = 0, split = 1;
    for (let i = 0; i < list.length - 1; i++) {
      acc += Math.abs(list[i].direct_impact);
      split = i + 1;
      if (acc >= sum / 2) break;
    }
    const left = list.slice(0, split);
    const right = list.slice(split);
    const frac = left.reduce((a, b) => a + Math.abs(b.direct_impact), 0) / (sum || 1);
    if (w >= h) {
      layout(left, x, y, w * frac, h);
      layout(right, x + w * frac, y, w * (1 - frac), h);
    } else {
      layout(left, x, y, w, h * frac);
      layout(right, x, y + h * frac, w, h * (1 - frac));
    }
  }

  layout(items, 0, 0, W, H);
  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 5. Comparative Multi-Category Bars & Waterfall Stage Delta
// ---------------------------------------------------------------------------
export function renderCompareBars(container, data) {
  const variants = data?.variants || [];
  const cats = (data?.categories || []).slice(0, 10);
  if (!variants.length || !cats.length) {
    container.innerHTML = `<div class="empty-state">Select 2+ variants and run comparison.</div>`;
    return;
  }

  const W = 620, H = 370, padL = 44, padR = 16, padT = 36, padB = 78;
  const svg = makeSvg(W, H);

  // Legend
  variants.forEach((v, i) => {
    const lx = padL + i * 175;
    svg.appendChild(el("rect", { x: lx, y: 8, width: 11, height: 11, rx: 2, fill: PALETTE[i % PALETTE.length] }));
    svg.appendChild(el("text", { x: lx + 16, y: 17, "font-size": 11, fill: "var(--text-primary)", "font-weight": 600 }, truncate(v.name, 22)));
  });

  const chartH = H - padT - padB;
  const groupW = (W - padL - padR) / cats.length;
  const barW = Math.max(6, Math.min(20, (groupW - 10) / variants.length));

  // Gridlines at 0, 50, 100%
  for (const pct of [0, 50, 100]) {
    const y = padT + chartH * (1 - pct / 100);
    svg.appendChild(el("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "var(--border)", "stroke-dasharray": pct ? "3 3" : "none" }));
    svg.appendChild(el("text", { x: padL - 6, y: y + 4, "text-anchor": "end", "font-size": 10, fill: "var(--text-muted)" }, `${pct}%`));
  }

  cats.forEach((c, ci) => {
    const gx = padL + ci * groupW + (groupW - barW * variants.length) / 2;
    c.relative_pct.forEach((rp, vi) => {
      const clamped = Math.max(0, Math.min(100, Math.abs(rp)));
      const bh = (clamped / 100) * chartH;
      const x = gx + vi * barW;
      const y = padT + chartH - bh;
      const rect = el("rect", { x, y, width: barW - 2, height: Math.max(2, bh), rx: 2, fill: PALETTE[vi % PALETTE.length] });
      rect.style.cursor = "pointer";
      rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${variants[vi].name}</strong><br/>${c.name}: ${fmtNum(c.values[vi])} ${c.unit} (${rp.toFixed(1)}% of max)`));
      rect.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(rect);
    });
    const lx = padL + ci * groupW + groupW / 2;
    const txt = el("text", { x: lx, y: H - padB + 14, "text-anchor": "end", "font-size": 10, fill: "var(--text-secondary)", transform: `rotate(-32 ${lx} ${H - padB + 14})` }, truncate(c.short_name || c.name, 16));
    svg.appendChild(txt);
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

export function renderWaterfall(container, deltas, unit) {
  if (!deltas || deltas.length < 2) {
    container.innerHTML = `<div class="empty-state">Select at least 2 variants to compute the stage-by-stage waterfall delta.</div>`;
    return;
  }
  const W = 580, H = 370, padL = 62, padR = 20, padT = 26, padB = 64;
  const svg = makeSvg(W, H);

  let running = 0;
  const bars = deltas.map((d) => {
    if (d.type === "start") {
      running = d.value;
      return { ...d, y0: 0, y1: d.value, fill: "#00205B" };
    }
    if (d.type === "end") {
      return { ...d, y0: 0, y1: d.value, fill: "#0072B2" };
    }
    const prev = running;
    running += d.value;
    return { ...d, y0: prev, y1: running, fill: d.value <= 0 ? "#009E73" : "#D55E00" };
  });

  const allVals = bars.flatMap((b) => [b.y0, b.y1, 0]);
  const maxV = Math.max(...allVals, 1e-12);
  const minV = Math.min(...allVals, 0);
  const span = (maxV - minV) || 1;
  const chartH = H - padT - padB;
  const toY = (v) => padT + ((maxV - v) / span) * chartH;

  svg.appendChild(el("line", { x1: padL, y1: toY(0), x2: W - padR, y2: toY(0), stroke: "var(--border-strong)", "stroke-width": 1.2 }));

  const step = (W - padL - padR) / bars.length;
  const bw = Math.min(58, step * 0.6);

  bars.forEach((b, i) => {
    const cx = padL + i * step + step / 2;
    const topY = toY(Math.max(b.y0, b.y1));
    const botY = toY(Math.min(b.y0, b.y1));
    const rect = el("rect", { x: cx - bw / 2, y: topY, width: bw, height: Math.max(2, botY - topY), rx: 3, fill: b.fill });
    rect.style.cursor = "pointer";
    rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${b.label}</strong><br/>${b.type === "delta" ? "Delta: " : "Total: "}${b.value > 0 && b.type === "delta" ? "+" : ""}${fmtNum(b.value)} ${unit}`));
    rect.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(rect);

    svg.appendChild(el("text", { x: cx, y: topY - 5, "text-anchor": "middle", "font-size": 10, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, (b.type === "delta" && b.value > 0 ? "+" : "") + fmtNum(b.value)));
    svg.appendChild(el("text", { x: cx, y: H - padB + 16, "text-anchor": "middle", "font-size": 10.5, fill: "var(--text-secondary)" }, truncate(b.label, 14)));
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 6. Parameter Sensitivity Tornado & Sweep Line Charts
// ---------------------------------------------------------------------------
export function renderTornado(container, sens) {
  const rows = sens?.tornado || [];
  if (!rows.length) {
    container.innerHTML = `<div class="empty-state">No active project parameters affect the selected product system. Try Virgin/Recycled Aluminium Can, PET Bottle, or EV Battery Pack.</div>`;
    return;
  }
  const W = 560, barH = 24, gap = 10, padL = 152, padR = 40, padT = 30;
  const H = Math.max(250, padT + rows.length * (barH + gap) + 28);
  const svg = makeSvg(W, H);

  const maxDelta = Math.max(...rows.flatMap((r) => [Math.abs(r.delta_low), Math.abs(r.delta_high)]), 1e-12);
  const chartW = W - padL - padR;
  const midX = padL + chartW / 2;

  svg.appendChild(el("line", { x1: midX, y1: padT - 8, x2: midX, y2: H - 16, stroke: "var(--text-muted)", "stroke-dasharray": "4 3" }));
  svg.appendChild(el("text", { x: midX, y: 15, "text-anchor": "middle", "font-size": 10.5, fill: "var(--text-secondary)" }, `Baseline: ${fmtNum(sens.base_impact)} ${sens.category_unit}`));

  rows.forEach((r, idx) => {
    const y = padT + idx * (barH + gap);
    svg.appendChild(el("text", { x: padL - 8, y: y + 16, "text-anchor": "end", "font-size": 11, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, truncate(r.parameter, 20)));

    for (const [delta, color, tag] of [[r.delta_low, "#0072B2", `-${sens.perturbation_pct}%`], [r.delta_high, "#D55E00", `+${sens.perturbation_pct}%`]]) {
      const w = (Math.abs(delta) / maxDelta) * (chartW / 2 - 8);
      const x = delta >= 0 ? midX : midX - w;
      const rect = el("rect", { x, y, width: Math.max(2, w), height: barH, rx: 3, fill: color, "fill-opacity": 0.85 });
      rect.style.cursor = "pointer";
      rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${r.parameter} (${tag})</strong><br/>Δ Impact: ${delta >= 0 ? "+" : ""}${fmtNum(delta)} ${sens.category_unit}<br/>Elasticity: ${r.elasticity.toFixed(2)}`));
      rect.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(rect);
    }
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

export function renderSweepCurves(container, sens) {
  const sweeps = sens?.sweeps || [];
  if (!sweeps.length) {
    container.innerHTML = `<div class="empty-state">Run sensitivity analysis to view parameter sweep curves.</div>`;
    return;
  }
  const W = 560, H = 280, padL = 62, padR = 20, padT = 34, padB = 38;
  const svg = makeSvg(W, H);

  const allX = sweeps.flatMap((s) => s.points.map((p) => p.pct_change));
  const allY = sweeps.flatMap((s) => s.points.map((p) => p.impact));
  const minX = Math.min(...allX), maxX = Math.max(...allX);
  const minY = Math.min(...allY), maxY = Math.max(...allY);
  const spanX = (maxX - minX) || 1;
  const spanY = (maxY - minY) || 1;
  const toX = (v) => padL + ((v - minX) / spanX) * (W - padL - padR);
  const toY = (v) => padT + ((maxY - v) / spanY) * (H - padT - padB);

  // Axes
  svg.appendChild(el("line", { x1: padL, y1: H - padB, x2: W - padR, y2: H - padB, stroke: "var(--border-strong)" }));
  svg.appendChild(el("line", { x1: padL, y1: padT, x2: padL, y2: H - padB, stroke: "var(--border-strong)" }));
  svg.appendChild(el("text", { x: (padL + W - padR) / 2, y: H - 8, "text-anchor": "middle", "font-size": 10.5, fill: "var(--text-muted)" }, "Parameter Perturbation (% from baseline)"));

  sweeps.forEach((sw, idx) => {
    const col = PALETTE[idx % PALETTE.length];
    svg.appendChild(el("rect", { x: padL + idx * 126, y: 8, width: 10, height: 10, rx: 2, fill: col }));
    svg.appendChild(el("text", { x: padL + idx * 126 + 14, y: 16, "font-size": 10, fill: "var(--text-primary)", "font-family": "var(--font-mono)" }, truncate(sw.parameter, 14)));

    const d = sw.points.map((p, i) => `${i === 0 ? "M" : "L"}${toX(p.pct_change).toFixed(1)},${toY(p.impact).toFixed(1)}`).join(" ");
    svg.appendChild(el("path", { d, fill: "none", stroke: col, "stroke-width": 2.2 }));
    sw.points.forEach((p) => {
      const c = el("circle", { cx: toX(p.pct_change), cy: toY(p.impact), r: 3.2, fill: col });
      c.style.cursor = "pointer";
      c.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${sw.parameter} = ${p.param_value} ${sw.unit}</strong> (${p.pct_change >= 0 ? "+" : ""}${p.pct_change}%)<br/>Impact: ${fmtNum(p.impact)} ${sens.category_unit}`));
      c.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(c);
    });
  });

  container.innerHTML = "";
  container.appendChild(svg);
}

// ---------------------------------------------------------------------------
// 7. Monte Carlo Histogram & A-vs-B Discernibility / Box-Whisker Plot
// ---------------------------------------------------------------------------
export function renderMCHistogram(container, catStat) {
  if (!catStat || !catStat.histogram?.length) {
    container.innerHTML = `<div class="empty-state">Run Monte Carlo simulation to view probability distribution &amp; 90% confidence intervals.</div>`;
    return;
  }
  const bins = catStat.histogram;
  const W = 560, H = 290, padL = 48, padR = 20, padT = 30, padB = 42;
  const svg = makeSvg(W, H);
  const maxC = Math.max(...bins.map((b) => b.count), 1);
  const chartW = W - padL - padR;
  const chartH = H - padT - padB;
  const bw = chartW / bins.length;
  const span = (catStat.max - catStat.min) || 1;
  const toX = (v) => padL + ((v - catStat.min) / span) * chartW;

  // Highlight P5..P95 band
  const x5 = toX(catStat.p5), x95 = toX(catStat.p95);
  svg.appendChild(el("rect", { x: x5, y: padT, width: Math.max(2, x95 - x5), height: chartH, fill: "rgba(0, 114, 178, 0.09)" }));

  bins.forEach((b, i) => {
    const bh = (b.count / maxC) * chartH;
    const rect = el("rect", {
      x: padL + i * bw + 1, y: padT + chartH - bh, width: Math.max(2, bw - 2), height: bh, rx: 2,
      fill: "#0072B2", "fill-opacity": 0.78,
    });
    rect.style.cursor = "pointer";
    rect.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${fmtNum(b.min)} – ${fmtNum(b.max)} ${catStat.unit}</strong><br/>Frequency: ${b.count} draws`));
    rect.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(rect);
  });

  // Reference vertical lines: P5, Mean, P95
  for (const [val, lbl, col] of [[catStat.p5, "P5", "#009E73"], [catStat.mean, "Mean", "#D55E00"], [catStat.p95, "P95", "#009E73"]]) {
    const x = toX(val);
    svg.appendChild(el("line", { x1: x, y1: padT, x2: x, y2: padT + chartH, stroke: col, "stroke-width": 1.6, "stroke-dasharray": lbl === "Mean" ? "none" : "4 3" }));
    svg.appendChild(el("text", { x, y: padT - 7, "text-anchor": "middle", "font-size": 10, "font-weight": 700, fill: col }, `${lbl}: ${fmtNum(val)}`));
  }

  svg.appendChild(el("text", { x: padL, y: H - 10, "font-size": 10.5, fill: "var(--text-secondary)" }, `CV: ${catStat.cv_pct.toFixed(1)}% · Median: ${fmtNum(catStat.median)} ${catStat.unit}`));
  container.innerHTML = "";
  container.appendChild(svg);
}

export function renderMCDiscernibility(container, mcData) {
  const cats = (mcData?.categories || []).slice(0, 10);
  if (!cats.length) {
    container.innerHTML = `<div class="empty-state">Run Monte Carlo simulation to see statistical discernibility or uncertainty ranges.</div>`;
    return;
  }
  const hasCompare = Boolean(mcData.compare_process_id && cats[0].compare);

  const W = 560, barH = 21, gap = 8, padL = 152, padR = 54, padT = 26;
  const H = Math.max(260, padT + cats.length * (barH + gap) + 24);
  const svg = makeSvg(W, H);
  const chartW = W - padL - padR;

  if (hasCompare) {
    svg.appendChild(el("text", { x: padL, y: 14, "font-size": 11, "font-weight": 600, fill: "var(--text-secondary)" }, `P(${truncate(mcData.target_process_name, 22)} < ${truncate(mcData.compare_process_name, 22)})`));
    svg.appendChild(el("line", { x1: padL + chartW / 2, y1: padT - 4, x2: padL + chartW / 2, y2: H - 12, stroke: "var(--border-strong)", "stroke-dasharray": "4 3" }));

    cats.forEach((c, idx) => {
      const y = padT + idx * (barH + gap);
      const p = c.compare.a_beats_b_pct;
      svg.appendChild(el("text", { x: padL - 8, y: y + 14, "text-anchor": "end", "font-size": 10.5, fill: "var(--text-secondary)" }, truncate(c.short_name || c.name, 20)));
      svg.appendChild(el("rect", { x: padL, y, width: chartW, height: barH, rx: 3, fill: "var(--bg-subtle)" }));
      const bar = el("rect", { x: padL, y, width: (p / 100) * chartW, height: barH, rx: 3, fill: p >= 50 ? "#009E73" : "#D55E00" });
      bar.style.cursor = "pointer";
      bar.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${c.name}</strong><br/>A beats B in <strong>${p.toFixed(1)}%</strong> of paired draws<br/>A mean: ${fmtNum(c.mean)} vs B mean: ${fmtNum(c.compare.mean)} ${c.unit}`));
      bar.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(bar);
      svg.appendChild(el("text", { x: padL + chartW + 6, y: y + 14, "font-size": 10.5, "font-family": "var(--font-mono)", fill: "var(--text-primary)" }, `${p.toFixed(0)}%`));
    });
  } else {
    // Box-and-whisker normalized to each category's mean = 100%
    svg.appendChild(el("text", { x: padL, y: 14, "font-size": 11, "font-weight": 600, fill: "var(--text-secondary)" }, "Relative Uncertainty Spread (P5–P95 Whisker & P25–P75 Box, Mean = 100%)"));
    const midX = padL + chartW / 2;
    svg.appendChild(el("line", { x1: midX, y1: padT - 4, x2: midX, y2: H - 12, stroke: "var(--border-strong)", "stroke-dasharray": "3 3" }));

    cats.forEach((c, idx) => {
      const y = padT + idx * (barH + gap);
      const m = Math.abs(c.mean) || 1;
      const toX = (v) => Math.max(padL, Math.min(padL + chartW, padL + ((v / m) / 2.0) * chartW));
      svg.appendChild(el("text", { x: padL - 8, y: y + 14, "text-anchor": "end", "font-size": 10.5, fill: "var(--text-secondary)" }, truncate(c.short_name || c.name, 20)));
      svg.appendChild(el("line", { x1: toX(c.p5), y1: y + barH / 2, x2: toX(c.p95), y2: y + barH / 2, stroke: "#0072B2", "stroke-width": 2 }));
      const box = el("rect", { x: toX(c.p25), y: y + 3, width: Math.max(4, toX(c.p75) - toX(c.p25)), height: barH - 6, rx: 2, fill: "#0072B2", "fill-opacity": 0.45, stroke: "#00205B" });
      box.style.cursor = "pointer";
      box.addEventListener("mousemove", (e) => showTooltip(e, `<strong>${c.name}</strong><br/>P5: ${fmtNum(c.p5)} | Median: ${fmtNum(c.median)} | P95: ${fmtNum(c.p95)} ${c.unit}<br/>CV: ${c.cv_pct.toFixed(1)}%`));
      box.addEventListener("mouseleave", hideTooltip);
      svg.appendChild(box);
      svg.appendChild(el("text", { x: padL + chartW + 6, y: y + 14, "font-size": 10, "font-family": "var(--font-mono)", fill: "var(--text-secondary)" }, `±${c.cv_pct.toFixed(0)}%`));
    });
  }

  container.innerHTML = "";
  container.appendChild(svg);
}
