/**
 * Synchronized SimaPro-Style Tabular Editors, LCIA/LCI Tables,
 * Pedigree DQI Matrix, Flow-Mapping Workbench & 27-Method LCIA Catalog.
 */

import { fmtNum } from "./charts.js";

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// ---------------------------------------------------------------------------
// 1. Synchronized Process & Exchange Editor (SimaPro-Style)
// ---------------------------------------------------------------------------
export function renderProcessEditor(container, titleEl, subEl, actionsEl, proc, allProcesses, flows, callbacks) {
  if (!proc) {
    titleEl.textContent = "Select a Process to Inspect or Edit";
    subEl.textContent = "Click any node on the Plan canvas or pick from All Processes";
    actionsEl.innerHTML = "";
    container.innerHTML = `<div class="empty-state">Select a process node on the left to inspect or edit exchanges, formulas, allocation, and Pedigree DQI scores.</div>`;
    return;
  }

  const ro = Boolean(proc.is_readonly);
  titleEl.textContent = proc.name;
  subEl.innerHTML = `${esc(proc.category)} · <span class="pill pill-loc">${esc(proc.location)}</span> · <span class="pill pill-stage-${esc(proc.stage)}">${esc(proc.stage)}</span> ${ro ? '<span class="pill pill-ro">Read-Only Reference Library</span>' : '<span class="pill pill-ok">Editable Foreground</span>'}`;

  if (ro) {
    actionsEl.innerHTML = `<button id="btn-fork-proc" class="btn btn-primary btn-sm">Fork to Foreground Copy</button>`;
    actionsEl.querySelector("#btn-fork-proc").onclick = () => callbacks.onForkProcess(proc.id);
  } else {
    actionsEl.innerHTML = `
      <button id="btn-add-ex" class="btn btn-subtle btn-sm">+ Exchange</button>
      <button id="btn-save-proc" class="btn btn-primary btn-sm">Save Changes</button>
      <button id="btn-del-proc" class="btn btn-danger btn-sm">Delete</button>
    `;
  }

  // Deep editable copy
  const draft = structuredClone(proc);

  const flowOpts = (selId) =>
    flows
      .map((f) => `<option value="${esc(f.id)}" ${f.id === selId ? "selected" : ""}>[${f.flow_type[0]}] ${esc(f.name)} (${esc(f.unit)})</option>`)
      .join("");

  const provOpts = (selId) =>
    `<option value="">— Auto-link by flow &amp; location —</option>` +
    allProcesses
      .map((p) => `<option value="${esc(p.id)}" ${p.id === selId ? "selected" : ""}>${esc(p.name)} [${esc(p.location)}]</option>`)
      .join("");

  const renderInner = () => {
    const dis = ro ? "disabled" : "";
    const metaHtml = `
      <div class="proc-meta-grid">
        <label>Process Name<input type="text" data-meta="name" value="${esc(draft.name)}" ${dis} /></label>
        <label>ISO Location<input type="text" data-meta="location" value="${esc(draft.location)}" ${dis} /></label>
        <label>EN 15804 Stage
          <select data-meta="stage" ${dis}>
            ${["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D", "UNASSIGNED"].map((s) => `<option value="${s}" ${draft.stage === s ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </label>
        <label>Allocation Method
          <select data-meta="allocation_method" ${dis}>
            ${["NONE", "ECONOMIC", "PHYSICAL_MASS", "PHYSICAL_ENERGY", "CAUSAL", "SUBSTITUTION"].map((a) => `<option value="${a}" ${draft.allocation_method === a ? "selected" : ""}>${a}</option>`).join("")}
          </select>
        </label>
        <label>Category<input type="text" data-meta="category" value="${esc(draft.category)}" ${dis} /></label>
        <label>Subsystem Group<input type="text" data-meta="subsystem" value="${esc(draft.subsystem || "")}" ${dis} /></label>
      </div>
    `;

    const rowsHtml = (draft.exchanges || [])
      .map((ex, i) => {
        const ped = ex.uncertainty?.pedigree || { reliability: 2, completeness: 2, temporal: 2, geographical: 2, technological: 2 };
        const pedStr = `(${ped.reliability},${ped.completeness},${ped.temporal},${ped.geographical},${ped.technological})`;
        const gsd = ex.uncertainty?.param2 ?? "";
        return `
          <tr data-ex-idx="${i}">
            <td>
              <select data-field="direction" ${dis} style="width:74px">
                <option value="INPUT" ${ex.direction === "INPUT" ? "selected" : ""}>IN</option>
                <option value="OUTPUT" ${ex.direction === "OUTPUT" ? "selected" : ""}>OUT</option>
              </select>
            </td>
            <td>
              <select data-field="flow_id" ${dis} style="max-width:190px">${flowOpts(ex.flow_id)}</select>
              ${ex.is_reference ? '<span class="pill pill-ok" style="margin-left:3px">REF</span>' : ""}
              ${ex.is_avoided ? '<span class="pill pill-credit" style="margin-left:3px">AVOIDED</span>' : ""}
            </td>
            <td><input type="number" step="any" data-field="amount" value="${ex.amount}" ${dis} style="width:78px" /></td>
            <td><input type="text" data-field="formula" value="${esc(ex.formula || "")}" placeholder="e.g. a*b" ${dis} style="width:110px;font-family:var(--font-mono);font-size:11px" /></td>
            <td><input type="text" data-field="unit" value="${esc(ex.unit)}" ${dis} style="width:52px" /></td>
            <td>
              ${ex.flow_type === "ELEMENTARY"
                ? `<span style="color:var(--text-muted);font-size:11px">${esc(ex.compartment || "Elementary")}${ex.is_long_term ? " (LT)" : ""}</span>`
                : `<select data-field="default_provider_id" ${dis} style="max-width:165px">${provOpts(ex.default_provider_id)}</select>`}
            </td>
            <td style="text-align:center"><input type="checkbox" data-field="is_avoided" ${ex.is_avoided ? "checked" : ""} ${dis} title="Avoided-burden substitution credit" /></td>
            <td class="num" title="Pedigree (Rel,Comp,Temp,Geo,Tech) & GSD">
              <span style="font-size:11px;color:var(--text-secondary)">${pedStr}</span>
              ${gsd ? `<div style="font-size:10px;color:var(--text-muted)">GSD ${gsd}</div>` : ""}
            </td>
            ${ro ? "" : `<td><button class="btn btn-danger btn-sm btn-del-ex" data-idx="${i}" title="Remove exchange">✕</button></td>`}
          </tr>
        `;
      })
      .join("");

    container.innerHTML = `
      ${metaHtml}
      <div class="table-scroll" style="max-height:360px">
        <table class="data-table">
          <thead>
            <tr>
              <th>Dir</th><th>Flow</th><th>Amount</th><th>Formula</th><th>Unit</th>
              <th>Provider / Compartment</th><th>Avoided</th><th class="num">DQI / GSD</th>${ro ? "" : "<th></th>"}
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;

    if (!ro) {
      container.querySelectorAll("[data-meta]").forEach((inp) => {
        inp.addEventListener("change", () => { draft[inp.dataset.meta] = inp.value; });
      });
      container.querySelectorAll("tr[data-ex-idx]").forEach((tr) => {
        const idx = Number(tr.dataset.exIdx);
        tr.querySelectorAll("[data-field]").forEach((inp) => {
          inp.addEventListener("change", () => {
            const f = inp.dataset.field;
            const ex = draft.exchanges[idx];
            if (f === "amount") ex.amount = parseFloat(inp.value) || 0;
            else if (f === "is_avoided") ex.is_avoided = inp.checked;
            else if (f === "flow_id") {
              ex.flow_id = inp.value;
              const fl = flows.find((x) => x.id === inp.value);
              if (fl) { ex.flow_type = fl.flow_type; ex.unit = fl.unit; ex.compartment = fl.compartment; }
              renderInner();
            } else {
              ex[f] = inp.value || null;
            }
          });
        });
      });
      container.querySelectorAll(".btn-del-ex").forEach((btn) => {
        btn.addEventListener("click", () => {
          draft.exchanges.splice(Number(btn.dataset.idx), 1);
          renderInner();
        });
      });
    }
  };

  renderInner();

  if (!ro) {
    actionsEl.querySelector("#btn-add-ex").onclick = () => {
      const defFlow = flows[0] || { id: "ef-co2-fossil", flow_type: "ELEMENTARY", unit: "kg" };
      draft.exchanges.push({
        id: "",
        process_id: draft.id,
        flow_id: defFlow.id,
        flow_type: defFlow.flow_type,
        direction: defFlow.flow_type === "ELEMENTARY" ? "OUTPUT" : "INPUT",
        amount: 1.0,
        formula: "",
        unit: defFlow.unit,
        is_reference: false,
        is_avoided: false,
        default_provider_id: null,
        uncertainty: { type: "LOGNORMAL", param2: 1.15, pedigree: { reliability: 2, completeness: 2, temporal: 2, geographical: 2, technological: 2 } },
      });
      renderInner();
    };
    actionsEl.querySelector("#btn-save-proc").onclick = () => callbacks.onSaveProcess(draft);
    actionsEl.querySelector("#btn-del-proc").onclick = () => callbacks.onDeleteProcess(draft.id);
  }
}

// ---------------------------------------------------------------------------
// 2. Hierarchical Parameters Table
// ---------------------------------------------------------------------------
export function renderParametersTable(container, paramsData, callbacks) {
  const all = [...(paramsData.global || []), ...(paramsData.project || [])];
  const rows = all
    .map(
      (p) => `
      <tr>
        <td><span class="pill ${p.scope === "GLOBAL" ? "pill-ro" : "pill-ok"}">${esc(p.scope)}</span></td>
        <td style="font-family:var(--font-mono);font-weight:700">${esc(p.name)}</td>
        <td><input type="number" step="any" class="par-val-inp" data-id="${esc(p.id)}" value="${p.value}" style="width:90px" /></td>
        <td><input type="text" class="par-form-inp" data-id="${esc(p.id)}" value="${esc(p.formula || "")}" placeholder="optional formula" style="width:120px;font-family:var(--font-mono);font-size:11px" /></td>
        <td>${esc(p.unit)}</td>
        <td style="color:var(--text-secondary)">${esc(p.description)}</td>
        <td>
          <button class="btn btn-subtle btn-sm btn-save-par" data-id="${esc(p.id)}">Save</button>
          ${p.scope !== "GLOBAL" ? `<button class="btn btn-danger btn-sm btn-del-par" data-id="${esc(p.id)}">✕</button>` : ""}
        </td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <span style="font-size:12px;color:var(--text-secondary)">Edit parameter values or formulas — recalculates linked exchanges live across the entire model.</span>
      <button id="btn-add-param" class="btn btn-primary btn-sm">+ Add Parameter</button>
    </div>
    <table class="data-table">
      <thead><tr><th>Scope</th><th>Symbol</th><th>Value</th><th>Formula</th><th>Unit</th><th>Description</th><th>Actions</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  container.querySelectorAll(".btn-save-par").forEach((btn) => {
    btn.onclick = () => {
      const id = btn.dataset.id;
      const orig = all.find((x) => x.id === id);
      if (!orig) return;
      const val = parseFloat(container.querySelector(`.par-val-inp[data-id="${id}"]`).value) || 0;
      const formula = container.querySelector(`.par-form-inp[data-id="${id}"]`).value;
      callbacks.onSaveParameter({ ...orig, value: val, formula });
    };
  });
  container.querySelectorAll(".btn-del-par").forEach((btn) => {
    btn.onclick = () => callbacks.onDeleteParameter(btn.dataset.id);
  });
  container.querySelector("#btn-add-param").onclick = () => callbacks.onNewParameterDialog();
}

// ---------------------------------------------------------------------------
// 3. All Processes Directory
// ---------------------------------------------------------------------------
export function renderProcessDirectory(container, processes, selectedId, callbacks) {
  const renderRows = (q = "") => {
    const low = q.toLowerCase();
    const filtered = processes.filter((p) => !low || p.name.toLowerCase().includes(low) || p.category.toLowerCase().includes(low) || p.location.toLowerCase().includes(low));
    const tbody = container.querySelector("tbody");
    tbody.innerHTML = filtered
      .map(
        (p) => `
        <tr class="${p.id === selectedId ? "selected-row" : ""}" data-pid="${esc(p.id)}" style="cursor:pointer">
          <td><strong>${esc(p.name)}</strong><div style="font-size:11px;color:var(--text-muted)">${esc(p.category)}</div></td>
          <td><span class="pill pill-loc">${esc(p.location)}</span></td>
          <td><span class="pill pill-stage-${esc(p.stage)}">${esc(p.stage)}</span></td>
          <td>${p.is_readonly ? '<span class="pill pill-ro">Reference Lib</span>' : '<span class="pill pill-ok">Foreground</span>'}</td>
          <td class="num">${(p.exchanges || []).length}</td>
        </tr>`
      )
      .join("");
    tbody.querySelectorAll("tr").forEach((tr) => {
      tr.onclick = () => callbacks.onSelectProcess(tr.dataset.pid);
    });
  };

  container.innerHTML = `
    <div style="margin-bottom:8px"><input id="proc-dir-search" type="text" placeholder="Filter processes by name, category, or ISO country…" style="width:100%" /></div>
    <table class="data-table">
      <thead><tr><th>Process</th><th>Loc</th><th>Stage</th><th>Layer</th><th class="num">Exch.</th></tr></thead>
      <tbody></tbody>
    </table>
  `;
  renderRows("");
  container.querySelector("#proc-dir-search").addEventListener("input", (e) => renderRows(e.target.value));
}

// ---------------------------------------------------------------------------
// 4. LCIA Results, LCI Inventory, SPA Table & DQI Matrix
// ---------------------------------------------------------------------------
export function renderLciaTable(container, result, onSelectCategory) {
  const sel = result.meta.selected_category_id;
  const rows = result.categories
    .map(
      (c) => `
      <tr class="${c.category_id === sel ? "selected-row" : ""}" data-cid="${esc(c.category_id)}" style="cursor:pointer">
        <td><strong>${esc(c.name)}</strong></td>
        <td><span class="pill pill-loc">${esc(c.damage_area)}</span></td>
        <td class="num">${fmtNum(c.characterized)} <span style="color:var(--text-muted)">${esc(c.unit)}</span></td>
        <td class="num">${fmtNum(c.normalized)}</td>
        <td class="num">${c.weighted !== null ? fmtNum(c.weighted) : "—"}</td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead>
        <tr>
          <th>Impact Category</th><th>Level / Area</th><th class="num">Characterized</th>
          <th class="num">Normalized</th><th class="num">Weighted (${esc(result.meta.single_score_unit)})</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
  container.querySelectorAll("tbody tr").forEach((tr) => {
    tr.onclick = () => onSelectCategory(tr.dataset.cid);
  });
}

export function renderLciInventory(container, lci) {
  const rows = (lci || [])
    .slice(0, 60)
    .map(
      (item) => `
      <tr>
        <td><strong>${esc(item.flow_name)}</strong></td>
        <td>${esc(item.compartment)}${item.sub_compartment ? ` / ${esc(item.sub_compartment)}` : ""}</td>
        <td>${item.is_long_term ? '<span class="pill pill-ro">LT &gt;100y</span>' : "Short-term"}</td>
        <td class="num">${fmtNum(item.amount)}</td>
        <td>${esc(item.unit)}</td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead><tr><th>Elementary Flow</th><th>Compartment</th><th>Horizon</th><th class="num">Inventory Amount</th><th>Unit</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

export function renderSpaTable(container, paths, unit) {
  if (!paths?.length) {
    container.innerHTML = `<div class="empty-state">No significant supply-chain paths detected for this category.</div>`;
    return;
  }
  const rows = paths
    .map(
      (p, i) => `
      <tr>
        <td class="num">${i + 1}</td>
        <td style="font-size:11.5px">${esc(p.path_label)}</td>
        <td><span class="pill pill-loc">${esc(p.leaf_location)}</span></td>
        <td class="num">${fmtNum(p.impact)}</td>
        <td class="num"><strong>${p.share_pct.toFixed(1)}%</strong></td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead><tr><th class="num">#</th><th>Supply-Chain Pathway (Root → Leaf Process)</th><th>Loc</th><th class="num">Impact (${esc(unit)})</th><th class="num">Share</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

export function renderDqiPanel(container, dqi) {
  if (!dqi) return;
  const ov = dqi.overall;
  const rows = (dqi.top_processes || [])
    .map(
      (p) => `
      <tr>
        <td><strong>${esc(p.process_name)}</strong></td>
        <td><span class="pill pill-loc">${esc(p.location)}</span></td>
        <td class="num">${p.reliability}</td>
        <td class="num">${p.completeness}</td>
        <td class="num">${p.temporal}</td>
        <td class="num">${p.geographical}</td>
        <td class="num">${p.technological}</td>
        <td class="num"><strong>${p.composite}</strong></td>
        <td><span class="pill ${p.composite <= 2.4 ? "pill-ok" : "pill-ro"}">${esc(p.rating)}</span></td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <div class="dqi-summary-row">
      <div class="dqi-metric"><div class="val">${dqi.composite_score}</div><div class="lbl">Composite (${esc(dqi.rating)})</div></div>
      <div class="dqi-metric"><div class="val">${ov.reliability}</div><div class="lbl">Reliability</div></div>
      <div class="dqi-metric"><div class="val">${ov.completeness}</div><div class="lbl">Completeness</div></div>
      <div class="dqi-metric"><div class="val">${ov.temporal}</div><div class="lbl">Temporal</div></div>
      <div class="dqi-metric"><div class="val">${ov.geographical}</div><div class="lbl">Geographical</div></div>
      <div class="dqi-metric"><div class="val">${ov.technological}</div><div class="lbl">Technological</div></div>
    </div>
    <div class="table-scroll table-compact">
      <table class="data-table">
        <thead>
          <tr><th>Top Contributing Process</th><th>Loc</th><th class="num">Rel.</th><th class="num">Comp.</th><th class="num">Temp.</th><th class="num">Geo.</th><th class="num">Tech.</th><th class="num">Score</th><th>Rating</th></tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    </div>
  `;
}

// ---------------------------------------------------------------------------
// 5. Data Hub: Libraries, Flow Mapping Workbench & 27-Method LCIA Catalog
// ---------------------------------------------------------------------------
export function renderLibrariesTable(container, libraries) {
  const rows = (libraries || [])
    .map(
      (lib) => `
      <tr>
        <td><strong>${esc(lib.name)}</strong><div style="font-size:11px;color:var(--text-muted)">${esc(lib.description)}</div></td>
        <td><span class="pill pill-loc">${esc(lib.source_format)}</span></td>
        <td class="num">${lib.process_count}</td>
        <td>${lib.is_readonly ? '<span class="pill pill-ro">Immutable</span>' : '<span class="pill pill-ok">Editable</span>'}</td>
      </tr>`
    )
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead><tr><th>Reference Library</th><th>Format</th><th class="num">Processes</th><th>Mode</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

export function renderFlowMappings(container, mappings, flows, onUpdateMapping) {
  const elemFlows = flows.filter((f) => f.flow_type === "ELEMENTARY");
  const rows = (mappings || [])
    .map((m) => {
      const opts = elemFlows
        .map((f) => `<option value="${esc(f.id)}" ${f.id === m.target_flow_id ? "selected" : ""}>${esc(f.name)} (${esc(f.compartment)})</option>`)
        .join("");
      return `
        <tr>
          <td><span class="pill pill-loc">${esc(m.source_system)}</span></td>
          <td><strong>${esc(m.source_flow_name)}</strong><div style="font-size:10.5px;color:var(--text-muted)">${esc(m.source_compartment)}</div></td>
          <td><select class="fm-target" data-id="${esc(m.id)}" style="max-width:240px">${opts}</select></td>
          <td><input type="number" step="any" class="fm-conv" data-id="${esc(m.id)}" value="${m.conversion_factor}" style="width:70px" /></td>
          <td><span class="pill ${m.status === "UNMAPPED" ? "pill-ro" : "pill-ok"}">${esc(m.status)}</span></td>
          <td><button class="btn btn-subtle btn-sm btn-save-fm" data-id="${esc(m.id)}">Save</button></td>
        </tr>`;
    })
    .join("");

  container.innerHTML = `
    <table class="data-table">
      <thead><tr><th>Source Database</th><th>External Flow &amp; Compartment</th><th>Canonical VU.LCA.N Flow</th><th>Factor</th><th>Status</th><th>Action</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  container.querySelectorAll(".btn-save-fm").forEach((btn) => {
    btn.onclick = () => {
      const id = btn.dataset.id;
      const orig = mappings.find((x) => x.id === id);
      const target_flow_id = container.querySelector(`.fm-target[data-id="${id}"]`).value;
      const conversion_factor = parseFloat(container.querySelector(`.fm-conv[data-id="${id}"]`).value) || 1.0;
      onUpdateMapping({ ...orig, target_flow_id, conversion_factor, status: "MAPPED" });
    };
  });
}

export function renderMethodsCatalog(container, methods, filterGroup, onUseMethod, onInspectMethod) {
  const list = filterGroup === "ALL" ? methods : methods.filter((m) => m.group === filterGroup);
  container.innerHTML = `
    <div class="method-cards-grid">
      ${list
        .map(
          (m) => `
          <div class="method-card">
            <div class="method-card-head">
              <div class="method-card-title">${esc(m.name)}</div>
              <span class="pill pill-loc">${esc(m.level)}</span>
            </div>
            <div class="method-card-desc">${esc(m.description)}</div>
            <div class="method-card-meta">
              <span class="pill pill-stage-A1-A3">${(m.categories || []).length} categories</span>
              <span class="pill pill-loc">${esc(m.geographic_focus)}</span>
              ${m.has_normalization ? '<span class="pill pill-ok">Norm</span>' : ""}
              ${m.has_weighting ? `<span class="pill pill-credit">Weight (${esc(m.single_score_unit)})</span>` : ""}
              ${m.supports_lt_toggle ? '<span class="pill pill-loc">LT / no-LT</span>' : ""}
            </div>
            <div style="display:flex;gap:6px;margin-top:6px">
              <button class="btn btn-primary btn-sm btn-use-m" data-mid="${esc(m.id)}">Use Method</button>
              <button class="btn btn-subtle btn-sm btn-view-m" data-mid="${esc(m.id)}">Inspect Factors</button>
            </div>
          </div>`
        )
        .join("")}
    </div>
  `;

  container.querySelectorAll(".btn-use-m").forEach((b) => {
    b.onclick = () => onUseMethod(b.dataset.mid);
  });
  container.querySelectorAll(".btn-view-m").forEach((b) => {
    b.onclick = () => onInspectMethod(b.dataset.mid);
  });
}
