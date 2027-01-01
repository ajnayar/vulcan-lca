/**
 * Geographic Impact Choropleth World Map (SVG) for VU.LCA.N.
 * Renders simplified Natural Earth country silhouettes keyed by ISO-2 code
 * (US, CA, MX, BR, CL, AR, GB, FR, DE, NO, SE, CH, PL, IT, ES, RU, CN, IN, JP, KR, AU, ZA, CD, NG, EG)
 * plus a Global/RoW badge for non-country-specific impacts.
 */

import { fmtNum, showTooltip, hideTooltip } from "./charts.js";

// Simplified equirectangular world country outlines in 800x400 projection space
const COUNTRIES = [
  { code: "CA", name: "Canada", d: "M82,58 L138,44 L212,50 L240,80 L236,108 L194,116 L106,112 L84,92 Z" },
  { code: "US", name: "United States", d: "M96,112 L206,114 L224,126 L212,158 L184,166 L158,164 L132,162 L102,148 Z M52,66 L80,68 L78,86 L54,84 Z" },
  { code: "MX", name: "Mexico", d: "M112,152 L144,164 L154,188 L138,194 L120,178 Z" },
  { code: "BR", name: "Brazil", d: "M212,212 L262,218 L280,248 L260,294 L236,304 L214,274 L204,242 Z" },
  { code: "CL", name: "Chile", d: "M196,268 L207,270 L204,352 L195,350 Z" },
  { code: "AR", name: "Argentina", d: "M207,282 L236,288 L226,348 L206,352 Z" },
  { code: "GB", name: "United Kingdom", d: "M370,84 L383,84 L385,104 L371,106 Z" },
  { code: "FR", name: "France", d: "M374,109 L398,109 L401,132 L378,133 Z" },
  { code: "ES", name: "Spain", d: "M364,132 L390,132 L388,150 L364,148 Z" },
  { code: "DE", name: "Germany", d: "M398,97 L418,97 L420,122 L399,122 Z" },
  { code: "CH", name: "Switzerland", d: "M400,122 L412,122 L412,130 L400,130 Z" },
  { code: "IT", name: "Italy", d: "M406,130 L421,132 L428,154 L417,156 L406,140 Z" },
  { code: "PL", name: "Poland", d: "M418,96 L440,96 L440,116 L418,116 Z" },
  { code: "NO", name: "Norway", d: "M398,52 L416,46 L418,86 L400,90 Z" },
  { code: "SE", name: "Sweden", d: "M416,52 L431,56 L428,92 L416,90 Z" },
  { code: "RU", name: "Russia", d: "M444,44 L665,46 L702,78 L674,108 L546,112 L446,104 Z" },
  { code: "EG", name: "Egypt", d: "M448,168 L472,168 L472,192 L448,192 Z" },
  { code: "NG", name: "Nigeria", d: "M400,208 L422,208 L422,228 L400,228 Z" },
  { code: "CD", name: "DR Congo", d: "M424,228 L458,228 L460,264 L424,264 Z" },
  { code: "ZA", name: "South Africa", d: "M426,294 L466,294 L458,328 L430,326 Z" },
  { code: "IN", name: "India", d: "M548,158 L588,162 L582,216 L562,228 L548,196 Z" },
  { code: "CN", name: "China", d: "M572,112 L658,114 L666,162 L636,184 L586,178 L568,144 Z" },
  { code: "JP", name: "Japan", d: "M682,126 L700,122 L704,154 L686,158 Z" },
  { code: "KR", name: "South Korea", d: "M666,134 L676,134 L676,152 L666,152 Z" },
  { code: "AU", name: "Australia", d: "M628,266 L706,262 L722,310 L692,336 L632,324 Z" },
];

function heatColor(ratio) {
  // Viridis-inspired light-to-deep scientific blue/teal/amber ramp
  if (ratio <= 0) return "var(--bg-subtle)";
  if (ratio < 0.15) return "#cde8f6";
  if (ratio < 0.35) return "#7ec4e6";
  if (ratio < 0.55) return "#2f95ca";
  if (ratio < 0.78) return "#0b5c96";
  return "#00205b";
}

export function renderWorldMap(container, geoContributions, unit, categoryName) {
  const byLoc = {};
  for (const g of geoContributions || []) {
    const baseCode = (g.location || "GLO").split("-")[0].toUpperCase();
    byLoc[baseCode] = (byLoc[baseCode] || 0) + g.impact;
  }

  const maxAbs = Math.max(...Object.entries(byLoc).filter(([k]) => k !== "GLO" && k !== "ROW").map(([, v]) => Math.abs(v)), 1e-12);
  const gloVal = (byLoc["GLO"] || 0) + (byLoc["ROW"] || 0);

  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 800 390");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Geographic impact map for ${categoryName}`);

  // Subtle ocean backdrop & graticule
  const bg = document.createElementNS(ns, "rect");
  bg.setAttribute("width", "800");
  bg.setAttribute("height", "390");
  bg.setAttribute("rx", "6");
  bg.setAttribute("fill", "var(--bg-app)");
  svg.appendChild(bg);

  for (const y of [100, 195, 290]) {
    const line = document.createElementNS(ns, "line");
    line.setAttribute("x1", "0");
    line.setAttribute("x2", "800");
    line.setAttribute("y1", String(y));
    line.setAttribute("y2", String(y));
    line.setAttribute("stroke", "var(--border)");
    line.setAttribute("stroke-dasharray", "3 4");
    line.setAttribute("stroke-width", "0.7");
    svg.appendChild(line);
  }

  for (const c of COUNTRIES) {
    const val = byLoc[c.code] || 0;
    const ratio = val !== 0 ? Math.abs(val) / maxAbs : 0;
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", c.d);
    path.setAttribute("fill", val < 0 ? "#009e73" : heatColor(ratio));
    path.setAttribute("stroke", "var(--border-strong)");
    path.setAttribute("stroke-width", val !== 0 ? "1.2" : "0.7");
    path.style.cursor = "pointer";
    path.addEventListener("mousemove", (e) => {
      showTooltip(
        e,
        `<strong>${c.name} (${c.code})</strong><br/>${categoryName}: ${fmtNum(val)} ${unit}`
      );
    });
    path.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(path);
  }

  // Colorbar Legend
  const legendG = document.createElementNS(ns, "g");
  legendG.setAttribute("transform", "translate(20, 344)");
  const stops = [0.05, 0.25, 0.45, 0.68, 0.92];
  stops.forEach((r, idx) => {
    const rect = document.createElementNS(ns, "rect");
    rect.setAttribute("x", String(idx * 34));
    rect.setAttribute("y", "0");
    rect.setAttribute("width", "32");
    rect.setAttribute("height", "10");
    rect.setAttribute("fill", heatColor(r));
    legendG.appendChild(rect);
  });
  const lbl = document.createElementNS(ns, "text");
  lbl.setAttribute("x", "0");
  lbl.setAttribute("y", "26");
  lbl.setAttribute("font-size", "10.5");
  lbl.setAttribute("fill", "var(--text-secondary)");
  lbl.textContent = `0 → ${fmtNum(maxAbs)} ${unit}   |   Global / RoW: ${fmtNum(gloVal)} ${unit}`;
  legendG.appendChild(lbl);
  svg.appendChild(legendG);

  container.innerHTML = "";
  container.appendChild(svg);
}
