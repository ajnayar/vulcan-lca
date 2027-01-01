"""ILCD / EN 15804 EPD XML (.xml / .zip) importer for VU.LCA.N."""

from __future__ import annotations

import io
import uuid
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Optional

from app.db.manager import LayeredWorkspaceManager
from app.importers.flow_mapper import FlowMapper


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_first(elem: ET.Element, name: str) -> Optional[ET.Element]:
    for c in elem.iter():
        if _local(c.tag) == name:
            return c
    return None


def _parse_ilcd_xml(xml_bytes: bytes, mapper: FlowMapper) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_bytes)
    uuid_el = _find_first(root, "UUID")
    base_name = _find_first(root, "baseName")
    loc_el = _find_first(root, "locationOfOperationSupplyOrProduction")

    proc_id = (uuid_el.text or "").strip() if uuid_el is not None and uuid_el.text else f"ilcd-{uuid.uuid4().hex[:8]}"
    proc_name = (base_name.text or "").strip() if base_name is not None and base_name.text else "Imported ILCD / EPD Process"
    loc = loc_el.attrib.get("location", "GLO") if loc_el is not None else "GLO"

    ref_ids: set[str] = set()
    qref = _find_first(root, "quantitativeReference")
    if qref is not None:
        for c in qref.iter():
            if _local(c.tag) == "referenceToReferenceFlow" and c.text:
                ref_ids.add(c.text.strip())

    exchanges = []
    for ex_el in root.iter():
        if _local(ex_el.tag) != "exchange":
            continue
        internal_id = ex_el.attrib.get("dataSetInternalID", "")
        ref_flow = _find_first(ex_el, "referenceToFlowDataSet")
        fname = "ILCD Flow"
        if ref_flow is not None:
            sd = _find_first(ref_flow, "shortDescription")
            if sd is not None and sd.text:
                fname = sd.text.strip()
        dir_el = _find_first(ex_el, "exchangeDirection")
        direction = "INPUT" if (dir_el is not None and (dir_el.text or "").strip().lower() == "input") else "OUTPUT"
        amt_el = _find_first(ex_el, "meanAmount")
        if amt_el is None:
            amt_el = _find_first(ex_el, "resultingAmount")
        amt = float((amt_el.text or "0").strip()) if amt_el is not None and amt_el.text else 0.0
        is_ref = internal_id in ref_ids

        # Detect elementary vs product flow from exchange metadata
        f_type_hint = (ref_flow.attrib.get("type", "") if ref_flow is not None else "").lower()
        comp_hint = ""
        if "air" in fname.lower() or "carbon dioxide" in fname.lower() or "methane" in fname.lower() or "sulfur dioxide" in fname.lower():
            comp_hint = "Air"
        elif "water" in fname.lower() or "nitrate" in fname.lower() or "phosphate" in fname.lower():
            comp_hint = "Water"

        if not is_ref and ("elementary" in f_type_hint or comp_hint):
            fid, conv = mapper.resolve_elementary(fname, comp_hint, "", "kg")
            ftype = "ELEMENTARY"
            amt = amt * conv
        else:
            ftype = "PRODUCT"
            fid = mapper.ensure_product_flow(fname, "kg", flow_type=ftype)

        exchanges.append(
            {
                "id": f"ex-{uuid.uuid4().hex[:8]}",
                "flow_id": fid,
                "flow_type": ftype,
                "direction": direction,
                "amount": amt,
                "unit": "kg",
                "is_reference": is_ref,
            }
        )

    if exchanges and not any(e["is_reference"] for e in exchanges):
        exchanges[0]["is_reference"] = True

    return [
        {
            "id": proc_id,
            "name": proc_name,
            "category": "ILCD / EN 15804 EPD",
            "location": loc,
            "stage": "A1-A3",
            "description": "Imported from ILCD / EPD XML",
            "exchanges": exchanges,
        }
    ]


def import_ilcd_xml(
    manager: LayeredWorkspaceManager,
    raw_bytes: bytes,
    filename: str,
    target_project_id: Optional[str] = None,
    library_name: Optional[str] = None,
) -> dict[str, Any]:
    """Import ILCD / EN 15804 EPD XML or ZIP archive."""
    mapper = FlowMapper(manager, "ILCD / EPD XML")
    all_procs: list[dict[str, Any]] = []

    if filename.lower().endswith(".zip") or zipfile.is_zipfile(io.BytesIO(raw_bytes)):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
            for member in zf.namelist():
                if member.lower().endswith(".xml") and not member.startswith("__MACOSX"):
                    all_procs.extend(_parse_ilcd_xml(zf.read(member), mapper))
    else:
        all_procs.extend(_parse_ilcd_xml(raw_bytes, mapper))

    lib_id: Optional[str] = None
    if library_name:
        lib_id = f"lib-ilcd-{uuid.uuid4().hex[:6]}"
        db_path = manager.create_library(lib_id, library_name, "1.0", "ILCD-XML", f"Imported from {filename}")
        for p in all_procs:
            manager.upsert_process(db_path, p, library_id=lib_id)
        if target_project_id:
            manager.link_library_to_project(target_project_id, lib_id)
    elif target_project_id:
        proj_path = manager.get_project_path(target_project_id)
        if not proj_path:
            raise KeyError(f"Project '{target_project_id}' not found")
        for idx, p in enumerate(all_procs):
            p["canvas_x"] = 180 + (idx % 4) * 280
            p["canvas_y"] = 180 + (idx // 4) * 160
            manager.upsert_process(proj_path, p, library_id=None)

    return {
        "format": "ILCD / EPD XML",
        "filename": filename,
        "processes_imported": len(all_procs),
        "methods_imported": 0,
        "auto_mapped_flows": mapper.auto_mapped_count,
        "unmapped_flows": mapper.unmapped_count,
        "library_id": lib_id,
        "process_ids": [p["id"] for p in all_procs],
    }
