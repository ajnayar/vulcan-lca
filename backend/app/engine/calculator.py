"""Full LCA Calculation, Contribution, SPA, Cut-Off Sankey, Comparison, Sensitivity, Monte Carlo & DQI Engine."""

from __future__ import annotations

import heapq
import math
import random
from typing import Any, Callable, Mapping, Optional

from app.core.models import (
    SYSTEM_BOUNDARY_LABELS,
    AllocationMethod,
    CalculationRequest,
    ComparisonRequest,
    MonteCarloRequest,
    PedigreeScores,
    SensitivityRequest,
    UncertaintyType,
)
from app.core.pedigree import combined_gsd, dqi_composite_score, dqi_rating_label
from app.db.manager import LayeredWorkspaceManager
from app.engine.linalg import GLOBAL_LU_CACHE, solver_backend_info
from app.engine.matrix_builder import CompiledSystem, _location_fallback_chain, build_lci_system


BIOGENIC_FLOW_IDS = {"ef-co2-biogenic", "ef-ch4-biogenic"}


def _build_cf_lookup(
    method: dict[str, Any],
    include_long_term: bool = True,
    include_biogenic: bool = True,
) -> dict[str, dict[str, dict[str, float]]]:
    """Return {category_id: {flow_id: {location: cf_value}}} honoring LT & biogenic toggles."""
    lookup: dict[str, dict[str, dict[str, float]]] = {}
    for cat in method.get("categories", []):
        cid = cat["id"]
        cat_map: dict[str, dict[str, float]] = {}
        for cf in cat.get("factors", []):
            if not include_long_term and cf.get("is_long_term", False):
                continue
            fid = cf["flow_id"]
            if not include_biogenic and fid in BIOGENIC_FLOW_IDS:
                continue
            loc = cf.get("location", "GLO") or "GLO"
            cat_map.setdefault(fid, {})[loc] = float(cf["value"])
        lookup[cid] = cat_map
    return lookup


def _resolve_cf(cat_map: dict[str, dict[str, float]], flow_id: str, location: str) -> float:
    loc_map = cat_map.get(flow_id)
    if not loc_map:
        return 0.0
    for loc in _location_fallback_chain(location):
        if loc in loc_map:
            return loc_map[loc]
    return next(iter(loc_map.values()), 0.0)


def _solve_system(
    system: CompiledSystem,
    target_process_id: str,
    amount: float,
    use_cache: bool = True,
) -> tuple[list[float], Any]:
    if target_process_id not in system.process_index:
        raise KeyError(f"Target process '{target_process_id}' not found in project workspace")
    n = len(system.process_ids)
    t_idx = system.process_index[target_process_id]
    f = [0.0] * n
    is_waste_target = system.ref_meta[target_process_id]["is_waste_treatment"]
    f[t_idx] = -float(amount) if is_waste_target else float(amount)
    if use_cache:
        lu = GLOBAL_LU_CACHE.get_or_factorize(n, system.a_entries)
    else:
        from app.engine.linalg import CachedLUFactorization

        lu = CachedLUFactorization(n, system.a_entries)
    s = lu.solve(f)
    return s, lu


def _direct_impacts_by_proc(
    system: CompiledSystem,
    s: list[float],
    method: dict[str, Any],
    cf_lookup: dict[str, dict[str, dict[str, float]]],
    include_long_term: bool,
    include_biogenic: bool,
) -> tuple[dict[str, dict[int, float]], dict[str, dict[str, float]], dict[str, dict[str, float]]]:
    """Compute direct process impact, elementary flow impact, and geographic impact per category."""
    cat_ids = [c["id"] for c in method["categories"]]
    proc_direct: dict[str, dict[int, float]] = {cid: {} for cid in cat_ids}
    flow_impacts: dict[str, dict[str, float]] = {cid: {} for cid in cat_ids}
    geo_impacts: dict[str, dict[str, float]] = {cid: {} for cid in cat_ids}

    for p_idx, scale in enumerate(s):
        if abs(scale) < 1e-15:
            continue
        loc = system.processes[system.process_ids[p_idx]].get("location", "GLO")
        for b in system.biosphere_by_proc[p_idx]:
            if not include_long_term and b["is_long_term"]:
                continue
            fid = b["flow_id"]
            if not include_biogenic and fid in BIOGENIC_FLOW_IDS:
                continue
            qty = scale * b["amount"]
            if abs(qty) < 1e-18:
                continue
            for cid in cat_ids:
                cf = _resolve_cf(cf_lookup[cid], fid, loc)
                if cf == 0.0:
                    continue
                imp = qty * cf
                proc_direct[cid][p_idx] = proc_direct[cid].get(p_idx, 0.0) + imp
                flow_impacts[cid][fid] = flow_impacts[cid].get(fid, 0.0) + imp
                geo_impacts[cid][loc] = geo_impacts[cid].get(loc, 0.0) + imp

    return proc_direct, flow_impacts, geo_impacts


def _compute_unit_direct_impact(
    system: CompiledSystem,
    cat_cf_map: dict[str, dict[str, float]],
    include_long_term: bool,
    include_biogenic: bool,
) -> list[float]:
    """Return vector d where d[p_idx] = direct impact per 1 unit scaling of process p_idx."""
    n = len(system.process_ids)
    d = [0.0] * n
    for p_idx in range(n):
        loc = system.processes[system.process_ids[p_idx]].get("location", "GLO")
        acc = 0.0
        for b in system.biosphere_by_proc[p_idx]:
            if not include_long_term and b["is_long_term"]:
                continue
            fid = b["flow_id"]
            if not include_biogenic and fid in BIOGENIC_FLOW_IDS:
                continue
            cf = _resolve_cf(cat_cf_map, fid, loc)
            if cf != 0.0:
                acc += b["amount"] * cf
        d[p_idx] = acc
    return d


def _compute_cumulative_per_process(
    system: CompiledSystem,
    s: list[float],
    lu: Any,
    unit_direct: list[float],
) -> list[float]:
    """Compute cumulative (upstream + direct) impact of each process's scaled activity.

    For each active process i with scaling s[i], its unit cumulative impact is u[i] = (d^T A^-1)_i,
    equivalently solved via A^T u = d, OR by solving A x = e_i for each active node.
    Since active processes per product system are typically small (or we solve via transpose),
    we compute exact u by solving A^T u = d using a single transpose LU factorization!
    """
    n = len(system.process_ids)
    if n == 0:
        return []
    at_entries = [(c, r, v) for (r, c, v) in system.a_entries]
    lu_t = GLOBAL_LU_CACHE.get_or_factorize(n, at_entries)
    u = lu_t.solve(unit_direct)  # u[i] = cumulative impact per +1 unit of reference flow i
    # Multiply by effective demand of process i: A[i, i] * s[i]
    diag = [0.0] * n
    for r, c, v in system.a_entries:
        if r == c:
            diag[r] += v
    return [u[i] * diag[i] * s[i] for i in range(n)]


def _structural_path_analysis(
    system: CompiledSystem,
    target_idx: int,
    target_amount: float,
    unit_direct: list[float],
    unit_cumul: list[float],
    total_impact: float,
    max_paths: int = 20,
    max_depth: int = 7,
) -> list[dict[str, Any]]:
    """Best-first priority-queue Structural Path Analysis (SPA) extracting top-N supply chain paths."""
    if abs(total_impact) < 1e-18:
        return []

    diag = [0.0] * len(system.process_ids)
    for r, c, v in system.a_entries:
        if r == c:
            diag[r] += v

    # Priority queue keyed by -abs(potential_cumulative_impact)
    is_waste_target = system.ref_meta[system.process_ids[target_idx]]["is_waste_treatment"]
    root_scale = (target_amount / abs(diag[target_idx])) if abs(diag[target_idx]) > 1e-15 else target_amount
    if is_waste_target:
        root_scale = abs(root_scale)

    heap: list[tuple[float, int, tuple[int, ...], float]] = []
    root_est = abs(root_scale * unit_cumul[target_idx])
    heapq.heappush(heap, (-root_est, 0, (target_idx,), root_scale))

    paths_found: list[dict[str, Any]] = []
    expansions = 0
    max_expansions = max_paths * 35

    while heap and expansions < max_expansions:
        _, depth, node_path, path_scale = heapq.heappop(heap)
        expansions += 1
        curr = node_path[-1]

        direct_imp = path_scale * unit_direct[curr]
        if abs(direct_imp) > abs(total_impact) * 1e-4:
            paths_found.append(
                {
                    "path_ids": [system.process_ids[i] for i in node_path],
                    "path_names": [system.processes[system.process_ids[i]]["name"] for i in node_path],
                    "path_label": " → ".join(system.processes[system.process_ids[i]]["name"] for i in node_path),
                    "leaf_process_id": system.process_ids[curr],
                    "leaf_location": system.processes[system.process_ids[curr]].get("location", "GLO"),
                    "leaf_stage": system.processes[system.process_ids[curr]].get("stage", "A1-A3"),
                    "depth": depth,
                    "impact": direct_imp,
                    "share_pct": (direct_imp / total_impact) * 100.0 if abs(total_impact) > 1e-15 else 0.0,
                }
            )

        if depth >= max_depth:
            continue

        for edge in system.tech_edges.get(curr, []):
            p_idx = edge["provider_idx"]
            if p_idx in node_path:
                continue  # break direct cycles in tree expansion
            # Child scaling induced by edge: prov_diag * s_child + signed_coeff * path_scale = 0
            # => s_child = -signed_coeff * path_scale / prov_diag
            p_diag = diag[p_idx]
            if abs(p_diag) < 1e-15:
                continue
            child_scale = -edge["signed_coeff"] * path_scale / p_diag
            child_est = abs(child_scale * unit_cumul[p_idx])
            if child_est > abs(total_impact) * 1e-4:
                heapq.heappush(heap, (-child_est, depth + 1, node_path + (p_idx,), child_scale))

    paths_found.sort(key=lambda x: abs(x["impact"]), reverse=True)
    return paths_found[:max_paths]


def _build_sankey_graph(
    system: CompiledSystem,
    s: list[float],
    target_idx: int,
    unit_direct: list[float],
    cumul_impacts: list[float],
    total_impact: float,
    cutoff_percent: float = 1.0,
) -> dict[str, Any]:
    """Build dynamic cut-off Sankey / Process Network diagram (nodes + impact-scaled edges)."""
    abs_tot = max(abs(total_impact), 1e-18)
    threshold = abs_tot * max(cutoff_percent, 0.0) / 100.0

    # Unit cumulative impact per 1 unit scaling of provider p
    n = len(system.process_ids)
    at_entries = [(c, r, v) for (r, c, v) in system.a_entries]
    lu_t = GLOBAL_LU_CACHE.get_or_factorize(n, at_entries)
    u_ref = lu_t.solve(unit_direct)  # per +1 unit of reference flow
    diag = [0.0] * n
    for r, c, v in system.a_entries:
        if r == c:
            diag[r] += v

    included_nodes: set[int] = {target_idx}
    for i in range(n):
        if abs(s[i]) > 1e-15 and (abs(cumul_impacts[i]) >= threshold or abs(s[i] * unit_direct[i]) >= threshold):
            included_nodes.add(i)

    nodes = []
    for i in sorted(included_nodes):
        pid = system.process_ids[i]
        proc = system.processes[pid]
        dir_imp = s[i] * unit_direct[i]
        cum_imp = cumul_impacts[i]
        nodes.append(
            {
                "id": pid,
                "name": proc["name"],
                "location": proc.get("location", "GLO"),
                "stage": proc.get("stage", "A1-A3"),
                "category": proc.get("category", "General"),
                "scaling": s[i],
                "direct_impact": dir_imp,
                "cumulative_impact": cum_imp,
                "share_pct": (cum_imp / total_impact) * 100.0 if abs(total_impact) > 1e-15 else 0.0,
                "is_target": i == target_idx,
                "is_credit": cum_imp < 0,
            }
        )

    links = []
    for col_idx in sorted(included_nodes):
        if abs(s[col_idx]) < 1e-15:
            continue
        for edge in system.tech_edges.get(col_idx, []):
            p_idx = edge["provider_idx"]
            if p_idx not in included_nodes:
                continue
            p_diag = diag[p_idx]
            if abs(p_diag) < 1e-15:
                continue
            # Impact transferred from provider -> consumer
            child_scale = -edge["signed_coeff"] * s[col_idx] / p_diag
            edge_impact = child_scale * p_diag * u_ref[p_idx]
            if abs(edge_impact) < threshold * 0.25 and col_idx != target_idx:
                continue
            links.append(
                {
                    "source": system.process_ids[p_idx],
                    "target": system.process_ids[col_idx],
                    "flow_name": edge["flow_name"],
                    "amount": edge["amount"] * s[col_idx],
                    "unit": edge["unit"],
                    "impact": edge_impact,
                    "abs_impact": abs(edge_impact),
                    "is_avoided": edge["is_avoided"] or edge_impact < 0,
                    "share_pct": (edge_impact / total_impact) * 100.0 if abs(total_impact) > 1e-15 else 0.0,
                }
            )

    return {"nodes": nodes, "links": links, "cutoff_percent": cutoff_percent}


def _compute_impact_weighted_dqi(
    system: CompiledSystem,
    s: list[float],
    direct_by_proc: dict[int, float],
) -> dict[str, Any]:
    """Compute ISO 14044 impact-weighted Pedigree Matrix DQI across all active processes."""
    weights_sum = 0.0
    acc = {"reliability": 0.0, "completeness": 0.0, "temporal": 0.0, "geographical": 0.0, "technological": 0.0}
    proc_dqis = []

    for p_idx, imp in direct_by_proc.items():
        w = abs(imp)
        if w < 1e-15:
            continue
        proc = system.processes[system.process_ids[p_idx]]
        # Average pedigree across exchanges of this process that carry pedigree
        p_scores = []
        for ex in proc.get("exchanges", []):
            ped = (ex.get("uncertainty") or {}).get("pedigree")
            if ped:
                p_scores.append(PedigreeScores(**ped))
        if p_scores:
            avg_rel = sum(x.reliability for x in p_scores) / len(p_scores)
            avg_comp = sum(x.completeness for x in p_scores) / len(p_scores)
            avg_temp = sum(x.temporal for x in p_scores) / len(p_scores)
            avg_geo = sum(x.geographical for x in p_scores) / len(p_scores)
            avg_tech = sum(x.technological for x in p_scores) / len(p_scores)
        else:
            avg_rel = avg_comp = avg_temp = avg_geo = avg_tech = 2.0

        weights_sum += w
        acc["reliability"] += w * avg_rel
        acc["completeness"] += w * avg_comp
        acc["temporal"] += w * avg_temp
        acc["geographical"] += w * avg_geo
        acc["technological"] += w * avg_tech

        comp = (avg_rel + avg_comp + avg_temp + avg_geo + avg_tech) / 5.0
        proc_dqis.append(
            {
                "process_id": proc["id"],
                "process_name": proc["name"],
                "location": proc.get("location", "GLO"),
                "impact_weight": w,
                "reliability": round(avg_rel, 2),
                "completeness": round(avg_comp, 2),
                "temporal": round(avg_temp, 2),
                "geographical": round(avg_geo, 2),
                "technological": round(avg_tech, 2),
                "composite": round(comp, 2),
                "rating": dqi_rating_label(comp),
            }
        )

    if weights_sum <= 0:
        overall = {k: 2.0 for k in acc}
        comp_score = 2.0
    else:
        overall = {k: round(v / weights_sum, 2) for k, v in acc.items()}
        comp_score = round(sum(overall.values()) / 5.0, 2)

    proc_dqis.sort(key=lambda x: x["impact_weight"], reverse=True)
    return {
        "overall": overall,
        "composite_score": comp_score,
        "rating": dqi_rating_label(comp_score),
        "top_processes": proc_dqis[:12],
    }


def calculate_lca(manager: LayeredWorkspaceManager, req: CalculationRequest) -> dict[str, Any]:
    """Run complete deterministic LCA: LCI, LCIA, Normalization, Weighting, Contribution, SPA, Sankey, Geo, DQI."""
    composed = manager.load_composed_processes(req.project_id)
    flows_map = manager.get_flows_map()
    method = manager.get_lcia_method(req.method_id)
    if not method:
        raise KeyError(f"LCIA method '{req.method_id}' not found")

    system = build_lci_system(
        composed_processes=composed,
        flows_map=flows_map,
        global_params=manager.list_global_parameters(),
        project_params=manager.list_project_parameters(req.project_id),
        parameter_overrides=req.parameter_overrides,
        allocation_override=req.allocation_method,
        system_boundary=req.system_boundary,
    )

    s, lu = _solve_system(system, req.target_process_id, req.amount, use_cache=True)
    cf_lookup = _build_cf_lookup(method, req.include_long_term, req.include_biogenic)

    # 1. Total LCI Inventory (elementary flows)
    lci_totals: dict[str, dict[str, Any]] = {}
    for p_idx, scale in enumerate(s):
        if abs(scale) < 1e-15:
            continue
        for b in system.biosphere_by_proc[p_idx]:
            if not req.include_long_term and b["is_long_term"]:
                continue
            fid = b["flow_id"]
            if not req.include_biogenic and fid in BIOGENIC_FLOW_IDS:
                continue
            entry = lci_totals.setdefault(
                fid,
                {
                    "flow_id": fid,
                    "flow_name": b["flow_name"],
                    "compartment": b["compartment"],
                    "sub_compartment": b["sub_compartment"],
                    "unit": b["unit"],
                    "is_long_term": b["is_long_term"],
                    "amount": 0.0,
                },
            )
            entry["amount"] += scale * b["amount"]

    lci_list = sorted(lci_totals.values(), key=lambda x: abs(x["amount"]), reverse=True)

    # 2. Direct impacts per process, per elementary flow, per geography
    proc_direct, flow_impacts, geo_impacts = _direct_impacts_by_proc(
        system, s, method, cf_lookup, req.include_long_term, req.include_biogenic
    )

    # 3. Category Results (Characterized, Normalized, Weighted -> Single Score)
    categories_out = []
    single_score_total = 0.0
    has_single_score = False
    for cat in method["categories"]:
        cid = cat["id"]
        char_val = sum(proc_direct[cid].values())
        nf = cat.get("normalization_factor")
        wf = cat.get("weighting_factor")
        norm_val = (char_val / nf) if (nf and abs(nf) > 1e-18) else None
        weighted_val: Optional[float] = None
        if wf is not None:
            has_single_score = True
            if norm_val is not None:
                weighted_val = norm_val * wf * (1000.0 if method.get("single_score_unit") == "mPt" else 1.0)
            else:
                weighted_val = char_val * wf
            single_score_total += weighted_val
        categories_out.append(
            {
                "category_id": cid,
                "name": cat["name"],
                "short_name": cat["short_name"],
                "unit": cat["unit"],
                "damage_area": cat["damage_area"],
                "characterized": char_val,
                "normalized": norm_val,
                "weighted": weighted_val,
                "normalization_factor": nf,
                "weighting_factor": wf,
            }
        )

    # Select focal category for Sankey, SPA, Stage/Geo/Process Breakdown
    selected_cat_id = req.selected_category_id
    if not selected_cat_id or not any(c["category_id"] == selected_cat_id for c in categories_out):
        selected_cat_id = categories_out[0]["category_id"] if categories_out else ""

    focal_cat_meta = next((c for c in categories_out if c["category_id"] == selected_cat_id), None)
    focal_total = focal_cat_meta["characterized"] if focal_cat_meta else 0.0

    # 4. Direct & Cumulative Contributions for Focal Category (and stage breakdown for ALL categories!)
    unit_direct = _compute_unit_direct_impact(system, cf_lookup.get(selected_cat_id, {}), req.include_long_term, req.include_biogenic)
    cumul_impacts = _compute_cumulative_per_process(system, s, lu, unit_direct)

    # Process contribution table
    process_contributions = []
    for p_idx, scale in enumerate(s):
        if abs(scale) < 1e-15:
            continue
        pid = system.process_ids[p_idx]
        proc = system.processes[pid]
        d_imp = proc_direct.get(selected_cat_id, {}).get(p_idx, 0.0)
        c_imp = cumul_impacts[p_idx]
        process_contributions.append(
            {
                "process_id": pid,
                "name": proc["name"],
                "location": proc.get("location", "GLO"),
                "stage": proc.get("stage", "A1-A3"),
                "category": proc.get("category", "General"),
                "subsystem": proc.get("subsystem", ""),
                "is_readonly": proc.get("is_readonly", False),
                "scaling": scale,
                "direct_impact": d_imp,
                "direct_share_pct": (d_imp / focal_total) * 100.0 if abs(focal_total) > 1e-15 else 0.0,
                "cumulative_impact": c_imp,
                "cumulative_share_pct": (c_imp / focal_total) * 100.0 if abs(focal_total) > 1e-15 else 0.0,
            }
        )
    process_contributions.sort(key=lambda x: abs(x["direct_impact"]), reverse=True)

    # Stage breakdown (EN 15804 A1-A3, A4-A5, B1-B7, C1-C4, D) attributed via direct children of target system
    # For accurate EN 15804 attribution, attribute each direct exchange of target_process_id to that child's stage,
    # plus target's own direct impact to target's stage!
    target_idx = system.process_index[req.target_process_id]
    stage_order = ["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D", "UNASSIGNED"]
    stage_breakdown_by_cat: dict[str, dict[str, float]] = {}

    at_entries = [(c, r, v) for (r, c, v) in system.a_entries]
    lu_t = GLOBAL_LU_CACHE.get_or_factorize(len(system.process_ids), at_entries)
    diag = [0.0] * len(system.process_ids)
    for r, c, v in system.a_entries:
        if r == c:
            diag[r] += v

    for cat in method["categories"]:
        cid = cat["id"]
        st_map = {st: 0.0 for st in stage_order}
        u_dir_c = _compute_unit_direct_impact(system, cf_lookup[cid], req.include_long_term, req.include_biogenic)
        u_cum_c = lu_t.solve(u_dir_c)

        # Target direct impact -> target's own stage
        t_stage = system.processes[req.target_process_id].get("stage", "A1-A3")
        st_map[t_stage if t_stage in st_map else "UNASSIGNED"] += s[target_idx] * u_dir_c[target_idx]

        # Each direct input/output of target -> attributed to child process's stage
        edges = system.tech_edges.get(target_idx, [])
        if edges:
            for edge in edges:
                p_idx = edge["provider_idx"]
                p_diag = diag[p_idx]
                if abs(p_diag) < 1e-15:
                    continue
                child_scale = -edge["signed_coeff"] * s[target_idx] / p_diag
                child_imp = child_scale * p_diag * u_cum_c[p_idx]
                c_stage = system.processes[system.process_ids[p_idx]].get("stage", "A1-A3")
                st_map[c_stage if c_stage in st_map else "UNASSIGNED"] += child_imp
        else:
            # Leaf process without sub-edges: already counted above
            pass
        stage_breakdown_by_cat[cid] = st_map

    # Elementary flow / substance breakdown for focal category
    substance_contributions = []
    for fid, imp in flow_impacts.get(selected_cat_id, {}).items():
        finfo = flows_map.get(fid, {})
        substance_contributions.append(
            {
                "flow_id": fid,
                "name": finfo.get("name", fid),
                "compartment": finfo.get("compartment", ""),
                "sub_compartment": finfo.get("sub_compartment", ""),
                "is_long_term": bool(finfo.get("is_long_term", False)),
                "inventory_amount": lci_totals.get(fid, {}).get("amount", 0.0),
                "inventory_unit": finfo.get("unit", "kg"),
                "impact": imp,
                "share_pct": (imp / focal_total) * 100.0 if abs(focal_total) > 1e-15 else 0.0,
            }
        )
    substance_contributions.sort(key=lambda x: abs(x["impact"]), reverse=True)

    # Geographic breakdown for focal category
    geo_contributions = []
    for loc, imp in geo_impacts.get(selected_cat_id, {}).items():
        geo_contributions.append(
            {
                "location": loc,
                "impact": imp,
                "share_pct": (imp / focal_total) * 100.0 if abs(focal_total) > 1e-15 else 0.0,
            }
        )
    geo_contributions.sort(key=lambda x: abs(x["impact"]), reverse=True)

    # 5. Structural Path Analysis (SPA) & Dynamic Cut-Off Sankey Graph
    u_cum_focal = lu_t.solve(unit_direct)
    unit_cumul_per_scale = [u_cum_focal[i] * diag[i] for i in range(len(system.process_ids))]
    spa_paths = _structural_path_analysis(
        system=system,
        target_idx=target_idx,
        target_amount=req.amount,
        unit_direct=unit_direct,
        unit_cumul=unit_cumul_per_scale,
        total_impact=focal_total,
        max_paths=req.max_spa_paths,
    )
    sankey = _build_sankey_graph(
        system=system,
        s=s,
        target_idx=target_idx,
        unit_direct=unit_direct,
        cumul_impacts=cumul_impacts,
        total_impact=focal_total,
        cutoff_percent=req.cutoff_percent,
    )

    # 6. Impact-weighted Pedigree DQI
    dqi = _compute_impact_weighted_dqi(system, s, proc_direct.get(selected_cat_id, {}))

    # 7. Uncharacterized Elementary Flow Coverage Diagnostic
    characterized_fids: set[str] = set()
    for cid, fdict in flow_impacts.items():
        for fid, imp in fdict.items():
            if abs(imp) > 1e-18:
                characterized_fids.add(fid)

    uncharacterized_flows: list[dict[str, Any]] = []
    # Also detect inventory flows skipped explicitly by no-LT or Biogenic OFF
    all_raw_fids: dict[str, dict[str, Any]] = {}
    for p_idx, scale in enumerate(s):
        if abs(scale) < 1e-15:
            continue
        for b in system.biosphere_by_proc[p_idx]:
            fid = b["flow_id"]
            rec = all_raw_fids.setdefault(
                fid,
                {
                    "flow_id": fid,
                    "flow_name": b["flow_name"],
                    "compartment": b["compartment"],
                    "sub_compartment": b["sub_compartment"],
                    "unit": b["unit"],
                    "is_long_term": b["is_long_term"],
                    "amount": 0.0,
                },
            )
            rec["amount"] += scale * b["amount"]

    for fid, item in sorted(all_raw_fids.items(), key=lambda kv: abs(kv[1]["amount"]), reverse=True):
        if abs(item["amount"]) < 1e-18:
            continue
        if fid in characterized_fids:
            continue
        if not req.include_long_term and item["is_long_term"]:
            reason = "Excluded by no-LT toggle (>100y)"
        elif not req.include_biogenic and fid in BIOGENIC_FLOW_IDS:
            reason = "Excluded by Biogenic C OFF toggle"
        else:
            reason = f"No CF defined in {method['name']}"
        uncharacterized_flows.append({**item, "reason": reason})

    total_active_flows = sum(1 for v in all_raw_fids.values() if abs(v["amount"]) > 1e-18)
    flow_coverage_pct = (
        round((len(characterized_fids) / total_active_flows) * 100.0, 1)
        if total_active_flows > 0
        else 100.0
    )

    target_proc = system.processes[req.target_process_id]
    return {
        "meta": {
            "project_id": req.project_id,
            "target_process_id": req.target_process_id,
            "target_process_name": target_proc["name"],
            "functional_unit_amount": req.amount,
            "functional_unit_unit": system.ref_meta[req.target_process_id]["ref_unit"],
            "method_id": method["id"],
            "method_name": method["name"],
            "method_group": method["group"],
            "method_level": method["level"],
            "single_score_unit": method["single_score_unit"],
            "system_boundary": req.system_boundary.value,
            "system_boundary_label": SYSTEM_BOUNDARY_LABELS.get(req.system_boundary.value, req.system_boundary.value),
            "include_long_term": req.include_long_term,
            "include_biogenic": req.include_biogenic,
            "selected_category_id": selected_cat_id,
            "selected_category_name": focal_cat_meta["name"] if focal_cat_meta else "",
            "selected_category_unit": focal_cat_meta["unit"] if focal_cat_meta else "",
            "solver": solver_backend_info(),
        },
        "single_score": single_score_total if has_single_score else None,
        "categories": categories_out,
        "stage_breakdown": stage_breakdown_by_cat.get(selected_cat_id, {}),
        "stage_breakdown_all": stage_breakdown_by_cat,
        "process_contributions": process_contributions,
        "substance_contributions": substance_contributions,
        "geo_contributions": geo_contributions,
        "spa_paths": spa_paths,
        "sankey": sankey,
        "dqi": dqi,
        "lci_inventory": lci_list,
        "resolved_parameters": system.resolved_parameters,
        "warnings": {
            "unlinked_exchanges": system.unlinked_exchanges,
            "formulas": system.formula_warnings,
            "uncharacterized_flows": uncharacterized_flows,
            "flow_coverage_pct": flow_coverage_pct,
        },
    }


def compare_scenarios(manager: LayeredWorkspaceManager, req: ComparisonRequest) -> dict[str, Any]:
    """Run Comparative LCA across multiple product systems / scenario variants."""
    method = manager.get_lcia_method(req.method_id)
    if not method:
        raise KeyError(f"LCIA method '{req.method_id}' not found")

    variant_results = []
    for var in req.variants:
        res = calculate_lca(
            manager,
            CalculationRequest(
                project_id=req.project_id,
                target_process_id=var.target_process_id,
                amount=var.functional_unit_amount,
                method_id=req.method_id,
                allocation_method=var.allocation_override,
                system_boundary=req.system_boundary,
                include_long_term=req.include_long_term,
                include_biogenic=req.include_biogenic,
                parameter_overrides=var.parameter_overrides,
            ),
        )
        variant_results.append(
            {
                "variant_id": var.id,
                "name": var.name,
                "target_process_id": var.target_process_id,
                "single_score": res["single_score"],
                "categories": {c["category_id"]: c for c in res["categories"]},
                "stage_breakdown_all": res["stage_breakdown_all"],
                "dqi_score": res["dqi"]["composite_score"],
            }
        )

    # Relative index (% of max abs value per category) & baseline delta vs variant[0]
    category_summaries = []
    baseline = variant_results[0] if variant_results else None
    for cat in method["categories"]:
        cid = cat["id"]
        vals = [vr["categories"][cid]["characterized"] for vr in variant_results]
        max_abs = max((abs(v) for v in vals), default=1.0) or 1.0
        base_val = vals[0] if vals else 0.0
        category_summaries.append(
            {
                "category_id": cid,
                "name": cat["name"],
                "short_name": cat["short_name"],
                "unit": cat["unit"],
                "values": vals,
                "relative_pct": [(v / max_abs) * 100.0 for v in vals],
                "delta_vs_baseline": [v - base_val for v in vals],
                "delta_pct_vs_baseline": [((v - base_val) / abs(base_val)) * 100.0 if abs(base_val) > 1e-15 else 0.0 for v in vals],
            }
        )

    # Stage waterfall delta between variant[0] and variant[1] for first category
    waterfall_deltas = []
    if len(variant_results) >= 2 and method["categories"]:
        cid0 = method["categories"][0]["id"]
        b_stages = variant_results[0]["stage_breakdown_all"].get(cid0, {})
        c_stages = variant_results[1]["stage_breakdown_all"].get(cid0, {})
        base_tot = sum(b_stages.values())
        comp_tot = sum(c_stages.values())
        waterfall_deltas.append({"label": variant_results[0]["name"], "type": "start", "value": base_tot})
        for st in ["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D"]:
            diff = c_stages.get(st, 0.0) - b_stages.get(st, 0.0)
            if abs(diff) > 1e-12:
                waterfall_deltas.append({"label": f"Δ {st}", "type": "delta", "value": diff})
        waterfall_deltas.append({"label": variant_results[1]["name"], "type": "end", "value": comp_tot})

    return {
        "method_id": method["id"],
        "method_name": method["name"],
        "single_score_unit": method["single_score_unit"],
        "variants": [
            {
                "id": vr["variant_id"],
                "name": vr["name"],
                "single_score": vr["single_score"],
                "dqi_score": vr["dqi_score"],
            }
            for vr in variant_results
        ],
        "categories": category_summaries,
        "waterfall_deltas": waterfall_deltas,
        "stage_comparison": {
            vr["name"]: vr["stage_breakdown_all"].get(method["categories"][0]["id"], {})
            for vr in variant_results
        }
        if method["categories"]
        else {},
    }


def run_sensitivity(manager: LayeredWorkspaceManager, req: SensitivityRequest) -> dict[str, Any]:
    """One-at-a-time (OAT) parameter sensitivity tornado & multi-step sweep curves."""
    method = manager.get_lcia_method(req.method_id)
    if not method:
        raise KeyError(f"LCIA method '{req.method_id}' not found")
    cat_id = req.category_id or method["categories"][0]["id"]
    cat_meta = next((c for c in method["categories"] if c["id"] == cat_id), method["categories"][0])

    proj_params = manager.list_project_parameters(req.project_id)
    global_params = manager.list_global_parameters()
    all_params = proj_params + global_params
    if req.parameter_names:
        target_params = [p for p in all_params if p["name"] in req.parameter_names]
    else:
        target_params = proj_params or all_params

    base_res = calculate_lca(
        manager,
        CalculationRequest(
            project_id=req.project_id,
            target_process_id=req.target_process_id,
            amount=req.amount,
            method_id=req.method_id,
            system_boundary=req.system_boundary,
            include_long_term=req.include_long_term,
            include_biogenic=req.include_biogenic,
            selected_category_id=cat_id,
        ),
    )
    base_val = next(c["characterized"] for c in base_res["categories"] if c["category_id"] == cat_id)

    tornado = []
    sweeps = []
    pct = abs(req.perturbation_pct) / 100.0

    for p in target_params:
        pname = p["name"]
        pval = float(p["value"])
        if abs(pval) < 1e-12:
            continue
        low_p = pval * (1.0 - pct)
        high_p = pval * (1.0 + pct)
        if p.get("min_value") is not None:
            low_p = max(float(p["min_value"]), low_p)
        if p.get("max_value") is not None:
            high_p = min(float(p["max_value"]), high_p)

        def _eval_at(v: float) -> float:
            r = calculate_lca(
                manager,
                CalculationRequest(
                    project_id=req.project_id,
                    target_process_id=req.target_process_id,
                    amount=req.amount,
                    method_id=req.method_id,
                    system_boundary=req.system_boundary,
                    include_long_term=req.include_long_term,
                    include_biogenic=req.include_biogenic,
                    parameter_overrides={pname: v},
                    selected_category_id=cat_id,
                ),
            )
            return next(c["characterized"] for c in r["categories"] if c["category_id"] == cat_id)

        imp_low = _eval_at(low_p)
        imp_high = _eval_at(high_p)
        span = abs(imp_high - imp_low)
        if span < 1e-12:
            continue

        tornado.append(
            {
                "parameter": pname,
                "unit": p.get("unit", ""),
                "description": p.get("description", ""),
                "base_param": pval,
                "low_param": low_p,
                "high_param": high_p,
                "base_impact": base_val,
                "low_impact": imp_low,
                "high_impact": imp_high,
                "delta_low": imp_low - base_val,
                "delta_high": imp_high - base_val,
                "span": span,
                "elasticity": ((imp_high - imp_low) / (2 * pct * abs(base_val))) if abs(base_val) > 1e-15 else 0.0,
            }
        )

    tornado.sort(key=lambda x: x["span"], reverse=True)

    # Multi-step sweep curves for top 4 most influential parameters
    steps = max(3, min(req.sweep_steps, 15))
    for item in tornado[:4]:
        pname = item["parameter"]
        lo = item["low_param"]
        hi = item["high_param"]
        pts = []
        for i in range(steps):
            frac = i / (steps - 1)
            pv = lo + frac * (hi - lo)
            r = calculate_lca(
                manager,
                CalculationRequest(
                    project_id=req.project_id,
                    target_process_id=req.target_process_id,
                    amount=req.amount,
                    method_id=req.method_id,
                    include_long_term=req.include_long_term,
                    include_biogenic=req.include_biogenic,
                    parameter_overrides={pname: pv},
                    selected_category_id=cat_id,
                ),
            )
            iv = next(c["characterized"] for c in r["categories"] if c["category_id"] == cat_id)
            pts.append({"param_value": round(pv, 4), "pct_change": round(((pv - item["base_param"]) / item["base_param"]) * 100.0, 1), "impact": iv})
        sweeps.append({"parameter": pname, "unit": item["unit"], "points": pts})

    return {
        "category_id": cat_id,
        "category_name": cat_meta["name"],
        "category_unit": cat_meta["unit"],
        "base_impact": base_val,
        "perturbation_pct": req.perturbation_pct,
        "tornado": tornado,
        "sweeps": sweeps,
    }


def _sample_exchange(ex: dict[str, Any], base_amount: float, rng: random.Random) -> float:
    """Draw a random sample for an exchange using its uncertainty spec + Pedigree Matrix."""
    unc = ex.get("uncertainty") or {}
    utype = unc.get("type", "NONE")
    if utype == UncertaintyType.NONE.value or abs(base_amount) < 1e-18:
        return base_amount

    ped_raw = unc.get("pedigree")
    ped = PedigreeScores(**ped_raw) if ped_raw else None

    if utype == UncertaintyType.LOGNORMAL.value:
        gsd = combined_gsd(unc.get("param2"), ped)
        if gsd <= 1.0001:
            return base_amount
        sigma = math.log(gsd)
        # Preserve sign of base_amount while sampling positive lognormal multiplier
        mult = math.exp(rng.gauss(0.0, sigma))
        return base_amount * mult

    if utype == UncertaintyType.NORMAL.value:
        sd = float(unc.get("param2") or abs(base_amount) * 0.1)
        return rng.gauss(base_amount, sd)

    if utype == UncertaintyType.TRIANGULAR.value:
        lo = float(unc.get("param1") if unc.get("param1") is not None else base_amount * 0.8)
        hi = float(unc.get("param3") if unc.get("param3") is not None else base_amount * 1.2)
        mode = float(unc.get("param2") if unc.get("param2") is not None else base_amount)
        return rng.triangular(lo, hi, mode)

    if utype == UncertaintyType.UNIFORM.value:
        lo = float(unc.get("param1") if unc.get("param1") is not None else base_amount * 0.85)
        hi = float(unc.get("param2") if unc.get("param2") is not None else base_amount * 1.15)
        return rng.uniform(lo, hi)

    return base_amount


def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def run_monte_carlo(
    manager: LayeredWorkspaceManager,
    req: MonteCarloRequest,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> dict[str, Any]:
    """Correlated / paired Monte Carlo simulation with Pedigree-combined distributions and A-vs-B discernibility."""
    composed = manager.load_composed_processes(req.project_id)
    flows_map = manager.get_flows_map()
    method = manager.get_lcia_method(req.method_id)
    if not method:
        raise KeyError(f"LCIA method '{req.method_id}' not found")

    global_params = manager.list_global_parameters()
    project_params = manager.list_project_parameters(req.project_id)
    cf_lookup = _build_cf_lookup(method, req.include_long_term, req.include_biogenic)

    # Pre-evaluate base static amounts once for each exchange
    base_sys_a = build_lci_system(
        composed, flows_map, global_params, project_params, req.parameter_overrides, system_boundary=req.system_boundary
    )
    cat_ids = [c["id"] for c in method["categories"]]
    samples_a: dict[str, list[float]] = {cid: [] for cid in cat_ids}
    samples_b: dict[str, list[float]] = {cid: [] for cid in cat_ids}
    a_less_than_b: dict[str, int] = {cid: 0 for cid in cat_ids}

    rng = random.Random(req.seed)
    n_iter = req.iterations

    # Collect uncertain exchanges across all composed processes
    uncertain_exchanges: list[tuple[str, dict[str, Any], float]] = []
    for proc in composed.values():
        for ex in proc["exchanges"]:
            if ex.get("is_reference"):
                continue
            unc = ex.get("uncertainty") or {}
            if unc.get("type", "NONE") != "NONE":
                uncertain_exchanges.append((ex["id"], ex, float(ex.get("amount", 0.0))))

    for it in range(n_iter):
        # Single shared draw per iteration -> CORRELATED / PAIRED sampling for fair A-vs-B comparison!
        sampled_map: dict[str, float] = {}
        for ex_id, ex, base_amt in uncertain_exchanges:
            sampled_map[ex_id] = _sample_exchange(ex, base_amt, rng)

        sys_a = build_lci_system(
            composed,
            flows_map,
            global_params,
            project_params,
            req.parameter_overrides,
            sampled_amounts=sampled_map,
            system_boundary=req.system_boundary,
        )
        s_a, _ = _solve_system(sys_a, req.target_process_id, req.amount, use_cache=False)
        pd_a, _, _ = _direct_impacts_by_proc(sys_a, s_a, method, cf_lookup, req.include_long_term, req.include_biogenic)

        if req.compare_process_id:
            if req.compare_parameter_overrides == req.parameter_overrides:
                sys_b = sys_a
                s_b, _ = _solve_system(sys_b, req.compare_process_id, req.compare_amount, use_cache=False)
            else:
                sys_b = build_lci_system(
                    composed,
                    flows_map,
                    global_params,
                    project_params,
                    req.compare_parameter_overrides,
                    sampled_amounts=sampled_map,
                    system_boundary=req.system_boundary,
                )
                s_b, _ = _solve_system(sys_b, req.compare_process_id, req.compare_amount, use_cache=False)
            pd_b, _, _ = _direct_impacts_by_proc(sys_b, s_b, method, cf_lookup, req.include_long_term, req.include_biogenic)
        else:
            pd_b = {}

        for cid in cat_ids:
            va = sum(pd_a[cid].values())
            samples_a[cid].append(va)
            if req.compare_process_id:
                vb = sum(pd_b[cid].values())
                samples_b[cid].append(vb)
                if va < vb:
                    a_less_than_b[cid] += 1

        if progress_cb and (it % max(1, n_iter // 20) == 0 or it == n_iter - 1):
            progress_cb(((it + 1) / n_iter) * 100.0, f"Monte Carlo iteration {it + 1}/{n_iter}")

    # Summarize statistics & histogram bins per category
    cat_stats = []
    for cat in method["categories"]:
        cid = cat["id"]
        vals = sorted(samples_a[cid])
        mean_v = sum(vals) / len(vals)
        var_v = sum((x - mean_v) ** 2 for x in vals) / max(1, len(vals) - 1)
        std_v = math.sqrt(var_v)
        cv_pct = (std_v / abs(mean_v)) * 100.0 if abs(mean_v) > 1e-15 else 0.0

        # 18-bin histogram
        vmin, vmax = vals[0], vals[-1]
        bins = []
        n_bins = 18
        span = vmax - vmin if vmax > vmin else 1.0
        counts = [0] * n_bins
        for v in vals:
            idx = min(n_bins - 1, int(((v - vmin) / span) * n_bins))
            counts[idx] += 1
        for b in range(n_bins):
            b_lo = vmin + (b / n_bins) * span
            b_hi = vmin + ((b + 1) / n_bins) * span
            bins.append({"min": b_lo, "max": b_hi, "mid": 0.5 * (b_lo + b_hi), "count": counts[b]})

        entry: dict[str, Any] = {
            "category_id": cid,
            "name": cat["name"],
            "short_name": cat["short_name"],
            "unit": cat["unit"],
            "mean": mean_v,
            "median": _percentile(vals, 0.5),
            "std": std_v,
            "cv_pct": cv_pct,
            "min": vmin,
            "p5": _percentile(vals, 0.05),
            "p25": _percentile(vals, 0.25),
            "p75": _percentile(vals, 0.75),
            "p95": _percentile(vals, 0.95),
            "max": vmax,
            "histogram": bins,
        }

        if req.compare_process_id and samples_b[cid]:
            vals_b = sorted(samples_b[cid])
            mean_b = sum(vals_b) / len(vals_b)
            entry["compare"] = {
                "mean": mean_b,
                "median": _percentile(vals_b, 0.5),
                "p5": _percentile(vals_b, 0.05),
                "p95": _percentile(vals_b, 0.95),
                "a_beats_b_pct": (a_less_than_b[cid] / n_iter) * 100.0,
            }
        cat_stats.append(entry)

    return {
        "method_id": method["id"],
        "method_name": method["name"],
        "target_process_id": req.target_process_id,
        "target_process_name": composed[req.target_process_id]["name"],
        "compare_process_id": req.compare_process_id,
        "compare_process_name": composed[req.compare_process_id]["name"] if req.compare_process_id and req.compare_process_id in composed else None,
        "iterations": n_iter,
        "seed": req.seed,
        "correlated_sampling": True,
        "categories": cat_stats,
    }
