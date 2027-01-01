"""SimaPro CSV importer for LCI processes, parameters, and LCIA methods."""

from __future__ import annotations

import csv
import io
import uuid
from typing import Any, Optional

from app.db.manager import LayeredWorkspaceManager
from app.importers.flow_mapper import FlowMapper


def _detect_delimiter(text: str) -> str:
    first_lines = "\n".join(text.splitlines()[:15])
    if "CSV separator: Semicolon" in first_lines or first_lines.count(";") >= first_lines.count(","):
        return ";"
    return ","


def _parse_float(val: str) -> float:
    s = (val or "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def import_simapro_csv(
    manager: LayeredWorkspaceManager,
    raw_bytes: bytes,
    filename: str,
    target_project_id: Optional[str] = None,
    library_name: Optional[str] = None,
) -> dict[str, Any]:
    """Parse SimaPro CSV format into VU.LCA.N processes, exchanges, and parameters."""
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    delim = _detect_delimiter(text)
    reader = list(csv.reader(io.StringIO(text), delimiter=delim))
    mapper = FlowMapper(manager, "SimaPro CSV")

    processes: list[dict[str, Any]] = []
    imported_params: list[dict[str, Any]] = []
    current_proc: Optional[dict[str, Any]] = None
    section = ""

    for row in reader:
        if not row or all(not c.strip() for c in row):
            continue
        head = row[0].strip()

        if head == "Process":
            current_proc = {
                "id": f"sp-{uuid.uuid4().hex[:8]}",
                "name": "Unnamed SimaPro Process",
                "category": "SimaPro CSV",
                "location": "GLO",
                "stage": "A1-A3",
                "description": f"Imported from SimaPro CSV ({filename})",
                "exchanges": [],
            }
            section = "HEADER"
            continue

        if head == "End" and current_proc is not None:
            if current_proc["exchanges"] and not any(e["is_reference"] for e in current_proc["exchanges"]):
                current_proc["exchanges"][0]["is_reference"] = True
            processes.append(current_proc)
            current_proc = None
            section = ""
            continue

        if current_proc is None:
            continue

        known_sections = {
            "Products", "Avoided products", "Resources", "Materials/fuels",
            "Electricity/heat", "Emissions to air", "Emissions to water",
            "Emissions to soil", "Final waste flows", "Waste to treatment",
            "Input parameters", "Calculated parameters",
        }
        if head in known_sections:
            section = head
            continue

        if section == "HEADER":
            if head == "Process name" and len(row) > 1 and row[1].strip():
                current_proc["name"] = row[1].strip()
            elif head == "Category type" and len(row) > 1 and row[1].strip():
                current_proc["category"] = f"SimaPro / {row[1].strip()}"
            elif head == "Geography" and len(row) > 1 and row[1].strip():
                current_proc["location"] = row[1].strip()[:8]
            continue

        if section == "Products" and len(row) >= 3:
            fname = head
            unit = row[1].strip() or "kg"
            amt = _parse_float(row[2])
            alloc = _parse_float(row[3]) / 100.0 if len(row) > 3 and row[3].strip() else None
            fid = mapper.ensure_product_flow(fname, unit, flow_type="PRODUCT")
            is_ref = len([e for e in current_proc["exchanges"] if e["is_reference"]]) == 0
            if current_proc["name"] == "Unnamed SimaPro Process":
                current_proc["name"] = fname
            current_proc["exchanges"].append(
                {
                    "id": f"ex-{uuid.uuid4().hex[:8]}",
                    "flow_id": fid,
                    "flow_type": "PRODUCT",
                    "direction": "OUTPUT",
                    "amount": amt,
                    "unit": unit,
                    "is_reference": is_ref,
                    "allocation_factor": alloc,
                }
            )
        elif section == "Avoided products" and len(row) >= 3:
            fid = mapper.ensure_product_flow(head, row[1].strip() or "kg", flow_type="PRODUCT")
            current_proc["exchanges"].append(
                {
                    "id": f"ex-{uuid.uuid4().hex[:8]}",
                    "flow_id": fid,
                    "flow_type": "PRODUCT",
                    "direction": "OUTPUT",
                    "amount": _parse_float(row[2]),
                    "unit": row[1].strip() or "kg",
                    "is_avoided": True,
                }
            )
        elif section in ("Materials/fuels", "Electricity/heat") and len(row) >= 3:
            unit = row[1].strip() or "kg"
            fid = mapper.ensure_product_flow(head, unit, flow_type="PRODUCT")
            current_proc["exchanges"].append(
                {
                    "id": f"ex-{uuid.uuid4().hex[:8]}",
                    "flow_id": fid,
                    "flow_type": "PRODUCT",
                    "direction": "INPUT",
                    "amount": _parse_float(row[2]),
                    "unit": unit,
                }
            )
        elif section == "Waste to treatment" and len(row) >= 3:
            unit = row[1].strip() or "kg"
            fid = mapper.ensure_product_flow(head, unit, flow_type="WASTE")
            current_proc["exchanges"].append(
                {
                    "id": f"ex-{uuid.uuid4().hex[:8]}",
                    "flow_id": fid,
                    "flow_type": "WASTE",
                    "direction": "OUTPUT",
                    "amount": _parse_float(row[2]),
                    "unit": unit,
                }
            )
        elif section in ("Resources", "Emissions to air", "Emissions to water", "Emissions to soil") and len(row) >= 4:
            subcomp = row[1].strip()
            unit = row[2].strip() or "kg"
            amt = _parse_float(row[3])
            comp_map = {
                "Resources": "Resource",
                "Emissions to air": "Air",
                "Emissions to water": "Water",
                "Emissions to soil": "Soil",
            }
            fid, conv = mapper.resolve_elementary(head, comp_map[section], subcomp, unit)
            current_proc["exchanges"].append(
                {
                    "id": f"ex-{uuid.uuid4().hex[:8]}",
                    "flow_id": fid,
                    "flow_type": "ELEMENTARY",
                    "direction": "INPUT" if section == "Resources" else "OUTPUT",
                    "amount": amt * conv,
                    "unit": unit,
                }
            )
        elif section in ("Input parameters", "Calculated parameters") and len(row) >= 2:
            val_str = row[1].strip()
            is_formula = section == "Calculated parameters"
            imported_params.append(
                {
                    "id": f"par-sp-{uuid.uuid4().hex[:6]}",
                    "name": head,
                    "scope": "PROJECT",
                    "value": 0.0 if is_formula else _parse_float(val_str),
                    "formula": val_str if is_formula else "",
                    "description": f"Imported from SimaPro CSV ({filename})",
                }
            )

    lib_id: Optional[str] = None
    if library_name:
        lib_id = f"lib-sp-{uuid.uuid4().hex[:6]}"
        db_path = manager.create_library(lib_id, library_name, "1.0", "SIMAPRO-CSV", f"Imported from {filename}")
        for p in processes:
            manager.upsert_process(db_path, p, library_id=lib_id)
        if target_project_id:
            manager.link_library_to_project(target_project_id, lib_id)
    elif target_project_id:
        proj_path = manager.get_project_path(target_project_id)
        if not proj_path:
            raise KeyError(f"Project '{target_project_id}' not found")
        for idx, p in enumerate(processes):
            p["canvas_x"] = 160 + (idx % 4) * 280
            p["canvas_y"] = 160 + (idx // 4) * 160
            manager.upsert_process(proj_path, p, library_id=None)
        for par in imported_params:
            manager.upsert_project_parameter(target_project_id, par)

    return {
        "format": "SimaPro CSV",
        "filename": filename,
        "processes_imported": len(processes),
        "parameters_imported": len(imported_params),
        "methods_imported": 0,
        "auto_mapped_flows": mapper.auto_mapped_count,
        "unmapped_flows": mapper.unmapped_count,
        "library_id": lib_id,
        "process_ids": [p["id"] for p in processes],
    }
