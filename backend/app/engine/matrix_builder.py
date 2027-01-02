"""Matrix compiler: transforms layered LCI processes into signed Technosphere (A) and Biosphere (B) systems."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

from app.core.formulas import FormulaError, evaluate_formula, resolve_parameter_hierarchy
from app.core.models import AllocationMethod, Direction, FlowType, SystemBoundary
from app.core.units import conversion_factor


@dataclass
class CompiledSystem:
    process_ids: list[str]
    process_index: dict[str, int]
    processes: dict[str, dict[str, Any]]
    # Sparse A entries: list of (row_proc_idx, col_proc_idx, value)
    a_entries: list[tuple[int, int, float]]
    # Technosphere edges for SPA & Sankey: col_proc_idx -> list of (provider_idx, signed_coeff, raw_amount, unit, flow_name, is_avoided)
    tech_edges: dict[int, list[dict[str, Any]]]
    # Biosphere per process: proc_idx -> list of dicts (flow_id, flow_name, compartment, location, amount, unit, is_long_term, exchange)
    biosphere_by_proc: dict[int, list[dict[str, Any]]]
    # Process reference flow metadata (is_waste_treatment, ref_amount, ref_unit, ref_flow_id)
    ref_meta: dict[str, dict[str, Any]]
    resolved_parameters: dict[str, float]
    unlinked_exchanges: list[dict[str, Any]] = field(default_factory=list)
    formula_warnings: list[str] = field(default_factory=list)


def _location_fallback_chain(loc: str) -> list[str]:
    loc = (loc or "GLO").strip()
    chain = [loc]
    if "-" in loc:
        chain.append(loc.split("-")[0])
    if "RoW" not in chain:
        chain.append("RoW")
    if "GLO" not in chain:
        chain.append("GLO")
    return chain


def _is_link_within_boundary(
    boundary: SystemBoundary,
    caller_proc: dict[str, Any],
    provider_proc: dict[str, Any],
    is_avoided: bool,
) -> bool:
    """Return True if a technosphere link is included under the selected ISO/EN 15804 system boundary."""
    if boundary == SystemBoundary.CRADLE_TO_CRADLE:
        return True
    # Avoided-product credits belong to Module D (beyond the system boundary in EN 15804)
    if is_avoided:
        return False

    prov_stage = provider_proc.get("stage", "A1-A3") or "A1-A3"
    caller_is_bg = bool(caller_proc.get("is_readonly", False))
    prov_is_bg = bool(provider_proc.get("is_readonly", False))

    if boundary == SystemBoundary.CRADLE_TO_GRAVE:
        return prov_stage != "D"
    if boundary == SystemBoundary.CRADLE_TO_SITE:
        return prov_stage not in ("B1-B7", "C1-C4", "D")
    if boundary == SystemBoundary.CRADLE_TO_GATE:
        if prov_stage in ("B1-B7", "C1-C4", "D"):
            return False
        # Cut off foreground downstream distribution (A4-A5), while preserving internal upstream
        # raw-material transport inside read-only background A1-A3 datasets
        if prov_stage == "A4-A5" and not caller_is_bg:
            return False
        return True
    if boundary == SystemBoundary.GATE_TO_GATE:
        if prov_is_bg:
            return False
        return prov_stage not in ("A4-A5", "B1-B7", "C1-C4", "D")
    return True


def _compute_allocation_factor(proc: dict[str, Any], alloc_method: AllocationMethod, ref_ex: dict[str, Any]) -> float:
    """Compute allocation fraction (0 < alpha <= 1) for a multi-output process."""
    if alloc_method in (AllocationMethod.NONE, AllocationMethod.SUBSTITUTION):
        return 1.0

    # Identify all co-product outputs (non-avoided PRODUCT OUTPUTs)
    co_products = [
        ex
        for ex in proc.get("exchanges", [])
        if ex.get("flow_type") == FlowType.PRODUCT.value
        and ex.get("direction") == Direction.OUTPUT.value
        and not ex.get("is_avoided", False)
    ]
    if len(co_products) <= 1:
        return 1.0

    if alloc_method == AllocationMethod.CAUSAL:
        af = ref_ex.get("allocation_factor")
        return float(af) if af is not None and 0.0 < float(af) <= 1.0 else 1.0

    if alloc_method == AllocationMethod.ECONOMIC:
        weights = [abs(float(ex["amount"])) * float(ex.get("price_per_unit") or 1.0) for ex in co_products]
    elif alloc_method == AllocationMethod.PHYSICAL_ENERGY:
        weights = [abs(float(ex["amount"])) * float(ex.get("energy_per_unit") or 1.0) for ex in co_products]
    else:  # PHYSICAL_MASS
        weights = [abs(float(ex["amount"])) * float(ex.get("mass_per_unit") or 1.0) for ex in co_products]

    total = sum(weights)
    if total <= 0:
        return 1.0
    for ex, w in zip(co_products, weights):
        if ex["id"] == ref_ex["id"]:
            return w / total
    return 1.0


def build_lci_system(
    composed_processes: dict[str, dict[str, Any]],
    flows_map: dict[str, dict[str, Any]],
    global_params: list[dict[str, Any]],
    project_params: list[dict[str, Any]],
    parameter_overrides: Optional[Mapping[str, float]] = None,
    allocation_override: Optional[AllocationMethod] = None,
    sampled_amounts: Optional[Mapping[str, float]] = None,
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE,
) -> CompiledSystem:
    """Compile layered processes into square technosphere A and regionalized biosphere B."""
    resolved_params = resolve_parameter_hierarchy(
        global_params=global_params,
        project_params=project_params,
        overrides=parameter_overrides,
    )

    process_ids = sorted(composed_processes.keys())
    process_index = {pid: idx for idx, pid in enumerate(process_ids)}

    # Index reference outputs/inputs for auto-provider linking
    providers_by_flow: dict[str, list[tuple[str, str]]] = {}  # flow_id -> [(proc_id, location)]
    ref_meta: dict[str, dict[str, Any]] = {}

    for pid in process_ids:
        proc = composed_processes[pid]
        ref_ex = next((e for e in proc["exchanges"] if e.get("is_reference")), None)
        if ref_ex is None and proc["exchanges"]:
            ref_ex = proc["exchanges"][0]
        if ref_ex is None:
            ref_meta[pid] = {
                "is_waste_treatment": False,
                "ref_amount": 1.0,
                "ref_unit": "item",
                "ref_flow_id": "",
                "ref_exchange": None,
            }
            continue
        is_waste_treat = (
            ref_ex.get("flow_type") == FlowType.WASTE.value
            and ref_ex.get("direction") == Direction.INPUT.value
        )
        ref_meta[pid] = {
            "is_waste_treatment": is_waste_treat,
            "ref_amount": float(ref_ex.get("amount", 1.0)) or 1.0,
            "ref_unit": ref_ex.get("unit", "kg"),
            "ref_flow_id": ref_ex["flow_id"],
            "ref_exchange": ref_ex,
        }
        providers_by_flow.setdefault(ref_ex["flow_id"], []).append((pid, proc.get("location", "GLO")))

    def _resolve_provider(ex: dict[str, Any], proc_location: str) -> Optional[str]:
        explicit = ex.get("default_provider_id")
        if explicit and explicit in process_index:
            return explicit
        cands = providers_by_flow.get(ex["flow_id"], [])
        if not cands:
            return None
        by_loc = {loc: pid for pid, loc in cands}
        for loc in _location_fallback_chain(proc_location):
            if loc in by_loc:
                return by_loc[loc]
        return cands[0][0]

    a_entries: list[tuple[int, int, float]] = []
    tech_edges: dict[int, list[dict[str, Any]]] = {i: [] for i in range(len(process_ids))}
    biosphere_by_proc: dict[int, list[dict[str, Any]]] = {i: [] for i in range(len(process_ids))}
    unlinked: list[dict[str, Any]] = []
    formula_warnings: list[str] = []

    for col_idx, pid in enumerate(process_ids):
        proc = composed_processes[pid]
        meta = ref_meta[pid]
        ref_ex = meta["ref_exchange"]

        # Diagonal entry A[col, col]
        ref_amount = meta["ref_amount"]
        if ref_ex is not None:
            if sampled_amounts and ref_ex["id"] in sampled_amounts:
                ref_amount = sampled_amounts[ref_ex["id"]]
            elif ref_ex.get("formula"):
                try:
                    ref_amount = evaluate_formula(ref_ex["formula"], resolved_params)
                except FormulaError as exc:
                    formula_warnings.append(f"{proc['name']}: {exc}")

        diag_sign = -1.0 if meta["is_waste_treatment"] else 1.0
        a_entries.append((col_idx, col_idx, diag_sign * ref_amount))

        # Allocation factor for multi-output processes
        eff_alloc = allocation_override or AllocationMethod(proc.get("allocation_method", "NONE"))
        alloc_factor = _compute_allocation_factor(proc, eff_alloc, ref_ex) if ref_ex else 1.0

        for ex in proc["exchanges"]:
            if ref_ex is not None and ex["id"] == ref_ex["id"]:
                continue

            # Evaluate amount (sampled override -> formula -> static amount)
            raw_amount = float(ex.get("amount", 0.0))
            if sampled_amounts and ex["id"] in sampled_amounts:
                raw_amount = float(sampled_amounts[ex["id"]])
            elif ex.get("formula"):
                try:
                    raw_amount = evaluate_formula(ex["formula"], resolved_params)
                except FormulaError as exc:
                    formula_warnings.append(f"{proc['name']} ({ex.get('flow_name', ex['flow_id'])}): {exc}")

            eff_amount = raw_amount * alloc_factor
            ftype = ex.get("flow_type", FlowType.PRODUCT.value)
            direction = ex.get("direction", Direction.INPUT.value)
            is_avoided = bool(ex.get("is_avoided", False))

            if ftype == FlowType.ELEMENTARY.value:
                f_info = flows_map.get(ex["flow_id"], {})
                target_unit = f_info.get("unit", ex.get("unit", "kg"))
                try:
                    conv = conversion_factor(ex.get("unit", target_unit), target_unit)
                except ValueError:
                    conv = 1.0
                biosphere_by_proc[col_idx].append(
                    {
                        "flow_id": ex["flow_id"],
                        "flow_name": f_info.get("name", ex.get("flow_name", ex["flow_id"])),
                        "compartment": f_info.get("compartment", ex.get("compartment", "")),
                        "sub_compartment": f_info.get("sub_compartment", ex.get("sub_compartment", "")),
                        "is_long_term": bool(f_info.get("is_long_term", ex.get("is_long_term", False))),
                        "location": proc.get("location", "GLO"),
                        "amount": eff_amount * conv,
                        "unit": target_unit,
                        "direction": direction,
                        "exchange": ex,
                    }
                )
                continue

            # Technosphere exchange (PRODUCT or WASTE)
            # Non-avoided co-product outputs of a multi-output process are already handled by allocation
            if (
                ftype == FlowType.PRODUCT.value
                and direction == Direction.OUTPUT.value
                and not is_avoided
            ):
                if eff_alloc == AllocationMethod.SUBSTITUTION and ex.get("default_provider_id"):
                    is_avoided = True
                else:
                    continue

            prov_id = _resolve_provider(ex, proc.get("location", "GLO"))
            if prov_id is None:
                unlinked.append(
                    {
                        "process_id": pid,
                        "process_name": proc["name"],
                        "exchange_id": ex["id"],
                        "flow_id": ex["flow_id"],
                        "flow_name": ex.get("flow_name", ex["flow_id"]),
                        "direction": direction,
                        "amount": eff_amount,
                        "unit": ex.get("unit", "kg"),
                    }
                )
                continue

            if not _is_link_within_boundary(system_boundary, proc, composed_processes[prov_id], is_avoided):
                continue

            prov_idx = process_index[prov_id]
            prov_unit = ref_meta[prov_id]["ref_unit"]
            try:
                conv = conversion_factor(ex.get("unit", prov_unit), prov_unit)
            except ValueError:
                conv = 1.0
            q = eff_amount * conv

            # Heijungs & Suh sign convention:
            # - PRODUCT INPUT: A[prov, col] = -q  => s_prov = +q * s_col
            # - PRODUCT OUTPUT (avoided / substitution): A[prov, col] = +q => s_prov = -q * s_col (credit)
            # - WASTE OUTPUT (sent to waste treatment whose A[prov,prov] = -1): A[prov, col] = +q => s_prov = +q * s_col
            # - WASTE INPUT (avoided waste treatment): A[prov, col] = -q => s_prov = -q * s_col
            if ftype == FlowType.WASTE.value:
                signed_val = +q if direction == Direction.OUTPUT.value else -q
            else:
                signed_val = +q if (direction == Direction.OUTPUT.value or is_avoided) else -q

            a_entries.append((prov_idx, col_idx, signed_val))
            tech_edges[col_idx].append(
                {
                    "provider_idx": prov_idx,
                    "provider_id": prov_id,
                    "signed_coeff": signed_val,
                    "amount": q,
                    "unit": prov_unit,
                    "flow_id": ex["flow_id"],
                    "flow_name": ex.get("flow_name", ex["flow_id"]),
                    "is_avoided": is_avoided,
                    "flow_type": ftype,
                }
            )

    return CompiledSystem(
        process_ids=process_ids,
        process_index=process_index,
        processes=composed_processes,
        a_entries=a_entries,
        tech_edges=tech_edges,
        biosphere_by_proc=biosphere_by_proc,
        ref_meta=ref_meta,
        resolved_parameters=resolved_params,
        unlinked_exchanges=unlinked,
        formula_warnings=formula_warnings,
    )
