/**
 * VU.LCA.N Main Application Controller.
 * Orchestrates projects, layered LCI processes, 27+ LCIA methods, dual-mode flowsheet/table editing,
 * deterministic LCA, Comparative LCA, OAT Sensitivity, Async SSE Monte Carlo, multi-format imports, and exports.
 */

import {
  fmtNum,
  exportChartSVG,
  exportChartPNG,
  renderNormOrWeighted,
  renderSankey,
  renderStageBreakdown,
  renderHotspotChart,
  renderCompareBars,
  renderWaterfall,
  renderTornado,
  renderSweepCurves,
  renderMCHistogram,
  renderMCDiscernibility,
} from "./charts.js";
import { renderWorldMap } from "./worldmap.js";
import { FlowsheetCanvas } from "./flowsheet.js";
import {
  renderProcessEditor,
  renderParametersTable,
  renderProcessDirectory,
  renderLciaTable,
  renderLciInventory,
  renderSpaTable,
  renderDqiPanel,
  renderLibrariesTable,
  renderFlowMappings,
  renderMethodsCatalog,
} from "./tables.js";

const state = {
  projects: [],
  activeProjectId: null,
  libraries: [],
  flows: [],
  methods: [],
  processes: [],
  parameters: { global: [], project: [] },
  scenarios: [],
  flowMappings: [],
  selectedProcessId: null,
  targetProcessId: null,
  methodId: "ef-3.1",
  selectedCategoryId: null,
  lastCalc: null,
  lastCompare: null,
  lastSensitivity: null,
  lastMC: null,
  compareSelectedIds: [],
  canvas: null,
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: options.body instanceof FormData ? {} : { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch (_) {}
    throw new Error(msg);
  }
  return res.json();
}

function showStatus(msg, isError = false, autoHideMs = 4500) {
  const el = document.getElementById("status-banner");
  el.textContent = msg;
  el.classList.toggle("error", isError);
  el.classList.remove("hidden");
  clearTimeout(showStatus._t);
  if (autoHideMs > 0) {
    showStatus._t = setTimeout(() => el.classList.add("hidden"), autoHideMs);
  }
}

function currentCalcPayload(extra = {}) {
  const alloc = document.getElementById("allocation-select").value || null;
  return {
    project_id: state.activeProjectId,
    target_process_id: document.getElementById("target-process-select").value,
    amount: parseFloat(document.getElementById("fu-amount-input").value) || 1.0,
    method_id: document.getElementById("method-select").value,
    allocation_method: alloc,
    system_boundary: document.getElementById("boundary-select")?.value || "CRADLE_TO_CRADLE",
    include_long_term: document.getElementById("toggle-lt").checked,
    include_biogenic: document.getElementById("toggle-biogenic").checked,
    cutoff_percent: parseFloat(document.getElementById("cutoff-slider").value) || 1.0,
    selected_category_id: state.selectedCategoryId,
    ...extra,
  };
}

// ---------------------------------------------------------------------------
// Initialization & Workspace Loading
// ---------------------------------------------------------------------------
async function init() {
  bindStaticEvents();
  state.canvas = new FlowsheetCanvas(document.getElementById("flowsheet-container"), {
    onSelectProcess: (pid) => {
      state.selectedProcessId = pid;
      refreshProcessEditor();
    },
    onLayoutSave: async (pid, x, y) => {
      try {
        await api(`/api/projects/${state.activeProjectId}/processes/${pid}/layout`, {
          method: "PATCH",
          body: JSON.stringify({ canvas_x: x, canvas_y: y }),
        });
      } catch (_) {}
    },
    onConnectNodes: async (sourceId, targetId) => {
      await wireProcessesOnCanvas(sourceId, targetId);
    },
  });

  try {
    const [health, projects, libraries, flows, methods, mappings] = await Promise.all([
      api("/api/health"),
      api("/api/projects"),
      api("/api/libraries"),
      api("/api/flows"),
      api("/api/methods"),
      api("/api/flow-mappings"),
    ]);

    document.getElementById("solver-badge").textContent = `Solver: ${health.solver.backend} · ${health.methods} LCIA methods`;
    state.projects = projects;
    state.libraries = libraries;
    state.flows = flows;
    state.methods = methods;
    state.flowMappings = mappings;

    populateProjectSelect();
    populateMethodSelect();
    renderDataHub();

    if (projects.length) {
      state.activeProjectId = projects[0].id;
      document.getElementById("project-select").value = state.activeProjectId;
      await loadProjectWorkspace(state.activeProjectId);
    }
  } catch (err) {
    showStatus(`Startup error: ${err.message}`, true, 0);
  }
}

function populateProjectSelect() {
  const sel = document.getElementById("project-select");
  sel.innerHTML = state.projects.map((p) => `<option value="${p.id}">${p.name}</option>`).join("");
}

function populateMethodSelect() {
  const groups = [
    ["MULTI_ISSUE", "Multi-Issue Methods (Midpoint & Endpoint)"],
    ["SINGLE_ISSUE", "Single-Issue & Specialized Methods"],
    ["REGIONAL_SECTOR_MONETARY", "Regional, Sector-Specific & Monetary"],
    ["CUSTOM", "Custom & Imported Methods"],
  ];
  const sel = document.getElementById("method-select");
  sel.innerHTML = groups
    .map(([gKey, gLabel]) => {
      const items = state.methods.filter((m) => m.group === gKey);
      if (!items.length) return "";
      return `<optgroup label="${gLabel}">${items.map((m) => `<option value="${m.id}">${m.name} (${m.categories.length} cat.)</option>`).join("")}</optgroup>`;
    })
    .join("");
  if (state.methods.some((m) => m.id === state.methodId)) {
    sel.value = state.methodId;
  }
}

function escHtml(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function populateTargetAndCompareSelectors(preferredTargetId = null) {
  const proj = state.projects.find((p) => p.id === state.activeProjectId);
  const showBg = document.getElementById("toggle-show-bg")?.checked || false;
  const fgProcs = state.processes.filter((p) => !p.is_readonly);
  const bgProcs = state.processes.filter((p) => p.is_readonly);

  const targetSel = document.getElementById("target-process-select");
  const prevVal = preferredTargetId || targetSel.value || state.targetProcessId;

  let optsHtml = "";
  if (fgProcs.length > 0) {
    optsHtml += `
      <optgroup label="Project Product Systems &amp; Processes (${fgProcs.length})">
        ${fgProcs.map((p) => `<option value="${escHtml(p.id)}">${escHtml(p.name)} [${escHtml(p.location)}]</option>`).join("")}
      </optgroup>
    `;
  }
  if (showBg && bgProcs.length > 0) {
    optsHtml += `
      <optgroup label="Reference LCI Library (Background · ${bgProcs.length})">
        ${bgProcs.map((p) => `<option value="${escHtml(p.id)}">${escHtml(p.name)} [${escHtml(p.location)}]</option>`).join("")}
      </optgroup>
    `;
  }

  const availableIds = new Set(
    (showBg ? [...fgProcs, ...bgProcs] : fgProcs).map((p) => p.id)
  );

  if (!optsHtml) {
    targetSel.innerHTML = `<option value="">— No product systems yet (click + New Process) —</option>`;
    targetSel.value = "";
    state.targetProcessId = null;
    if (!state.processes.some((p) => p.id === state.selectedProcessId)) {
      state.selectedProcessId = null;
    }
  } else {
    targetSel.innerHTML = optsHtml;
    let chosen = null;
    if (prevVal && availableIds.has(prevVal)) {
      chosen = prevVal;
    } else if (proj?.default_process_id && availableIds.has(proj.default_process_id)) {
      chosen = proj.default_process_id;
    } else {
      chosen = fgProcs[0]?.id || (showBg ? bgProcs[0]?.id : null);
    }
    targetSel.value = chosen || "";
    state.targetProcessId = chosen || null;
    if (!state.selectedProcessId || !state.processes.some((p) => p.id === state.selectedProcessId)) {
      state.selectedProcessId = state.targetProcessId;
    }
  }

  // Update FU Amount label tooltip with active project's Functional Unit
  const fuInput = document.getElementById("fu-amount-input");
  if (fuInput && proj?.functional_unit) {
    fuInput.title = `Project Functional Unit: ${proj.functional_unit}`;
  }

  const mcCompSel = document.getElementById("mc-compare-select");
  if (mcCompSel) {
    const prevMc = mcCompSel.value;
    mcCompSel.innerHTML = `<option value="">None (Single System)</option>` + optsHtml;
    if (prevMc && availableIds.has(prevMc)) {
      mcCompSel.value = prevMc;
    } else if (availableIds.has("fg-pet-bottle") && state.targetProcessId !== "fg-pet-bottle") {
      mcCompSel.value = "fg-pet-bottle";
    }
  }
}

async function loadProjectWorkspace(projectId) {
  const proj = state.projects.find((p) => p.id === projectId);
  const [processes, parameters, scenarios] = await Promise.all([
    api(`/api/projects/${projectId}/processes`),
    api(`/api/projects/${projectId}/parameters`),
    api(`/api/projects/${projectId}/scenarios`),
  ]);

  state.processes = processes;
  state.parameters = parameters;
  state.scenarios = scenarios;
  state.targetProcessId = null;
  state.selectedProcessId = null;

  const fgProcs = processes.filter((p) => !p.is_readonly);
  populateTargetAndCompareSelectors(proj?.default_process_id || fgProcs[0]?.id || null);

  if (proj?.default_method_id && state.methods.some((m) => m.id === proj.default_method_id)) {
    state.methodId = proj.default_method_id;
    document.getElementById("method-select").value = proj.default_method_id;
  }
  const boundSel = document.getElementById("boundary-select");
  if (boundSel) {
    boundSel.value = proj?.system_boundary || "CRADLE_TO_CRADLE";
  }

  // Default comparison variants
  state.compareSelectedIds = scenarios.slice(0, 3).map((s) => s.id);
  if (!state.compareSelectedIds.length && fgProcs.length >= 2) {
    state.compareSelectedIds = fgProcs.slice(0, 2).map((p) => p.id);
  }

  refreshCanvasAndEditors();
  state.canvas.fitView();
  renderCompareVariantBar();
  if (state.targetProcessId) {
    await runCalculation();
    // Preload comparison & sensitivity so every tab is immediately populated!
    runComparison().catch(() => {});
    runSensitivityAnalysis().catch(() => {});
  } else {
    renderEmptyCalculationState(proj);
  }
}

function refreshCanvasAndEditors() {
  const showBg = document.getElementById("toggle-show-bg").checked;
  state.canvas.setData(state.processes, state.selectedProcessId, showBg);
  refreshProcessEditor();
  renderParametersTable(document.getElementById("subtab-parameters"), state.parameters, {
    onSaveParameter: async (param) => {
      await api(`/api/projects/${state.activeProjectId}/parameters`, { method: "POST", body: JSON.stringify(param) });
      state.parameters = await api(`/api/projects/${state.activeProjectId}/parameters`);
      refreshCanvasAndEditors();
      await runCalculation();
      showStatus(`Parameter "${param.name}" updated and LCA recalculated.`);
    },
    onDeleteParameter: async (paramId) => {
      await api(`/api/projects/${state.activeProjectId}/parameters/${paramId}`, { method: "DELETE" });
      state.parameters = await api(`/api/projects/${state.activeProjectId}/parameters`);
      refreshCanvasAndEditors();
    },
    onNewParameterDialog: () => openNewParameterDialog(),
  });
  renderProcessDirectory(document.getElementById("subtab-process-list"), state.processes, state.selectedProcessId, {
    onSelectProcess: (pid) => {
      state.selectedProcessId = pid;
      refreshCanvasAndEditors();
      activateSubtab("exchanges");
    },
  });
}

function refreshProcessEditor() {
  const proc = state.processes.find((p) => p.id === state.selectedProcessId) || null;
  renderProcessEditor(
    document.getElementById("subtab-exchanges"),
    document.getElementById("editor-proc-title"),
    document.getElementById("editor-proc-sub"),
    document.getElementById("editor-proc-actions"),
    proc,
    state.processes,
    state.flows,
    {
      onSaveProcess: async (draft) => {
        try {
          await api(`/api/projects/${state.activeProjectId}/processes`, { method: "POST", body: JSON.stringify(draft) });
          state.processes = await api(`/api/projects/${state.activeProjectId}/processes`);
          populateTargetAndCompareSelectors(state.targetProcessId || draft.id);
          refreshCanvasAndEditors();
          renderCompareVariantBar();
          await runCalculation();
          showStatus(`Saved "${draft.name}" and recalculated LCA.`);
        } catch (err) {
          showStatus(err.message, true);
        }
      },
      onDeleteProcess: async (pid) => {
        try {
          await api(`/api/projects/${state.activeProjectId}/processes/${pid}`, { method: "DELETE" });
          state.processes = await api(`/api/projects/${state.activeProjectId}/processes`);
          const fgProcs = state.processes.filter((p) => !p.is_readonly);
          state.selectedProcessId = fgProcs[0]?.id || null;
          populateTargetAndCompareSelectors(fgProcs[0]?.id || null);
          refreshCanvasAndEditors();
          renderCompareVariantBar();
          if (state.targetProcessId) {
            await runCalculation();
          } else {
            renderEmptyCalculationState(state.projects.find((p) => p.id === state.activeProjectId));
          }
          showStatus("Foreground process deleted.");
        } catch (err) {
          showStatus(err.message, true);
        }
      },
      onForkProcess: async (pid) => {
        try {
          const forked = await api(`/api/projects/${state.activeProjectId}/processes/${pid}/fork`, { method: "POST" });
          state.processes = await api(`/api/projects/${state.activeProjectId}/processes`);
          state.selectedProcessId = forked.id;
          populateTargetAndCompareSelectors(forked.id);
          refreshCanvasAndEditors();
          renderCompareVariantBar();
          await runCalculation();
          showStatus(`Forked "${forked.name}" into editable project foreground.`);
        } catch (err) {
          showStatus(err.message, true);
        }
      },
    }
  );
}

async function wireProcessesOnCanvas(sourceId, targetId) {
  const src = state.processes.find((p) => p.id === sourceId);
  const tgt = state.processes.find((p) => p.id === targetId);
  if (!src || !tgt) return;
  if (tgt.is_readonly) {
    showStatus("Cannot wire into a read-only Reference Library process. Fork it to Foreground first.", true);
    return;
  }
  const refEx = (src.exchanges || []).find((e) => e.is_reference) || src.exchanges?.[0];
  if (!refEx) return;
  const draft = structuredClone(tgt);
  draft.exchanges.push({
    id: "",
    process_id: tgt.id,
    flow_id: refEx.flow_id,
    flow_type: refEx.flow_type,
    direction: refEx.flow_type === "WASTE" ? "OUTPUT" : "INPUT",
    amount: 1.0,
    formula: "",
    unit: refEx.unit,
    is_reference: false,
    is_avoided: false,
    default_provider_id: src.id,
    uncertainty: { type: "LOGNORMAL", param2: 1.12, pedigree: { reliability: 2, completeness: 2, temporal: 2, geographical: 2, technological: 2 } },
    comment: `Wired on Plan canvas from ${src.name}`,
  });
  await api(`/api/projects/${state.activeProjectId}/processes`, { method: "POST", body: JSON.stringify(draft) });
  state.processes = await api(`/api/projects/${state.activeProjectId}/processes`);
  state.selectedProcessId = tgt.id;
  refreshCanvasAndEditors();
  await runCalculation();
  showStatus(`Wired "${src.name}" → "${tgt.name}" (1 ${refEx.unit}).`);
}

// ---------------------------------------------------------------------------
// Deterministic LCA Calculation & Visualization Rendering
// ---------------------------------------------------------------------------
function renderEmptyCalculationState(proj) {
  state.lastCalc = null;
  state.lastCompare = null;
  state.lastSensitivity = null;
  const pname = escHtml(proj?.name || "this project");
  const pfu = proj?.functional_unit ? ` · Functional Unit: <strong>${escHtml(proj.functional_unit)}</strong>` : "";
  const hintHtml = `<div style="padding:18px;color:var(--text-secondary);font-size:13px">No product systems defined in <strong>${pname}</strong> yet${pfu}. Go to <strong>1. Plan &amp; Process Model</strong> and click <strong>+ New Process</strong> to build your first product system.</div>`;
  document.getElementById("lcia-kpi-strip").innerHTML = `<div class="kpi-card" style="grid-column:1 / -1"><div class="kpi-label">Ready to Model</div><div class="kpi-foot" style="margin-top:6px;font-size:13px">No foreground product systems in <strong>${pname}</strong> yet${pfu}. Click <strong>+ New Process</strong> in Tab 1 to create one, then click <strong>▶ Calculate LCA</strong>.</div></div>`;
  document.getElementById("uncharacterized-panel")?.classList.add("hidden");
  for (const id of ["lcia-table-container", "chart-norm", "lci-inventory-container", "chart-sankey", "chart-stages", "chart-hotspots", "chart-worldmap", "spa-table-container", "chart-compare-bars", "chart-waterfall", "chart-tornado", "chart-sweep", "dqi-container"]) {
    const el = document.getElementById(id);
    if (el) el.innerHTML = hintHtml;
  }
  const focalSel = document.getElementById("focal-category-select");
  if (focalSel) focalSel.innerHTML = "";
  const focalBadge = document.getElementById("focal-cat-badge");
  if (focalBadge) focalBadge.textContent = "—";
}

let _calcSeq = 0;

async function runCalculation() {
  if (!state.activeProjectId) return;
  const targetId = document.getElementById("target-process-select").value;
  if (!targetId) {
    renderEmptyCalculationState(state.projects.find((p) => p.id === state.activeProjectId));
    return;
  }
  state.targetProcessId = targetId;
  const seq = ++_calcSeq;
  try {
    const res = await api("/api/calculate", { method: "POST", body: JSON.stringify(currentCalcPayload()) });
    if (seq !== _calcSeq) return;
    state.lastCalc = res;
    state.selectedCategoryId = res.meta.selected_category_id;
    renderCalculationViews(res);
  } catch (err) {
    if (seq === _calcSeq) showStatus(`Calculation failed: ${err.message}`, true);
  }
}

function renderCalculationViews(res) {
  const focalCat = res.categories.find((c) => c.category_id === res.meta.selected_category_id) || res.categories[0];

  // KPI Strip (Tab 2)
  const kpiEl = document.getElementById("lcia-kpi-strip");
  const unlinkedCnt = res.warnings?.unlinked_exchanges?.length || 0;
  const covPct = res.warnings?.flow_coverage_pct ?? 100;
  const uncharList = res.warnings?.uncharacterized_flows || [];
  kpiEl.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">${focalCat ? focalCat.name : "Primary Impact"}</div>
      <div class="kpi-value">${focalCat ? fmtNum(focalCat.characterized) : "—"}<span class="kpi-unit">${focalCat ? focalCat.unit : ""}</span></div>
      <div class="kpi-foot">${escHtml(res.meta.system_boundary_label || "Cradle-to-Cradle")} · ${res.meta.include_long_term ? "LT ON" : "no-LT"} · ${res.meta.include_biogenic ? "Biogenic ON" : "Biogenic OFF"}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Weighted Single Score</div>
      <div class="kpi-value">${res.single_score !== null ? fmtNum(res.single_score) : "N/A"}<span class="kpi-unit">${res.single_score !== null ? res.meta.single_score_unit : ""}</span></div>
      <div class="kpi-foot">${res.meta.method_name}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Impact-Weighted Pedigree DQI</div>
      <div class="kpi-value">${res.dqi.composite_score}<span class="kpi-unit">/ 5.0 (${res.dqi.rating})</span></div>
      <div class="kpi-foot">ISO 14044 5-indicator weighted score</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Coverage &amp; Linking</div>
      <div class="kpi-value">${covPct}%<span class="kpi-unit">flows characterized</span></div>
      <div class="kpi-foot">${res.process_contributions.length} active processes · ${unlinkedCnt === 0 ? "all linked ✓" : `${unlinkedCnt} unlinked`}</div>
    </div>
  `;

  // Uncharacterized Elementary Flows Diagnostic Panel
  const uncharPanel = document.getElementById("uncharacterized-panel");
  if (uncharList.length > 0) {
    uncharPanel.classList.remove("hidden");
    document.getElementById("uncharacterized-sub").textContent = `${uncharList.length} elementary flow(s) in the LCI inventory were not characterized by ${res.meta.method_name} (${covPct}% flow coverage).`;
    document.getElementById("uncharacterized-table-container").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Elementary Flow</th><th>Compartment</th><th class="num">Inventory Amount</th><th>Unit</th><th>Diagnostic Reason</th></tr></thead>
        <tbody>
          ${uncharList.slice(0, 30).map((f) => `
            <tr>
              <td><strong>${f.flow_name}</strong></td>
              <td>${f.compartment}${f.sub_compartment ? ` / ${f.sub_compartment}` : ""}</td>
              <td class="num">${fmtNum(f.amount)}</td>
              <td>${f.unit}</td>
              <td><span class="pill pill-ro">${f.reason}</span></td>
            </tr>`).join("")}
        </tbody>
      </table>
    `;
  } else {
    uncharPanel.classList.add("hidden");
  }

  // Tab 2: LCIA Table, Norm/Radar/Weighted Chart, LCI Inventory
  document.getElementById("lcia-method-desc").textContent = `${res.meta.method_name} (${res.meta.method_level}) · Click any row to focus Sankey, Stages, SPA & Map`;
  renderLciaTable(document.getElementById("lcia-table-container"), res, async (cid) => {
    state.selectedCategoryId = cid;
    await runCalculation();
  });
  const normMode = document.getElementById("norm-chart-mode").value;
  renderNormOrWeighted(document.getElementById("chart-norm"), res.categories, normMode, res.meta.single_score_unit);
  renderLciInventory(document.getElementById("lci-inventory-container"), res.lci_inventory);

  // Tab 3: Focal Category Selector, Sankey, Stages, Hotspots, World Map, SPA
  const focalSel = document.getElementById("focal-category-select");
  focalSel.innerHTML = res.categories.map((c) => `<option value="${c.category_id}">${c.name} (${c.unit})</option>`).join("");
  focalSel.value = res.meta.selected_category_id;
  document.getElementById("focal-cat-badge").textContent = `${res.meta.selected_category_name} (${res.meta.selected_category_unit})`;

  renderSankey(document.getElementById("chart-sankey"), res.sankey, res.meta.selected_category_unit, (pid) => {
    state.selectedProcessId = pid;
    refreshProcessEditor();
    activateTab("model");
  });
  renderStageBreakdown(document.getElementById("chart-stages"), res.stage_breakdown, res.meta.selected_category_unit, res.meta.selected_category_name);
  const hsMode = document.getElementById("hotspot-chart-mode").value;
  renderHotspotChart(document.getElementById("chart-hotspots"), hsMode, res.process_contributions, res.substance_contributions, res.meta.selected_category_unit);
  renderWorldMap(document.getElementById("chart-worldmap"), res.geo_contributions, res.meta.selected_category_unit, res.meta.selected_category_name);
  renderSpaTable(document.getElementById("spa-table-container"), res.spa_paths, res.meta.selected_category_unit);

  // Tab 5: DQI Matrix
  renderDqiPanel(document.getElementById("dqi-container"), res.dqi);
}

// ---------------------------------------------------------------------------
// Comparative LCA & Sensitivity
// ---------------------------------------------------------------------------
function renderCompareVariantBar() {
  const bar = document.getElementById("compare-variants-bar");
  const pool = state.scenarios.length
    ? state.scenarios
    : state.processes.filter((p) => !p.is_readonly).slice(0, 6).map((p) => ({
        id: p.id, name: p.name, target_process_id: p.id, functional_unit_amount: 1.0, parameter_overrides: {},
      }));

  bar.innerHTML = pool
    .map((v) => {
      const sel = state.compareSelectedIds.includes(v.id);
      return `<label class="variant-chip ${sel ? "selected" : ""}"><input type="checkbox" value="${v.id}" ${sel ? "checked" : ""} /><span>${v.name}</span></label>`;
    })
    .join("");

  bar.querySelectorAll("input").forEach((inp) => {
    inp.addEventListener("change", () => {
      const checked = [...bar.querySelectorAll("input:checked")].map((x) => x.value);
      state.compareSelectedIds = checked;
      renderCompareVariantBar();
    });
  });
}

async function runComparison() {
  const pool = state.scenarios.length
    ? state.scenarios
    : state.processes.filter((p) => !p.is_readonly).map((p) => ({
        id: p.id, name: p.name, target_process_id: p.id, functional_unit_amount: 1.0, functional_unit_unit: "item", parameter_overrides: {},
      }));
  const chosen = pool.filter((v) => state.compareSelectedIds.includes(v.id));
  if (chosen.length < 2) {
    showStatus("Select at least 2 variants to compare.", true);
    return;
  }
  const data = await api("/api/compare", {
    method: "POST",
    body: JSON.stringify({
      project_id: state.activeProjectId,
      method_id: document.getElementById("method-select").value,
      system_boundary: document.getElementById("boundary-select")?.value || "CRADLE_TO_CRADLE",
      include_long_term: document.getElementById("toggle-lt").checked,
      include_biogenic: document.getElementById("toggle-biogenic").checked,
      variants: chosen,
    }),
  });
  state.lastCompare = data;
  renderCompareBars(document.getElementById("chart-compare-bars"), data);
  const unit0 = data.categories?.[0]?.unit || "";
  renderWaterfall(document.getElementById("chart-waterfall"), data.waterfall_deltas, unit0);
}

async function runSensitivityAnalysis() {
  const targetId = document.getElementById("target-process-select").value;
  if (!targetId) {
    showStatus("Create at least one foreground process before running sensitivity analysis.", true);
    return;
  }
  const pct = parseFloat(document.getElementById("sens-pct-input").value) || 25;
  const data = await api("/api/sensitivity", {
    method: "POST",
    body: JSON.stringify({
      project_id: state.activeProjectId,
      target_process_id: targetId,
      amount: parseFloat(document.getElementById("fu-amount-input").value) || 1.0,
      method_id: document.getElementById("method-select").value,
      category_id: state.selectedCategoryId,
      system_boundary: document.getElementById("boundary-select")?.value || "CRADLE_TO_CRADLE",
      include_long_term: document.getElementById("toggle-lt").checked,
      include_biogenic: document.getElementById("toggle-biogenic").checked,
      perturbation_pct: pct,
      sweep_steps: 9,
    }),
  });
  state.lastSensitivity = data;
  renderTornado(document.getElementById("chart-tornado"), data);
  renderSweepCurves(document.getElementById("chart-sweep"), data);
}

// ---------------------------------------------------------------------------
// Async SSE Monte Carlo Simulation
// ---------------------------------------------------------------------------
async function runMonteCarloSSE() {
  const targetId = document.getElementById("target-process-select").value;
  if (!targetId) {
    showStatus("Create at least one foreground process before running Monte Carlo simulation.", true);
    return;
  }
  const wrap = document.getElementById("mc-progress-wrap");
  const bar = document.getElementById("mc-progress-bar");
  const lbl = document.getElementById("mc-progress-label");
  wrap.classList.remove("hidden");
  bar.style.width = "5%";
  lbl.textContent = "Submitting async Monte Carlo job…";

  const payload = {
    project_id: state.activeProjectId,
    target_process_id: targetId,
    compare_process_id: document.getElementById("mc-compare-select").value || null,
    amount: parseFloat(document.getElementById("fu-amount-input").value) || 1.0,
    compare_amount: parseFloat(document.getElementById("fu-amount-input").value) || 1.0,
    method_id: document.getElementById("method-select").value,
    system_boundary: document.getElementById("boundary-select")?.value || "CRADLE_TO_CRADLE",
    iterations: parseInt(document.getElementById("mc-iterations-input").value, 10) || 200,
    seed: 42,
    include_long_term: document.getElementById("toggle-lt").checked,
    include_biogenic: document.getElementById("toggle-biogenic").checked,
  };

  try {
    const job = await api("/api/monte-carlo?async_job=true", { method: "POST", body: JSON.stringify(payload) });
    const es = new EventSource(`/api/jobs/${job.job_id}/events`);
    es.onmessage = async (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.progress !== undefined) {
        bar.style.width = `${msg.progress}%`;
        lbl.textContent = `${msg.progress}% — ${msg.message || ""}`;
      }
      if (msg.status === "COMPLETED") {
        es.close();
        const done = await api(`/api/jobs/${job.job_id}`);
        state.lastMC = done.result;
        renderMonteCarloViews(done.result);
        showStatus(`Monte Carlo (${done.result.iterations} paired draws) completed.`);
      } else if (msg.status === "FAILED") {
        es.close();
        showStatus(`Monte Carlo failed: ${msg.message}`, true);
      }
    };
    es.onerror = async () => {
      es.close();
      // Fallback poll once in case stream closed right after completion
      const done = await api(`/api/jobs/${job.job_id}`);
      if (done.status === "COMPLETED" && done.result) {
        state.lastMC = done.result;
        renderMonteCarloViews(done.result);
      }
    };
  } catch (err) {
    showStatus(`Monte Carlo error: ${err.message}`, true);
  }
}

function renderMonteCarloViews(mc) {
  const sel = document.getElementById("mc-category-select");
  sel.innerHTML = mc.categories.map((c) => `<option value="${c.category_id}">${c.name} (${c.unit})</option>`).join("");
  const chosen = mc.categories.find((c) => c.category_id === state.selectedCategoryId) || mc.categories[0];
  if (chosen) {
    sel.value = chosen.category_id;
    renderMCHistogram(document.getElementById("chart-mc-hist"), chosen);
  }
  renderMCDiscernibility(document.getElementById("chart-mc-discern"), mc);
}

// ---------------------------------------------------------------------------
// Data Hub, Multi-Format Importers & Custom LCIA Method Authoring
// ---------------------------------------------------------------------------
function renderDataHub() {
  renderLibrariesTable(document.getElementById("libraries-container"), state.libraries);
  renderFlowMappings(document.getElementById("flow-mappings-container"), state.flowMappings, state.flows, async (updated) => {
    await api(`/api/flow-mappings/${updated.id}`, { method: "PUT", body: JSON.stringify(updated) });
    state.flowMappings = await api("/api/flow-mappings");
    renderDataHub();
    showStatus(`Flow mapping reconciled to "${updated.target_flow_id}".`);
  });
  const filter = document.getElementById("method-catalog-filter").value;
  renderMethodsCatalog(
    document.getElementById("methods-catalog-container"),
    state.methods,
    filter,
    async (mid) => {
      state.methodId = mid;
      state.selectedCategoryId = null;
      document.getElementById("method-select").value = mid;
      await runCalculation();
      activateTab("lcia");
      showStatus(`Switched active LCIA method to ${mid}.`);
    },
    async (mid) => {
      const detail = await api(`/api/methods/${mid}`);
      openMethodInspectorDialog(detail);
    }
  );
}

async function performImport(fmt, fileObj) {
  const layer = document.getElementById("import-target-layer").value;
  const wrap = document.getElementById("import-progress-wrap");
  const bar = document.getElementById("import-progress-bar");
  const lbl = document.getElementById("import-progress-label");
  wrap.classList.remove("hidden");
  bar.style.width = "8%";
  lbl.textContent = `Uploading ${fileObj.name}…`;

  const fd = new FormData();
  fd.append("file", fileObj);
  if (state.activeProjectId) fd.append("project_id", state.activeProjectId);
  if (layer === "library") {
    fd.append("library_name", document.getElementById("import-lib-name").value || `Imported ${fmt.toUpperCase()} Library`);
  }

  const job = await api(`/api/import/${fmt}?async_job=true`, { method: "POST", body: fd });
  const finishImport = async (res) => {
    bar.style.width = "100%";
    lbl.textContent = "100% — Completed";
    const box = document.getElementById("import-result-box");
    box.classList.remove("hidden");
    box.innerHTML = `<strong>Imported ${res.format} (${res.filename}):</strong> ${res.processes_imported} process(es), ${res.methods_imported || 0} LCIA method(s), ${res.auto_mapped_flows} auto-mapped flows, ${res.unmapped_flows} unmapped (sent to Flow-Mapping Workbench).`;

    const [libraries, flows, methods, mappings] = await Promise.all([
      api("/api/libraries"),
      api("/api/flows"),
      api("/api/methods"),
      api("/api/flow-mappings"),
    ]);
    state.libraries = libraries;
    state.flows = flows;
    state.methods = methods;
    state.flowMappings = mappings;
    populateMethodSelect();
    renderDataHub();
    await loadProjectWorkspace(state.activeProjectId);
    showStatus(`Imported ${res.processes_imported} process(es) & ${res.methods_imported || 0} method(s) via ${res.format}.`);
  };

  await new Promise((resolve, reject) => {
    const es = new EventSource(`/api/jobs/${job.job_id}/events`);
    es.onmessage = async (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.progress !== undefined) {
        bar.style.width = `${msg.progress}%`;
        lbl.textContent = `${msg.progress}% — ${msg.message || ""}`;
      }
      if (msg.status === "COMPLETED") {
        es.close();
        const done = await api(`/api/jobs/${job.job_id}`);
        await finishImport(done.result);
        resolve();
      } else if (msg.status === "FAILED") {
        es.close();
        reject(new Error(msg.message || "Import job failed"));
      }
    };
    es.onerror = async () => {
      es.close();
      try {
        const done = await api(`/api/jobs/${job.job_id}`);
        if (done.status === "COMPLETED" && done.result) {
          await finishImport(done.result);
          resolve();
        } else if (done.status === "FAILED") {
          reject(new Error(done.error || "Import failed"));
        }
      } catch (err) {
        reject(err);
      }
    };
  });
}

// ---------------------------------------------------------------------------
// Publication Exports (XLSX, CSV, ISO HTML/PDF Report)
// ---------------------------------------------------------------------------
async function triggerExport(endpoint, filename, openInTab = false) {
  if (!document.getElementById("target-process-select").value) {
    showStatus("Create and calculate at least one product system before exporting results.", true);
    return;
  }
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(currentCalcPayload()),
  });
  if (!res.ok) {
    showStatus("Export failed.", true);
    return;
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  if (openInTab) {
    window.open(url, "_blank");
  } else {
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}

// ---------------------------------------------------------------------------
// Native <dialog> Modals (New Project, Project Settings, New Process, New Parameter, Method Inspector, Custom Method)
// ---------------------------------------------------------------------------
function openDialog(title, htmlContent, onMount) {
  const dlg = document.getElementById("vulcan-dialog");
  document.getElementById("dialog-title").textContent = title;
  const body = document.getElementById("dialog-body");
  body.innerHTML = htmlContent;
  if (onMount) onMount(body, () => dlg.close());
  dlg.showModal();
}

function buildLibraryCheckboxesHtml(selectedIds) {
  const chosen = new Set(selectedIds || []);
  if (!state.libraries.length) {
    return `<div style="font-size:12px;color:var(--text-secondary)">No background libraries registered.</div>`;
  }
  return state.libraries
    .map(
      (lib) => `
      <label style="display:flex;align-items:center;gap:8px;font-size:12.5px;padding:4px 0">
        <input type="checkbox" name="libs" value="${escHtml(lib.id)}" ${chosen.has(lib.id) ? "checked" : ""} />
        <span><strong>${escHtml(lib.name)}</strong> <span style="color:var(--text-secondary)">(${lib.process_count} processes · ${escHtml(lib.license || "Open")})</span></span>
      </label>`
    )
    .join("");
}

function buildMethodOptionsHtml(selectedMethodId) {
  return state.methods
    .map(
      (m) =>
        `<option value="${escHtml(m.id)}" ${m.id === selectedMethodId ? "selected" : ""}>${escHtml(m.name)}${m.version ? ` (${escHtml(m.version)})` : ""}</option>`
    )
    .join("");
}

function buildBoundaryOptionsHtml(selectedBoundary) {
  const opts = [
    ["CRADLE_TO_CRADLE", "Cradle-to-Cradle (A1–D + Module D Credits)"],
    ["CRADLE_TO_GRAVE", "Cradle-to-Grave (A1–C4, Excl. Module D)"],
    ["CRADLE_TO_SITE", "Cradle-to-Site / Delivery (A1–A5)"],
    ["CRADLE_TO_GATE", "Cradle-to-Gate (A1–A3 Production Only)"],
    ["GATE_TO_GATE", "Gate-to-Gate (Foreground Operations Only)"],
  ];
  const cur = selectedBoundary || "CRADLE_TO_CRADLE";
  return opts.map(([val, label]) => `<option value="${val}" ${val === cur ? "selected" : ""}>${label}</option>`).join("");
}

function openNewProjectDialog() {
  const defaultLibIds = state.libraries.map((l) => l.id);
  openDialog(
    "Create New LCA Project",
    `<form id="f-new-proj" style="display:flex;flex-direction:column;gap:10px">
      <label class="ribbon-field"><span>Project Name</span><input name="name" type="text" required placeholder="e.g., Bicycle Cradle-to-Grave LCA" /></label>
      <label class="ribbon-field"><span>Functional Unit</span><input name="fu" type="text" required placeholder="e.g., 1,000 fully functional bicycles per year" /></label>
      <div class="form-row">
        <label class="ribbon-field"><span>System Boundary</span><select name="system_boundary">${buildBoundaryOptionsHtml("CRADLE_TO_CRADLE")}</select></label>
        <label class="ribbon-field"><span>Default LCIA Method</span><select name="default_method_id">${buildMethodOptionsHtml(state.methodId || "ef-3.1")}</select></label>
      </div>
      <label class="ribbon-field"><span>Description / Scope Notes</span><textarea name="desc" rows="2" placeholder="Optional study goal, system boundary, or assumptions"></textarea></label>
      <div class="ribbon-field">
        <span>Linked Background LCI Libraries (available as upstream inputs)</span>
        <div style="border:1px solid var(--border);border-radius:6px;padding:6px 10px;background:var(--bg-subtle)">
          ${buildLibraryCheckboxesHtml(defaultLibIds)}
        </div>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:6px"><button type="submit" class="btn btn-primary">Create Project</button></div>
    </form>`,
    (body, close) => {
      body.querySelector("#f-new-proj").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const linkedLibs = fd.getAll("libs");
        const created = await api("/api/projects", {
          method: "POST",
          body: JSON.stringify({
            name: fd.get("name"),
            functional_unit: fd.get("fu"),
            description: fd.get("desc"),
            system_boundary: fd.get("system_boundary") || "CRADLE_TO_CRADLE",
            default_method_id: fd.get("default_method_id") || "ef-3.1",
            linked_libraries: linkedLibs,
          }),
        });
        state.projects = await api("/api/projects");
        populateProjectSelect();
        state.activeProjectId = created.id;
        document.getElementById("project-select").value = created.id;
        await loadProjectWorkspace(created.id);
        close();
        showStatus(`Created project "${created.name}". Click "+ New Process" to define your first product system.`);
      };
    }
  );
}

function openProjectSettingsDialog() {
  const proj = state.projects.find((p) => p.id === state.activeProjectId);
  if (!proj) return;
  const canDelete = state.projects.length > 1;
  openDialog(
    "Project Settings",
    `<form id="f-edit-proj" style="display:flex;flex-direction:column;gap:10px">
      <label class="ribbon-field"><span>Project Name</span><input name="name" type="text" required value="${escHtml(proj.name)}" /></label>
      <label class="ribbon-field"><span>Functional Unit</span><input name="fu" type="text" required value="${escHtml(proj.functional_unit || "")}" placeholder="e.g., 1,000 fully functional bicycles per year" /></label>
      <div class="form-row">
        <label class="ribbon-field"><span>Default System Boundary</span><select name="system_boundary">${buildBoundaryOptionsHtml(proj.system_boundary || "CRADLE_TO_CRADLE")}</select></label>
        <label class="ribbon-field"><span>Default LCIA Method</span><select name="default_method_id">${buildMethodOptionsHtml(proj.default_method_id || state.methodId || "ef-3.1")}</select></label>
      </div>
      <label class="ribbon-field"><span>Description / Scope Notes</span><textarea name="desc" rows="3">${escHtml(proj.description || "")}</textarea></label>
      <div class="ribbon-field">
        <span>Linked Background LCI Libraries</span>
        <div style="border:1px solid var(--border);border-radius:6px;padding:6px 10px;background:var(--bg-subtle)">
          ${buildLibraryCheckboxesHtml(proj.linked_libraries)}
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:8px">
        ${canDelete ? `<button type="button" id="btn-delete-project" class="btn btn-subtle" style="color:#b91c1c;border-color:#fca5a5">Delete Project</button>` : `<span></span>`}
        <button type="submit" class="btn btn-primary">Save Settings</button>
      </div>
    </form>`,
    (body, close) => {
      body.querySelector("#f-edit-proj").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const linkedLibs = fd.getAll("libs");
        const updated = await api(`/api/projects/${proj.id}`, {
          method: "PATCH",
          body: JSON.stringify({
            name: fd.get("name"),
            functional_unit: fd.get("fu"),
            description: fd.get("desc"),
            system_boundary: fd.get("system_boundary") || "CRADLE_TO_CRADLE",
            default_method_id: fd.get("default_method_id") || "ef-3.1",
            linked_libraries: linkedLibs,
          }),
        });
        state.projects = await api("/api/projects");
        populateProjectSelect();
        document.getElementById("project-select").value = updated.id;
        await loadProjectWorkspace(updated.id);
        close();
        showStatus(`Updated project settings for "${updated.name}".`);
      };
      const delBtn = body.querySelector("#btn-delete-project");
      if (delBtn) {
        delBtn.onclick = async () => {
          if (!window.confirm(`Permanently delete project "${proj.name}" and its foreground processes?`)) return;
          try {
            await api(`/api/projects/${proj.id}`, { method: "DELETE" });
            state.projects = await api("/api/projects");
            populateProjectSelect();
            state.activeProjectId = state.projects[0]?.id || null;
            if (state.activeProjectId) {
              document.getElementById("project-select").value = state.activeProjectId;
              await loadProjectWorkspace(state.activeProjectId);
            }
            close();
            showStatus(`Deleted project "${proj.name}".`);
          } catch (err) {
            showStatus(err.message, true);
          }
        };
      }
    }
  );
}

function openNewProcessDialog() {
  openDialog(
    "Create New Foreground Process",
    `<form id="f-new-proc" style="display:flex;flex-direction:column;gap:10px">
      <label class="ribbon-field"><span>Process Name</span><input name="name" type="text" required placeholder="e.g., Bicycle Manufacturing (Aluminum Frame)" /></label>
      <div class="form-row">
        <label class="ribbon-field"><span>ISO Country / Region</span><input name="loc" type="text" value="US" /></label>
        <label class="ribbon-field"><span>EN 15804 Stage</span>
          <select name="stage"><option value="A1-A3">A1-A3 (Product)</option><option value="A4-A5">A4-A5 (Construction/Dist.)</option><option value="B1-B7">B1-B7 (Use)</option><option value="C1-C4">C1-C4 (End-of-Life)</option><option value="D">D (Module D Credit)</option></select>
        </label>
      </div>
      <div class="form-row">
        <label class="ribbon-field"><span>Reference Output Flow Name</span><input name="flow_name" type="text" required placeholder="e.g., Completed bicycle" /></label>
        <label class="ribbon-field"><span>Unit</span><input name="unit" type="text" value="unit" /></label>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:6px"><button type="submit" class="btn btn-primary">Create Process</button></div>
    </form>`,
    (body, close) => {
      body.querySelector("#f-new-proc").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const fid = `pf-custom-${Date.now().toString(36)}`;
        await api("/api/flows", {
          method: "POST",
          body: JSON.stringify({ id: fid, name: fd.get("flow_name"), flow_type: "PRODUCT", unit: fd.get("unit"), compartment: "Foreground" }),
        });
        const pid = `fg-proc-${Date.now().toString(36)}`;
        await api(`/api/projects/${state.activeProjectId}/processes`, {
          method: "POST",
          body: JSON.stringify({
            id: pid,
            name: fd.get("name"),
            location: fd.get("loc"),
            stage: fd.get("stage"),
            category: "Foreground Custom",
            canvas_x: 240,
            canvas_y: 220,
            exchanges: [{ id: "", process_id: pid, flow_id: fid, flow_type: "PRODUCT", direction: "OUTPUT", amount: 1.0, unit: fd.get("unit"), is_reference: true }],
          }),
        });
        state.flows = await api("/api/flows");
        state.processes = await api(`/api/projects/${state.activeProjectId}/processes`);
        state.selectedProcessId = pid;
        populateTargetAndCompareSelectors(pid);
        refreshCanvasAndEditors();
        state.canvas.fitView();
        renderCompareVariantBar();
        await runCalculation();
        close();
        showStatus(`Created foreground process "${fd.get("name")}" and set as Target Product System.`);
      };
    }
  );
}

function openNewParameterDialog() {
  openDialog(
    "Add Hierarchical Parameter",
    `<form id="f-new-par" style="display:flex;flex-direction:column;gap:10px">
      <div class="form-row">
        <label class="ribbon-field"><span>Symbol (no spaces)</span><input name="name" type="text" required placeholder="e.g. scrap_rate" /></label>
        <label class="ribbon-field"><span>Scope</span><select name="scope"><option value="PROJECT">PROJECT</option><option value="GLOBAL">GLOBAL</option></select></label>
      </div>
      <div class="form-row">
        <label class="ribbon-field"><span>Value</span><input name="value" type="number" step="any" required value="0.1" /></label>
        <label class="ribbon-field"><span>Formula (Optional)</span><input name="formula" type="text" placeholder="e.g. 1 - al_recycling_rate" /></label>
        <label class="ribbon-field"><span>Unit</span><input name="unit" type="text" value="fraction" /></label>
      </div>
      <label class="ribbon-field"><span>Description</span><input name="desc" type="text" /></label>
      <div style="display:flex;justify-content:flex-end;gap:8px"><button type="submit" class="btn btn-primary">Save Parameter</button></div>
    </form>`,
    (body, close) => {
      body.querySelector("#f-new-par").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        await api(`/api/projects/${state.activeProjectId}/parameters`, {
          method: "POST",
          body: JSON.stringify({
            id: `par-${Date.now().toString(36)}`,
            name: fd.get("name"),
            scope: fd.get("scope"),
            value: parseFloat(fd.get("value")) || 0,
            formula: fd.get("formula") || "",
            unit: fd.get("unit") || "",
            description: fd.get("desc") || "",
          }),
        });
        state.parameters = await api(`/api/projects/${state.activeProjectId}/parameters`);
        refreshCanvasAndEditors();
        close();
        showStatus(`Added parameter "${fd.get("name")}".`);
      };
    }
  );
}

function openMethodInspectorDialog(detail) {
  const flowName = (fid) => state.flows.find((f) => f.id === fid)?.name || fid;
  const html = `
    <p style="margin-top:0;color:var(--text-secondary)">${detail.description}</p>
    ${detail.categories
      .map(
        (c) => `
        <details style="margin-bottom:8px;border:1px solid var(--border);border-radius:5px;padding:8px 10px" ${detail.categories.length <= 3 ? "open" : ""}>
          <summary style="cursor:pointer;font-weight:700">${c.name} (${c.unit}) — ${c.factors.length} CFs ${c.normalization_factor ? `· NF: ${fmtNum(c.normalization_factor)}` : ""} ${c.weighting_factor ? `· WF: ${c.weighting_factor}` : ""}</summary>
          <table class="data-table" style="margin-top:8px">
            <thead><tr><th>Elementary Flow</th><th>Loc</th><th class="num">CF (${c.unit})</th><th>LT</th></tr></thead>
            <tbody>
              ${c.factors.map((f) => `<tr><td>${flowName(f.flow_id)}</td><td>${f.location}</td><td class="num">${fmtNum(f.value)}</td><td>${f.is_long_term ? "LT" : "—"}</td></tr>`).join("")}
            </tbody>
          </table>
        </details>`
      )
      .join("")}
  `;
  openDialog(`${detail.name} (${detail.version})`, html);
}

function openCustomMethodDialog() {
  openDialog(
    "Author Custom LCIA Method",
    `<form id="f-custom-method" style="display:flex;flex-direction:column;gap:10px">
      <div class="form-row">
        <label class="ribbon-field"><span>Method Name</span><input name="name" type="text" required placeholder="e.g., Internal Carbon + Water Shadow Price" /></label>
        <label class="ribbon-field"><span>Category Name</span><input name="cat_name" type="text" required value="Internal Carbon Shadow Cost" /></label>
      </div>
      <div class="form-row">
        <label class="ribbon-field"><span>Indicator Unit</span><input name="unit" type="text" required value="USD" /></label>
        <label class="ribbon-field"><span>CO2 Fossil Factor</span><input name="cf_co2" type="number" step="any" value="0.15" /></label>
        <label class="ribbon-field"><span>CH4 Fossil Factor</span><input name="cf_ch4" type="number" step="any" value="4.47" /></label>
        <label class="ribbon-field"><span>Water Consumed Factor</span><input name="cf_wat" type="number" step="any" value="2.50" /></label>
      </div>
      <div style="display:flex;justify-content:flex-end;gap:8px"><button type="submit" class="btn btn-primary">Save Custom Method</button></div>
    </form>`,
    (body, close) => {
      body.querySelector("#f-custom-method").onsubmit = async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const mid = `custom-${Date.now().toString(36)}`;
        await api("/api/methods", {
          method: "POST",
          body: JSON.stringify({
            id: mid,
            name: fd.get("name"),
            version: "1.0",
            group: "CUSTOM",
            level: "MONETARY",
            geographic_focus: "Custom",
            has_weighting: true,
            single_score_unit: fd.get("unit"),
            description: "User-authored custom LCIA method in VU.LCA.N.",
            categories: [
              {
                id: `${mid}-c1`,
                method_id: mid,
                name: fd.get("cat_name"),
                short_name: String(fd.get("cat_name")).slice(0, 20),
                unit: fd.get("unit"),
                damage_area: "Custom",
                weighting_factor: 1.0,
                factors: [
                  { flow_id: "ef-co2-fossil", location: "GLO", value: parseFloat(fd.get("cf_co2")) || 0 },
                  { flow_id: "ef-ch4-fossil", location: "GLO", value: parseFloat(fd.get("cf_ch4")) || 0 },
                  { flow_id: "ef-water-consumed", location: "GLO", value: parseFloat(fd.get("cf_wat")) || 0 },
                ],
              },
            ],
          }),
        });
        state.methods = await api("/api/methods");
        populateMethodSelect();
        renderDataHub();
        close();
        showStatus(`Custom LCIA method "${fd.get("name")}" saved.`);
      };
    }
  );
}

// ---------------------------------------------------------------------------
// Navigation & Event Binding
// ---------------------------------------------------------------------------
function activateTab(tabName) {
  document.querySelectorAll(".nav-tab").forEach((b) => {
    const active = b.dataset.tab === tabName;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
}

function activateSubtab(name) {
  document.querySelectorAll(".subtab-btn").forEach((b) => b.classList.toggle("active", b.dataset.subtab === name));
  document.querySelectorAll(".subtab-content").forEach((c) => c.classList.toggle("active", c.id === `subtab-${name}`));
}

function bindStaticEvents() {
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.onclick = () => activateTab(btn.dataset.tab);
  });
  document.querySelectorAll(".subtab-btn").forEach((btn) => {
    btn.onclick = () => activateSubtab(btn.dataset.subtab);
  });

  // Theme toggle
  document.getElementById("btn-theme-toggle").onclick = () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
    document.getElementById("btn-theme-toggle").textContent = next === "dark" ? "☀" : "☾";
  };

  document.getElementById("dialog-close").onclick = () => document.getElementById("vulcan-dialog").close();
  document.getElementById("btn-project-settings").onclick = openProjectSettingsDialog;
  document.getElementById("btn-new-project").onclick = openNewProjectDialog;
  document.getElementById("btn-new-process").onclick = openNewProcessDialog;
  document.getElementById("btn-new-method").onclick = openCustomMethodDialog;

  document.getElementById("project-select").onchange = async (e) => {
    state.activeProjectId = e.target.value;
    state.selectedCategoryId = null;
    await loadProjectWorkspace(state.activeProjectId);
  };

  document.getElementById("toggle-show-bg").onchange = () => {
    populateTargetAndCompareSelectors(state.targetProcessId);
    refreshCanvasAndEditors();
    state.canvas.fitView();
  };
  document.getElementById("btn-canvas-fit").onclick = () => state.canvas.fitView();

  // Calculation controls
  document.getElementById("btn-run-lca").onclick = () => runCalculation();
  document.getElementById("method-select").onchange = async () => {
    state.methodId = document.getElementById("method-select").value;
    state.selectedCategoryId = null;
    await runCalculation();
    runComparison().catch(() => {});
  };
  document.getElementById("boundary-select").onchange = async () => {
    await runCalculation();
    runComparison().catch(() => {});
  };
  for (const id of ["target-process-select", "allocation-select", "toggle-lt", "toggle-biogenic"]) {
    document.getElementById(id).onchange = () => runCalculation();
  }
  document.getElementById("focal-category-select").onchange = (e) => {
    state.selectedCategoryId = e.target.value;
    runCalculation();
  };
  document.getElementById("cutoff-slider").oninput = (e) => {
    document.getElementById("cutoff-val-label").textContent = `${parseFloat(e.target.value).toFixed(1)}%`;
  };
  document.getElementById("cutoff-slider").onchange = () => runCalculation();

  document.getElementById("norm-chart-mode").onchange = () => {
    if (state.lastCalc) {
      renderNormOrWeighted(document.getElementById("chart-norm"), state.lastCalc.categories, document.getElementById("norm-chart-mode").value, state.lastCalc.meta.single_score_unit);
    }
  };
  document.getElementById("hotspot-chart-mode").onchange = () => {
    if (state.lastCalc) {
      renderHotspotChart(document.getElementById("chart-hotspots"), document.getElementById("hotspot-chart-mode").value, state.lastCalc.process_contributions, state.lastCalc.substance_contributions, state.lastCalc.meta.selected_category_unit);
    }
  };

  // Compare, Sensitivity, Monte Carlo
  document.getElementById("btn-run-compare").onclick = () => runComparison();
  document.getElementById("btn-run-sensitivity").onclick = () => runSensitivityAnalysis();
  document.getElementById("btn-run-mc").onclick = () => runMonteCarloSSE();
  document.getElementById("mc-category-select").onchange = (e) => {
    if (!state.lastMC) return;
    const cat = state.lastMC.categories.find((c) => c.category_id === e.target.value);
    if (cat) renderMCHistogram(document.getElementById("chart-mc-hist"), cat);
  };

  // Data Hub
  document.getElementById("method-catalog-filter").onchange = () => renderDataHub();
  document.getElementById("import-target-layer").onchange = (e) => {
    document.getElementById("import-lib-name-row").style.display = e.target.value === "library" ? "flex" : "none";
  };
  document.getElementById("import-form").onsubmit = async (e) => {
    e.preventDefault();
    const file = document.getElementById("import-file-input").files?.[0];
    if (!file) return;
    try {
      await performImport(document.getElementById("import-format").value, file);
    } catch (err) {
      showStatus(err.message, true);
    }
  };

  // Built-in one-click EcoSpold2 & SimaPro CSV test imports
  document.getElementById("btn-import-demo-spold").onclick = async () => {
    const sampleSpold = `<?xml version="1.0" encoding="UTF-8"?>
<ecoSpold xmlns="http://www.EcoInvent.org/EcoSpold02">
  <activityDataset>
    <activityDescription>
      <activity id="eco-demo-solar-pv">
        <activityName>Photovoltaic module production, monocrystalline-Si (EcoSpold2 Demo)</activityName>
      </activity>
      <geography><shortname>DE</shortname></geography>
    </activityDescription>
    <flowData>
      <intermediateExchange id="ex1" amount="1.0"><name>Photovoltaic panel, mono-Si</name><unitName>m2</unitName><outputGroup>0</outputGroup></intermediateExchange>
      <elementaryExchange id="ex2" amount="165.4" casNumber="124-38-9"><name>Carbon dioxide, fossil</name><unitName>kg</unitName><compartment><compartment>air</compartment><subcompartment>unspecified</subcompartment></compartment><outputGroup>4</outputGroup><uncertainty><lognormal variance="0.02"/><pedigreeMatrix reliability="2" completeness="2" temporalCorrelation="1" geographicalCorrelation="2" furtherTechnologyCorrelation="2"/></uncertainty></elementaryExchange>
      <elementaryExchange id="ex3" amount="0.42"><name>Sulfur dioxide</name><unitName>kg</unitName><compartment><compartment>air</compartment><subcompartment>urban air close to ground</subcompartment></compartment><outputGroup>4</outputGroup></elementaryExchange>
      <elementaryExchange id="ex4" amount="0.18"><name>Water, fresh, consumed</name><unitName>m3</unitName><compartment><compartment>natural resource</compartment><subcompartment>in water</subcompartment></compartment><inputGroup>4</inputGroup></elementaryExchange>
    </flowData>
  </activityDataset>
</ecoSpold>`;
    const f = new File([sampleSpold], "demo_solar_pv.spold", { type: "application/xml" });
    await performImport("ecospold2", f);
  };

  document.getElementById("btn-import-demo-simapro").onclick = async () => {
    const sampleCsv = `CSV separator: Semicolon
Process
Process name;Steel electric arc furnace (SimaPro Demo)
Category type;Metals
Geography;US
Products
Steel, low-alloyed EAF;kg;1;100
Materials/fuels
Electricity, medium voltage;kWh;0.55
Emissions to air
Carbon dioxide, fossil;unspecified;kg;0.41
Particulates, < 2.5 um;high. pop.;kg;0.00035
End`;
    const f = new File([sampleCsv], "demo_steel_eaf.csv", { type: "text/csv" });
    await performImport("simapro", f);
  };

  document.getElementById("btn-import-demo-olca-method").onclick = async () => {
    const samplePack = JSON.stringify([
      { "@type": "Location", "@id": "loc-us", "code": "US", "name": "United States" },
      { "@type": "Flow", "@id": "fl-co2", "name": "Carbon dioxide, fossil", "flowType": "ELEMENTARY_FLOW", "category": "Air/unspecified", "cas": "124-38-9" },
      { "@type": "Flow", "@id": "fl-so2", "name": "Sulfur dioxide", "flowType": "ELEMENTARY_FLOW", "category": "Air/urban air close to ground", "cas": "7446-09-5" },
      {
        "@type": "ImpactCategory", "@id": "pack-cc", "name": "Climate Change (Imported Pack)", "refUnit": "kg CO2 eq",
        "impactFactors": [{ "value": 1.0, "flow": { "@id": "fl-co2" }, "unit": { "name": "kg" } }],
      },
      {
        "@type": "ImpactCategory", "@id": "pack-ap", "name": "Regional Acidification (Imported Pack)", "refUnit": "kg SO2 eq",
        "impactFactors": [{ "value": 1.25, "flow": { "@id": "fl-so2" }, "location": { "@id": "loc-us" }, "unit": { "name": "kg" } }],
      },
      {
        "@type": "NwSet", "@id": "pack-nw", "name": "US Normalization & Weighting", "weightedScoreUnit": "Pt",
        "factors": [
          { "impactCategory": { "@id": "pack-cc" }, "normalisationFactor": 7550.0, "weightingFactor": 60.0 },
          { "impactCategory": { "@id": "pack-ap" }, "normalisationFactor": 55.6, "weightingFactor": 40.0 },
        ],
      },
      {
        "@type": "ImpactMethod", "@id": "olca-demo-pack-v1", "name": "Imported openLCA Method Pack (Demo w/ NW Set)", "version": "1.0",
        "impactCategories": [{ "@id": "pack-cc" }, { "@id": "pack-ap" }],
        "nwSets": [{ "@id": "pack-nw" }],
      },
    ]);
    const f = new File([samplePack], "demo_lcia_method_pack.json", { type: "application/json" });
    await performImport("olca", f);
  };

  document.getElementById("btn-goto-flowmap").onclick = () => activateTab("datahub");

  // Exports
  document.getElementById("btn-export-xlsx").onclick = () => triggerExport("/api/export/xlsx", "vulcan-lca-results.xlsx");
  document.getElementById("btn-export-csv").onclick = () => triggerExport("/api/export/csv", "vulcan-lca-results.csv");
  document.getElementById("btn-export-report").onclick = () => triggerExport("/api/export/report", "vulcan-iso-14044-report.html", true);
  document.getElementById("btn-export-olca").onclick = () => {
    window.location.href = `/api/projects/${state.activeProjectId}/export/olca-jsonld`;
  };
  document.getElementById("btn-export-simapro").onclick = () => {
    window.location.href = `/api/projects/${state.activeProjectId}/export/simapro-csv`;
  };

  document.querySelectorAll(".chart-export-svg").forEach((b) => {
    b.onclick = () => exportChartSVG(b.dataset.chart, `${b.dataset.chart}.svg`);
  });
  document.querySelectorAll(".chart-export-png").forEach((b) => {
    b.onclick = () => exportChartPNG(b.dataset.chart, `${b.dataset.chart}.png`);
  });
}

init();
