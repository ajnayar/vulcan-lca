"""openLCA JSON-LD (.zip / .json) bulk streaming importer for LCI databases and LCIA Method Packs.

Supports:
- Federal LCA Commons / USLCI JSON-LD archives
- Agribalyse 3.2 Core JSON-LD archives
- Official openLCA Nexus LCIA Methods Packs (including flows/, locations/, lcia_categories/, nw_sets/)
- Single-file JSON-LD processes or methods
"""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from typing import Any, Callable, Optional

from app.db.manager import LayeredWorkspaceManager
from app.importers.flow_mapper import FlowMapper


def _resolve_loc(loc_obj: Any, loc_map: dict[str, str]) -> str:
    if isinstance(loc_obj, dict):
        lid = loc_obj.get("@id") or loc_obj.get("id")
        if lid and lid in loc_map:
            return loc_map[lid]
        return str(loc_obj.get("code") or loc_obj.get("name") or "GLO")
    if isinstance(loc_obj, str):
        return loc_map.get(loc_obj, loc_obj or "GLO")
    return "GLO"


def _parse_olca_process(
    obj: dict[str, Any],
    flow_defs: dict[str, dict[str, Any]],
    loc_map: dict[str, str],
    mapper: FlowMapper,
) -> dict[str, Any]:
    pid = obj.get("@id") or obj.get("id") or f"olca-{uuid.uuid4().hex[:8]}"
    name = obj.get("name", "Imported openLCA Process")
    loc = _resolve_loc(obj.get("location"), loc_map)
    cat = obj.get("category") or "openLCA JSON-LD"
    if isinstance(cat, dict):
        cat = cat.get("name", "openLCA JSON-LD")

    exchanges = []
    for ex in obj.get("exchanges", []):
        flow_ref = ex.get("flow") or {}
        f_ref_id = flow_ref.get("@id") or flow_ref.get("id")
        flow = {**flow_defs.get(f_ref_id, {}), **flow_ref} if f_ref_id else flow_ref

        fname = flow.get("name", "Flow")
        raw_ft = (flow.get("flowType") or "PRODUCT_FLOW").upper()
        is_input = bool(ex.get("isInput", True))
        direction = "INPUT" if is_input else "OUTPUT"
        unit_obj = ex.get("unit") or {}
        unit = unit_obj.get("name", "kg") if isinstance(unit_obj, dict) else str(unit_obj or "kg")
        amt = float(ex.get("amount", 0.0))
        is_ref = bool(ex.get("isQuantitativeReference", False))
        is_avoided = bool(ex.get("isAvoidedProduct", False))

        if "ELEMENTARY" in raw_ft:
            comp_str = flow.get("category", "")
            if isinstance(comp_str, dict):
                comp_str = comp_str.get("name", "")
            parts = str(comp_str).split("/")
            comp = parts[-2] if len(parts) >= 2 else (parts[0] if parts else "")
            sub = parts[-1] if len(parts) >= 2 else ""
            fid, conv = mapper.resolve_elementary(fname, comp, sub, unit, flow.get("cas", ""))
            ftype = "ELEMENTARY"
            amt = amt * conv
            provider_id = None
        else:
            ftype = "WASTE" if "WASTE" in raw_ft else "PRODUCT"
            fid = mapper.ensure_product_flow(fname, unit, flow_type=ftype)
            dp = ex.get("defaultProvider") or {}
            provider_id = dp.get("@id") or dp.get("id") if isinstance(dp, dict) else None

        exchanges.append(
            {
                "id": f"{pid}-ex-{ex['internalId']}" if ex.get("internalId") is not None else f"ex-{uuid.uuid4().hex[:8]}",
                "flow_id": fid,
                "flow_type": ftype,
                "direction": direction,
                "amount": amt,
                "formula": ex.get("amountFormula", ""),
                "unit": unit,
                "is_reference": is_ref,
                "is_avoided": is_avoided,
                "default_provider_id": provider_id,
                "comment": ex.get("description", ""),
            }
        )

    if exchanges and not any(e["is_reference"] for e in exchanges):
        exchanges[0]["is_reference"] = True

    return {
        "id": pid,
        "name": name,
        "category": str(cat),
        "location": loc,
        "stage": "A1-A3",
        "description": obj.get("description", "Imported via openLCA JSON-LD"),
        "exchanges": exchanges,
    }


def _parse_olca_method(
    obj: dict[str, Any],
    cat_map: dict[str, dict[str, Any]],
    flow_defs: dict[str, dict[str, Any]],
    loc_map: dict[str, str],
    nw_map: dict[str, dict[str, Any]],
    mapper: FlowMapper,
) -> dict[str, Any]:
    mid = obj.get("@id") or obj.get("id") or f"olca-method-{uuid.uuid4().hex[:6]}"

    # Extract first available Normalization & Weighting set if attached
    nf_by_cat: dict[str, float] = {}
    wf_by_cat: dict[str, float] = {}
    ss_unit = "Pt"
    for nw_ref in obj.get("nwSets", []):
        nwid = nw_ref.get("@id") or nw_ref.get("id")
        nw_obj = nw_map.get(nwid, nw_ref) if nwid else nw_ref
        if nw_obj.get("weightedScoreUnit"):
            ss_unit = nw_obj["weightedScoreUnit"]
        for f in nw_obj.get("factors", []):
            ic = f.get("impactCategory") or {}
            icid = ic.get("@id") or ic.get("id")
            if not icid:
                continue
            if f.get("normalisationFactor") is not None:
                nf_by_cat[icid] = float(f["normalisationFactor"])
            if f.get("weightingFactor") is not None:
                wf_by_cat[icid] = float(f["weightingFactor"])
        if nf_by_cat or wf_by_cat:
            break

    cats = []
    for ref in obj.get("impactCategories", []):
        cid = ref.get("@id") or ref.get("id")
        cat_obj = cat_map.get(cid, ref)
        factors = []
        for f in cat_obj.get("impactFactors", []):
            flow_ref = f.get("flow") or {}
            f_ref_id = flow_ref.get("@id") or flow_ref.get("id")
            flow = {**flow_defs.get(f_ref_id, {}), **flow_ref} if f_ref_id else flow_ref
            fname = flow.get("name", "")
            comp = str(flow.get("category", ""))
            unit_obj = f.get("unit") or {}
            u_name = unit_obj.get("name", "kg") if isinstance(unit_obj, dict) else "kg"
            fid, conv = mapper.resolve_elementary(fname, comp, "", u_name, flow.get("cas", ""))
            loc = _resolve_loc(f.get("location"), loc_map)
            is_lt = "long-term" in comp.lower() or "long term" in fname.lower()
            factors.append({"flow_id": fid, "location": loc, "value": float(f.get("value", 0.0)) * conv, "is_long_term": is_lt})

        cat_id = cid or f"{mid}-cat-{len(cats)}"
        cats.append(
            {
                "id": cat_id,
                "name": cat_obj.get("name", "Impact Category"),
                "short_name": cat_obj.get("name", "Category")[:22],
                "unit": cat_obj.get("refUnit") or cat_obj.get("referenceUnitName") or "unit",
                "damage_area": "Midpoint",
                "normalization_factor": nf_by_cat.get(cat_id),
                "weighting_factor": wf_by_cat.get(cat_id),
                "factors": factors,
            }
        )

    return {
        "id": mid,
        "name": obj.get("name", "Imported openLCA LCIA Method"),
        "version": obj.get("version", "1.0"),
        "group": "CUSTOM",
        "level": "COMBINED" if (nf_by_cat or wf_by_cat) else "MIDPOINT",
        "geographic_focus": "Global",
        "has_normalization": bool(nf_by_cat),
        "has_weighting": bool(wf_by_cat),
        "single_score_unit": ss_unit,
        "description": obj.get("description", "Imported from openLCA JSON-LD"),
        "categories": cats,
    }


def import_olca_jsonld(
    manager: LayeredWorkspaceManager,
    raw_bytes: bytes,
    filename: str,
    target_project_id: Optional[str] = None,
    library_name: Optional[str] = None,
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> dict[str, Any]:
    """Import openLCA JSON-LD (.zip package or standalone .json) with bulk streaming progress."""
    mapper = FlowMapper(manager, "openLCA JSON-LD")
    proc_objs: list[dict[str, Any]] = []
    method_objs: list[dict[str, Any]] = []
    cat_map: dict[str, dict[str, Any]] = {}
    flow_defs: dict[str, dict[str, Any]] = {}
    loc_map: dict[str, str] = {}
    nw_map: dict[str, dict[str, Any]] = {}

    def _classify(data: Any) -> None:
        items = data if isinstance(data, list) else [data]
        for obj in items:
            if not isinstance(obj, dict):
                continue
            otype = obj.get("@type", "")
            oid = obj.get("@id") or obj.get("id")
            if otype == "Flow" and oid:
                flow_defs[oid] = obj
            elif otype == "Location" and oid:
                loc_map[oid] = str(obj.get("code") or obj.get("name") or "GLO")
            elif otype == "NwSet" and oid:
                nw_map[oid] = obj
            elif otype == "Process" or ("exchanges" in obj and "impactCategories" not in obj):
                proc_objs.append(obj)
            elif otype == "ImpactMethod" or "impactCategories" in obj:
                method_objs.append(obj)
            elif otype == "ImpactCategory" or "impactFactors" in obj:
                if oid:
                    cat_map[oid] = obj

    if progress_cb:
        progress_cb(5.0, f"Reading {filename}...")

    if filename.lower().endswith(".zip") or zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            members = [m for m in zf.namelist() if m.lower().endswith(".json") and not m.startswith("__MACOSX")]
            total_m = max(1, len(members))
            for idx, member in enumerate(members):
                try:
                    _classify(json.loads(zf.read(member).decode("utf-8")))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    continue
                if progress_cb and (idx % max(1, total_m // 15) == 0 or idx == total_m - 1):
                    progress_cb(5.0 + ((idx + 1) / total_m) * 40.0, f"Parsed {idx + 1}/{total_m} JSON-LD files")
    else:
        _classify(json.loads(raw_bytes.decode("utf-8")))

    if progress_cb:
        progress_cb(48.0, f"Mapping {len(proc_objs)} processes & {len(method_objs)} LCIA methods...")

    parsed_procs = [_parse_olca_process(p, flow_defs, loc_map, mapper) for p in proc_objs]
    lib_id: Optional[str] = None
    if parsed_procs:
        if library_name:
            lib_id = f"lib-olca-{uuid.uuid4().hex[:6]}"
            db_path = manager.create_library(lib_id, library_name, "1.0", "OPENLCA-JSONLD", f"Imported from {filename}")
            manager.bulk_upsert_processes(db_path, parsed_procs, library_id=lib_id, progress_cb=progress_cb)
            if target_project_id:
                manager.link_library_to_project(target_project_id, lib_id)
        elif target_project_id:
            proj_path = manager.get_project_path(target_project_id)
            if not proj_path:
                raise KeyError(f"Project '{target_project_id}' not found")
            for idx, p in enumerate(parsed_procs):
                p["canvas_x"] = 140 + (idx % 4) * 280
                p["canvas_y"] = 140 + (idx // 4) * 160
            manager.bulk_upsert_processes(proj_path, parsed_procs, library_id=None, progress_cb=progress_cb)

    imported_methods = []
    for idx, m_obj in enumerate(method_objs):
        parsed_m = _parse_olca_method(m_obj, cat_map, flow_defs, loc_map, nw_map, mapper)
        manager.upsert_lcia_method(parsed_m)
        imported_methods.append(parsed_m["id"])
        if progress_cb and method_objs:
            progress_cb(85.0 + ((idx + 1) / len(method_objs)) * 14.0, f"Saved LCIA method {idx + 1}/{len(method_objs)}")

    if progress_cb:
        progress_cb(100.0, "Import completed")

    return {
        "format": "openLCA JSON-LD",
        "filename": filename,
        "processes_imported": len(parsed_procs),
        "methods_imported": len(imported_methods),
        "auto_mapped_flows": mapper.auto_mapped_count,
        "unmapped_flows": mapper.unmapped_count,
        "library_id": lib_id,
        "process_ids": [p["id"] for p in parsed_procs],
        "method_ids": imported_methods,
    }
