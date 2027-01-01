/**
 * Interactive GaBi-style Process Plan Flowsheet Canvas for VU.LCA.N.
 * Supports pan, zoom, node drag-and-drop (persisting layout to SQLite),
 * stage-colored cards, avoided-burden dashed edges, and port-to-port wiring
 * to create live technosphere exchanges between processes.
 */

import { STAGE_COLORS, fmtNum } from "./charts.js";

const NS = "http://www.w3.org/2000/svg";

function el(tag, attrs = {}, text = null) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== null) node.textContent = String(text);
  return node;
}

function truncate(s, max = 26) {
  const str = String(s || "");
  return str.length > max ? str.slice(0, max - 1) + "…" : str;
}

export class FlowsheetCanvas {
  constructor(container, callbacks) {
    this.container = container;
    this.cb = callbacks; // { onSelectProcess, onLayoutSave, onConnectNodes }
    this.processes = [];
    this.selectedId = null;
    this.showBackground = false;
    this.wiringSourceId = null;

    this.panX = 20;
    this.panY = 20;
    this.scale = 0.78;
    this.draggingNode = null;
    this.panning = false;
    this.dragStart = { x: 0, y: 0 };

    this._initDom();
  }

  _initDom() {
    this.container.innerHTML = "";
    this.svg = el("svg", { width: "100%", height: "100%", xmlns: NS });
    this.svg.style.display = "block";

    // Arrowhead markers
    const defs = el("defs");
    const mkArrow = (id, fill) => {
      const m = el("marker", { id, viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" });
      m.appendChild(el("path", { d: "M 0 1 L 10 5 L 0 9 z", fill }));
      return m;
    };
    defs.appendChild(mkArrow("arrow-tech", "#4a6580"));
    defs.appendChild(mkArrow("arrow-avoid", "#009E73"));
    this.svg.appendChild(defs);

    this.viewport = el("g");
    this.edgesLayer = el("g");
    this.nodesLayer = el("g");
    this.viewport.appendChild(this.edgesLayer);
    this.viewport.appendChild(this.nodesLayer);
    this.svg.appendChild(this.viewport);
    this.container.appendChild(this.svg);

    // Wiring hint overlay
    this.hintBanner = document.createElement("div");
    this.hintBanner.style.cssText = "position:absolute;bottom:10px;left:12px;font-size:11px;padding:4px 9px;border-radius:4px;background:var(--bg-surface);border:1px solid var(--border);color:var(--text-secondary);pointer-events:none;";
    this.hintBanner.textContent = "Scroll to zoom · Drag background to pan · Drag nodes to arrange · Click right port → left port to link";
    this.container.appendChild(this.hintBanner);

    // Pan & Zoom events
    this.svg.addEventListener("mousedown", (e) => {
      if (e.target === this.svg) {
        this.panning = true;
        this.dragStart = { x: e.clientX - this.panX, y: e.clientY - this.panY };
        this.wiringSourceId = null;
        this._updateHint();
      }
    });

    window.addEventListener("mousemove", (e) => {
      if (this.panning) {
        this.panX = e.clientX - this.dragStart.x;
        this.panY = e.clientY - this.dragStart.y;
        this._applyTransform();
      } else if (this.draggingNode) {
        const rect = this.svg.getBoundingClientRect();
        const wx = (e.clientX - rect.left - this.panX) / this.scale - this.draggingNode.offsetX;
        const wy = (e.clientY - rect.top - this.panY) / this.scale - this.draggingNode.offsetY;
        this.draggingNode.proc.canvas_x = Math.round(wx);
        this.draggingNode.proc.canvas_y = Math.round(wy);
        this.render();
      }
    });

    window.addEventListener("mouseup", () => {
      if (this.draggingNode) {
        const p = this.draggingNode.proc;
        this.draggingNode = null;
        if (!p.is_readonly && this.cb.onLayoutSave) {
          this.cb.onLayoutSave(p.id, p.canvas_x, p.canvas_y);
        }
      }
      this.panning = false;
    });

    this.svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.09 : 0.92;
      this.scale = Math.max(0.32, Math.min(1.8, this.scale * factor));
      this._applyTransform();
    }, { passive: false });
  }

  _applyTransform() {
    this.viewport.setAttribute("transform", `translate(${this.panX}, ${this.panY}) scale(${this.scale})`);
  }

  _updateHint() {
    if (this.wiringSourceId) {
      const src = this.processes.find((p) => p.id === this.wiringSourceId);
      this.hintBanner.textContent = `Linking from "${src?.name || this.wiringSourceId}" — click any target process's left input port (○) to create an exchange (click canvas to cancel)`;
      this.hintBanner.style.color = "var(--accent)";
    } else {
      this.hintBanner.textContent = "Scroll to zoom · Drag background to pan · Drag nodes to arrange · Click right port (●) → left port (○) to link";
      this.hintBanner.style.color = "var(--text-secondary)";
    }
  }

  setData(processes, selectedId, showBackground = false) {
    this.processes = processes || [];
    this.selectedId = selectedId;
    this.showBackground = showBackground;
    this.render();
  }

  fitView() {
    const visible = this._visibleProcesses();
    if (!visible.length) return;
    const minX = Math.min(...visible.map((p) => p.canvas_x || 0));
    const minY = Math.min(...visible.map((p) => p.canvas_y || 0));
    const maxX = Math.max(...visible.map((p) => (p.canvas_x || 0) + 230));
    const maxY = Math.max(...visible.map((p) => (p.canvas_y || 0) + 92));
    const rect = this.container.getBoundingClientRect();
    const cw = Math.max(300, rect.width || 720);
    const ch = Math.max(260, rect.height || 540);
    const sx = (cw - 50) / Math.max(200, maxX - minX);
    const sy = (ch - 60) / Math.max(150, maxY - minY);
    this.scale = Math.max(0.38, Math.min(1.05, Math.min(sx, sy)));
    this.panX = 25 - minX * this.scale;
    this.panY = 25 - minY * this.scale;
    this._applyTransform();
  }

  _visibleProcesses() {
    const list = this.showBackground
      ? this.processes
      : this.processes.filter((p) => !p.is_readonly);
    // Assign tidy grid coordinates for background processes that share default (100,100)
    let bgIdx = 0;
    return list.map((p) => {
      if (p.is_readonly && p.canvas_x === 100 && p.canvas_y === 100) {
        const clone = { ...p, canvas_x: -260 - Math.floor(bgIdx / 7) * 260, canvas_y: 40 + (bgIdx % 7) * 110 };
        bgIdx++;
        return clone;
      }
      return p;
    });
  }

  render() {
    this.edgesLayer.innerHTML = "";
    this.nodesLayer.innerHTML = "";
    const visible = this._visibleProcesses();
    const byId = Object.fromEntries(visible.map((p) => [p.id, p]));
    const NW = 216, NH = 74;

    // 1. Draw technosphere links
    for (const consumer of visible) {
      for (const ex of consumer.exchanges || []) {
        if (ex.flow_type === "ELEMENTARY" || ex.is_reference) continue;
        const prov = ex.default_provider_id ? byId[ex.default_provider_id] : null;
        if (!prov) continue;
        const x1 = prov.canvas_x + NW;
        const y1 = prov.canvas_y + NH / 2;
        const x2 = consumer.canvas_x;
        const y2 = consumer.canvas_y + NH / 2;
        const dx = Math.max(45, Math.abs(x2 - x1) * 0.45);
        const path = el("path", {
          d: `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`,
          fill: "none",
          stroke: ex.is_avoided ? "#009E73" : "#627d98",
          "stroke-width": ex.is_avoided ? 2 : 1.7,
          "stroke-dasharray": ex.is_avoided ? "5 4" : "none",
          "marker-end": ex.is_avoided ? "url(#arrow-avoid)" : "url(#arrow-tech)",
        });
        this.edgesLayer.appendChild(path);

        const lx = (x1 + x2) / 2;
        const ly = (y1 + y2) / 2 - 5;
        this.edgesLayer.appendChild(el("text", {
          x: lx, y: ly, "text-anchor": "middle", "font-size": 9.5,
          fill: ex.is_avoided ? "#009E73" : "var(--text-muted)",
          "font-family": "var(--font-mono)",
        }, `${ex.is_avoided ? "−" : ""}${fmtNum(ex.amount)} ${ex.unit}`));
      }
    }

    // 2. Draw process nodes
    for (const p of visible) {
      const g = el("g", { transform: `translate(${p.canvas_x}, ${p.canvas_y})` });
      const isSel = p.id === this.selectedId;
      const stageColor = STAGE_COLORS[p.stage] || "#0072B2";

      const rect = el("rect", {
        width: NW, height: NH, rx: 7,
        fill: p.is_readonly ? "var(--bg-subtle)" : "var(--bg-surface)",
        stroke: isSel ? "var(--accent)" : (this.wiringSourceId === p.id ? "#009E73" : "var(--border-strong)"),
        "stroke-width": isSel ? 2.4 : 1.2,
      });
      rect.style.cursor = "pointer";
      g.appendChild(rect);

      // Left stage stripe
      g.appendChild(el("rect", { x: 0, y: 0, width: 6, height: NH, rx: 3, fill: stageColor }));

      // Title, location/stage, exchange summary
      g.appendChild(el("text", { x: 14, y: 20, "font-size": 11.5, "font-weight": 700, fill: "var(--text-primary)" }, truncate(p.name, 26)));
      g.appendChild(el("text", { x: 14, y: 38, "font-size": 10, fill: "var(--text-secondary)" }, `${p.stage} · ${p.location}${p.is_readonly ? " · Reference Lib" : ""}`));
      const refEx = (p.exchanges || []).find((e) => e.is_reference);
      const refTxt = refEx ? `Ref: ${fmtNum(refEx.amount)} ${refEx.unit} (${(p.exchanges || []).length} exch.)` : `${(p.exchanges || []).length} exchanges`;
      g.appendChild(el("text", { x: 14, y: 56, "font-size": 9.8, fill: "var(--text-muted)", "font-family": "var(--font-mono)" }, truncate(refTxt, 30)));

      // Input Port (left)
      const inPort = el("circle", { cx: 0, cy: NH / 2, r: 6, fill: "var(--bg-surface)", stroke: "#0072B2", "stroke-width": 2 });
      inPort.style.cursor = "crosshair";
      inPort.addEventListener("click", (e) => {
        e.stopPropagation();
        if (this.wiringSourceId && this.wiringSourceId !== p.id) {
          if (this.cb.onConnectNodes) this.cb.onConnectNodes(this.wiringSourceId, p.id);
          this.wiringSourceId = null;
          this._updateHint();
          this.render();
        }
      });
      g.appendChild(inPort);

      // Output Port (right)
      const outPort = el("circle", { cx: NW, cy: NH / 2, r: 6, fill: this.wiringSourceId === p.id ? "#009E73" : "#0072B2", stroke: "var(--bg-surface)", "stroke-width": 1.8 });
      outPort.style.cursor = "crosshair";
      outPort.addEventListener("click", (e) => {
        e.stopPropagation();
        this.wiringSourceId = this.wiringSourceId === p.id ? null : p.id;
        this._updateHint();
        this.render();
      });
      g.appendChild(outPort);

      // Drag & Select handlers
      g.addEventListener("mousedown", (e) => {
        if (e.target === inPort || e.target === outPort) return;
        e.stopPropagation();
        this.selectedId = p.id;
        if (this.cb.onSelectProcess) this.cb.onSelectProcess(p.id);
        const rectBox = this.svg.getBoundingClientRect();
        const wx = (e.clientX - rectBox.left - this.panX) / this.scale;
        const wy = (e.clientY - rectBox.top - this.panY) / this.scale;
        this.draggingNode = { proc: p, offsetX: wx - p.canvas_x, offsetY: wy - p.canvas_y };
      });

      this.nodesLayer.appendChild(g);
    }

    this._applyTransform();
  }
}
