"""openLCA JSON-LD (.zip / .json) importer for LCI processes and LCIA method packs."""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from typing import Any, Optional

from app.db.manager import LayeredWorkspaceManager
from app.importers.flow_mapper import FlowMapper


def _parse_olca_process(obj: dict[str, Any], mapper: FlowMapper) -> dict[str, Any]:
    pid = obj.get("@id") or obj.get("id") or f"olca-{uuid.uuid4().hex[:8]}"
    name = obj.get("name", "Imported openLCA Process")
    loc_obj = obj.get("location") or {}
    loc = loc_obj.get("code") or loc_obj.get("name") or "GLO" if isinstance(loc_obj, dict) else str(loc_obj or "GLO")
    cat = obj.get("category") or "openLCA JSON-LD"
    if isinstance(cat, dict):
        cat = cat.get("name", "openLCA JSON-LD")

    exchanges = []
    for ex in obj.get("exchanges", []):
        flow = ex.get("flow") or {}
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


def _parse_olca_method(obj: dict[str, Any], cat_map: dict[str, dict[str, Any]], mapper: FlowMapper) -> dict[str, Any]:
    mid = obj.get("@id") or obj.get("id") or f"olca-method-{uuid.uuid4().hex[:6]}"
    cats = []
    for ref in obj.get("impactCategories", []):
        cid = ref.get("@id") or ref.get("id")
        cat_obj = cat_map.get(cid, ref)
        factors = []
        for f in cat_obj.get("impactFactors", []):
            flow = f.get("flow") or {}
            fname = flow.get("name", "")
            comp = str(flow.get("category", ""))
            fid, conv = mapper.resolve_elementary(fname, comp, "", (f.get("unit") or {}).get("name", "kg"))
            loc_obj = f.get("location") or {}
            loc = loc_obj.get("code", "GLO") if isinstance(loc_obj, dict) else "GLO"
            factors.append({"flow_id": fid, "location": loc, "value": float(f.get("value", 0.0)) * conv})
        cats.append(
            {
                "id": cid or f"{mid}-cat-{len(cats)}",
                "name": cat_obj.get("name", "Impact Category"),
                "short_name": cat_obj.get("name", "Category")[:22],
                "unit": cat_obj.get("refUnit") or cat_obj.get("referenceUnitName") or "unit",
                "damage_area": "Midpoint",
                "factors": factors,
            }
        )
    return {
        "id": mid,
        "name": obj.get("name", "Imported openLCA LCIA Method"),
        "version": obj.get("version", "1.0"),
        "group": "CUSTOM",
        "level": "MIDPOINT",
        "geographic_focus": "Global",
        "description": obj.get("description", "Imported from openLCA JSON-LD"),
        "categories": cats,
    }


def import_olca_jsonld(
    manager: LayeredWorkspaceManager,
    raw_bytes: bytes,
    filename: str,
    target_project_id: Optional[str] = None,
    library_name: Optional[str] = None,
) -> dict[str, Any]:
    """Import openLCA JSON-LD (.zip package or standalone .json)."""
    mapper = FlowMapper(manager, "openLCA JSON-LD")
    proc_objs: list[dict[str, Any]] = []
    method_objs: list[dict[str, Any]] = []
    cat_map: dict[str, dict[str, Any]] = {}

    def _classify(data: Any) -> None:
        items = data if isinstance(data, list) else [data]
        for obj in items:
            if not isinstance(obj, dict):
                continue
            otype = obj.get("@type", "")
            if otype == "Process" or ("exchanges" in obj and "impactCategories" not in obj):
                proc_objs.append(obj)
            elif otype == "ImpactMethod" or "impactCategories" in obj:
                method_objs.append(obj)
            elif otype == "ImpactCategory" or "impactFactors" in obj:
                cid = obj.get("@id") or obj.get("id")
                if cid:
                    cat_map[cid] = obj

    if filename.lower().endswith(".zip") or zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            for member in zf.namelist():
                if member.lower().endswith(".json") and not member.startswith("__MACOSX"):
                    try:
                        _classify(json.loads(zf.read(member).decode("utf-8")))
                    except json.JSONDecodeError:
                        continue
    else:
        _classify(json.loads(raw_bytes.decode("utf-8")))

    parsed_procs = [_parse_olca_process(p, mapper) for p in proc_objs]
    lib_id: Optional[str] = None
    if parsed_procs:
        if library_name:
            lib_id = f"lib-olca-{uuid.uuid4().hex[:6]}"
            db_path = manager.create_library(lib_id, library_name, "1.0", "OPENLCA-JSONLD", f"Imported from {filename}")
            for p in parsed_procs:
                manager.upsert_process(db_path, p, library_id=lib_id)
            if target_project_id:
                manager.link_library_to_project(target_project_id, lib_id)
        elif target_project_id:
            proj_path = manager.get_project_path(target_project_id)
            if not proj_path:
                raise KeyError(f"Project '{target_project_id}' not found")
            for idx, p in enumerate(parsed_procs):
                p["canvas_x"] = 140 + (idx % 4) * 280
                p["canvas_y"] = 140 + (idx // 4) * 160
                manager.upsert_process(proj_path, p, library_id=None)

    imported_methods = []
    for m_obj in method_objs:
        parsed_m = _parse_olca_method(m_obj, cat_map, mapper)
        manager.upsert_lcia_method(parsed_m)
        imported_methods.append(parsed_m["id"])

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
