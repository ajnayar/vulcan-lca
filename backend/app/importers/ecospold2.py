"""EcoSpold2 (ecoinvent v3.x .spold / .xml / .zip) importer for VU.LCA.N."""

from __future__ import annotations

import io
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Optional

from app.db.manager import LayeredWorkspaceManager
from app.importers.flow_mapper import FlowMapper


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_child(elem: ET.Element, local_name: str) -> Optional[ET.Element]:
    for c in elem:
        if _strip_ns(c.tag) == local_name:
            return c
    return None


def _find_descendant(elem: ET.Element, local_name: str) -> Optional[ET.Element]:
    for c in elem.iter():
        if _strip_ns(c.tag) == local_name:
            return c
    return None


def _text(elem: Optional[ET.Element], default: str = "") -> str:
    return (elem.text or "").strip() if elem is not None and elem.text else default


def _parse_uncertainty(ex_elem: ET.Element, amount: float) -> dict[str, Any]:
    unc_el = _find_child(ex_elem, "uncertainty")
    if unc_el is None:
        return {"type": "NONE"}
    ped_el = _find_child(unc_el, "pedigreeMatrix")
    pedigree = None
    if ped_el is not None:
        pedigree = {
            "reliability": int(ped_el.attrib.get("reliability", 2)),
            "completeness": int(ped_el.attrib.get("completeness", 2)),
            "temporal": int(ped_el.attrib.get("temporalCorrelation", 2)),
            "geographical": int(ped_el.attrib.get("geographicalCorrelation", 2)),
            "technological": int(ped_el.attrib.get("furtherTechnologyCorrelation", 2)),
        }
    logn = _find_child(unc_el, "lognormal")
    if logn is not None:
        import math

        var = float(logn.attrib.get("varianceWithPedigreeUncertainty", logn.attrib.get("variance", "0.01")))
        gsd = math.exp(math.sqrt(max(0.0, var)))
        return {"type": "LOGNORMAL", "param1": amount, "param2": round(gsd, 4), "pedigree": pedigree}
    norm = _find_child(unc_el, "normal")
    if norm is not None:
        sd = float(norm.attrib.get("variance", "0.01")) ** 0.5
        return {"type": "NORMAL", "param1": amount, "param2": sd, "pedigree": pedigree}
    tri = _find_child(unc_el, "triangular")
    if tri is not None:
        return {
            "type": "TRIANGULAR",
            "param1": float(tri.attrib.get("minValue", amount * 0.8)),
            "param2": float(tri.attrib.get("mostLikelyValue", amount)),
            "param3": float(tri.attrib.get("maxValue", amount * 1.2)),
            "pedigree": pedigree,
        }
    return {"type": "NONE", "pedigree": pedigree}


def _parse_single_spold(xml_bytes: bytes, mapper: FlowMapper) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_bytes)
    datasets = [el for el in root.iter() if _strip_ns(el.tag) in ("activityDataset", "childActivityDataset")]
    if not datasets:
        datasets = [root]

    processes: list[dict[str, Any]] = []
    for ds in datasets:
        act = _find_descendant(ds, "activity")
        act_id = act.attrib.get("id") if act is not None else f"eco-{uuid.uuid4().hex[:8]}"
        act_name = _text(_find_child(act, "activityName")) if act is not None else "Imported EcoSpold2 Activity"
        geo = _find_descendant(ds, "geography")
        loc = _text(_find_child(geo, "shortname"), "GLO") if geo is not None else "GLO"

        exchanges: list[dict[str, Any]] = []
        flow_data = _find_descendant(ds, "flowData")
        if flow_data is not None:
            for child in flow_data:
                tag = _strip_ns(child.tag)
                if tag == "intermediateExchange":
                    ex_id = child.attrib.get("id") or f"ex-{uuid.uuid4().hex[:8]}"
                    amt = float(child.attrib.get("amount", "0"))
                    name = _text(_find_child(child, "name"), "Intermediate Product")
                    unit = _text(_find_child(child, "unitName"), "kg")
                    out_group = _text(_find_child(child, "outputGroup"))
                    in_group = _text(_find_child(child, "inputGroup"))
                    is_ref = out_group == "0"
                    direction = "OUTPUT" if out_group else "INPUT"
                    ftype = "WASTE" if (amt < 0 and out_group == "0") or in_group == "3" else "PRODUCT"
                    flow_id = mapper.ensure_product_flow(name, unit, flow_type=ftype)
                    provider_id = child.attrib.get("activityLinkId") or None

                    # Extract price property if present
                    price = None
                    for prop in child:
                        if _strip_ns(prop.tag) == "property" and "price" in _text(_find_child(prop, "name")).lower():
                            price = float(prop.attrib.get("amount", "0") or 0)

                    exchanges.append(
                        {
                            "id": ex_id,
                            "flow_id": flow_id,
                            "flow_type": ftype,
                            "direction": direction,
                            "amount": abs(amt),
                            "unit": unit,
                            "is_reference": is_ref,
                            "is_avoided": False,
                            "default_provider_id": provider_id,
                            "price_per_unit": price,
                            "uncertainty": _parse_uncertainty(child, abs(amt)),
                            "comment": "Imported from EcoSpold2",
                        }
                    )
                elif tag == "elementaryExchange":
                    ex_id = child.attrib.get("id") or f"ex-{uuid.uuid4().hex[:8]}"
                    amt = float(child.attrib.get("amount", "0"))
                    name = _text(_find_child(child, "name"), "Elementary Flow")
                    unit = _text(_find_child(child, "unitName"), "kg")
                    cas = child.attrib.get("casNumber", "")
                    comp_el = _find_child(child, "compartment")
                    comp = _text(_find_child(comp_el, "compartment")) if comp_el is not None else ""
                    subcomp = _text(_find_child(comp_el, "subcompartment")) if comp_el is not None else ""
                    in_group = _text(_find_child(child, "inputGroup"))
                    direction = "INPUT" if in_group else "OUTPUT"
                    flow_id, conv = mapper.resolve_elementary(name, comp, subcomp, unit, cas)
                    exchanges.append(
                        {
                            "id": ex_id,
                            "flow_id": flow_id,
                            "flow_type": "ELEMENTARY",
                            "direction": direction,
                            "amount": amt * conv,
                            "unit": unit,
                            "is_reference": False,
                            "uncertainty": _parse_uncertainty(child, amt * conv),
                        }
                    )

        if exchanges and not any(e["is_reference"] for e in exchanges):
            exchanges[0]["is_reference"] = True

        processes.append(
            {
                "id": act_id,
                "name": act_name,
                "category": "EcoSpold2 / ecoinvent",
                "location": loc,
                "stage": "A1-A3",
                "description": f"Imported from EcoSpold2 ({loc})",
                "exchanges": exchanges,
            }
        )
    return processes


def import_ecospold2(
    manager: LayeredWorkspaceManager,
    raw_bytes: bytes,
    filename: str,
    target_project_id: Optional[str] = None,
    library_name: Optional[str] = None,
    progress_cb: Optional[Any] = None,
) -> dict[str, Any]:
    """Import EcoSpold2 .spold, .xml, or .zip archive into a Reference Library or Project Foreground."""
    mapper = FlowMapper(manager, "EcoSpold2 (ecoinvent)")
    all_procs: list[dict[str, Any]] = []

    if filename.lower().endswith(".zip") or zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            members = [m for m in zf.namelist() if m.lower().endswith((".spold", ".xml")) and not m.startswith("__MACOSX")]
            total_m = max(1, len(members))
            for idx, member in enumerate(members):
                all_procs.extend(_parse_single_spold(zf.read(member), mapper))
                if progress_cb and (idx % max(1, total_m // 15) == 0 or idx == total_m - 1):
                    progress_cb(5.0 + ((idx + 1) / total_m) * 50.0, f"Parsed {idx + 1}/{total_m} EcoSpold2 datasets")
    else:
        all_procs.extend(_parse_single_spold(raw_bytes, mapper))

    lib_id: Optional[str] = None
    if library_name:
        lib_id = f"lib-eco-{uuid.uuid4().hex[:6]}"
        db_path: Path = manager.create_library(
            lib_id=lib_id,
            name=library_name,
            version="3.x",
            source_format="ECOSPOLD2",
            description=f"Imported EcoSpold2 library from {filename}",
            is_readonly=True,
        )
        manager.bulk_upsert_processes(db_path, all_procs, library_id=lib_id, progress_cb=progress_cb)
        if target_project_id:
            manager.link_library_to_project(target_project_id, lib_id)
    elif target_project_id:
        proj_path = manager.get_project_path(target_project_id)
        if not proj_path:
            raise KeyError(f"Project '{target_project_id}' not found")
        for idx, p in enumerate(all_procs):
            p["canvas_x"] = 120 + (idx % 4) * 280
            p["canvas_y"] = 120 + (idx // 4) * 160
        manager.bulk_upsert_processes(proj_path, all_procs, library_id=None, progress_cb=progress_cb)

    if progress_cb:
        progress_cb(100.0, "Import completed")

    return {
        "format": "EcoSpold2",
        "filename": filename,
        "processes_imported": len(all_procs),
        "methods_imported": 0,
        "auto_mapped_flows": mapper.auto_mapped_count,
        "unmapped_flows": mapper.unmapped_count,
        "library_id": lib_id,
        "process_ids": [p["id"] for p in all_procs],
    }
