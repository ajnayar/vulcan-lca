"""Bidirectional LCI Exporters: openLCA JSON-LD & SimaPro CSV for VU.LCA.N."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from app.db.manager import LayeredWorkspaceManager


def export_project_to_olca_jsonld(manager: LayeredWorkspaceManager, project_id: str) -> str:
    """Export editable foreground processes of a project as openLCA JSON-LD."""
    composed = manager.load_composed_processes(project_id)
    flows_map = manager.get_flows_map()
    fg_procs = [p for p in composed.values() if not p.get("is_readonly")]

    olca_list: list[dict[str, Any]] = []
    for p in fg_procs:
        exchanges_out = []
        for idx, ex in enumerate(p.get("exchanges", []), start=1):
            finfo = flows_map.get(ex["flow_id"], {})
            ft = ex.get("flow_type", "PRODUCT")
            olca_ft = (
                "ELEMENTARY_FLOW"
                if ft == "ELEMENTARY"
                else ("WASTE_FLOW" if ft == "WASTE" else "PRODUCT_FLOW")
            )
            entry: dict[str, Any] = {
                "@type": "Exchange",
                "internalId": idx,
                "isInput": ex.get("direction") == "INPUT",
                "isQuantitativeReference": bool(ex.get("is_reference")),
                "isAvoidedProduct": bool(ex.get("is_avoided")),
                "amount": float(ex.get("amount", 0.0)),
                "unit": {"@type": "Unit", "name": ex.get("unit", "kg")},
                "flow": {
                    "@type": "Flow",
                    "@id": ex["flow_id"],
                    "name": finfo.get("name", ex.get("flow_name", ex["flow_id"])),
                    "flowType": olca_ft,
                    "category": f"{finfo.get('compartment', '')}/{finfo.get('sub_compartment', '')}".strip("/"),
                    "cas": finfo.get("cas_number", ""),
                },
            }
            if ex.get("formula"):
                entry["amountFormula"] = ex["formula"]
            if ex.get("default_provider_id"):
                prov = composed.get(ex["default_provider_id"])
                entry["defaultProvider"] = {
                    "@type": "Process",
                    "@id": ex["default_provider_id"],
                    "name": prov["name"] if prov else ex["default_provider_id"],
                }
            if ex.get("comment"):
                entry["description"] = ex["comment"]
            exchanges_out.append(entry)

        olca_list.append(
            {
                "@context": "http://greendelta.github.io/olca-schema/context.jsonld",
                "@type": "Process",
                "@id": p["id"],
                "name": p["name"],
                "category": p.get("category", "General"),
                "description": p.get("description", ""),
                "location": {"@type": "Location", "code": p.get("location", "GLO")},
                "exchanges": exchanges_out,
            }
        )

    return json.dumps(olca_list, indent=2)


def export_project_to_simapro_csv(manager: LayeredWorkspaceManager, project_id: str) -> str:
    """Export foreground processes and project parameters in SimaPro CSV format."""
    composed = manager.load_composed_processes(project_id)
    flows_map = manager.get_flows_map()
    fg_procs = [p for p in composed.values() if not p.get("is_readonly")]
    params = manager.list_project_parameters(project_id)

    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["{VU.LCA.N SimaPro CSV Export}"])
    w.writerow(["{CSV separator: Semicolon}"])
    w.writerow(["{Decimal separator: .}"])
    w.writerow([])

    for p in fg_procs:
        w.writerow(["Process"])
        w.writerow(["Process name", p["name"]])
        w.writerow(["Category type", p.get("category", "General")])
        w.writerow(["Geography", p.get("location", "GLO")])
        w.writerow([])

        prods = []
        avoided = []
        mats = []
        waste = []
        res = []
        air = []
        water = []
        soil = []

        for ex in p.get("exchanges", []):
            finfo = flows_map.get(ex["flow_id"], {})
            fname = finfo.get("name", ex.get("flow_name", ex["flow_id"]))
            unit = ex.get("unit", "kg")
            amt = ex.get("formula") or str(ex.get("amount", 0.0))
            ft = ex.get("flow_type", "PRODUCT")
            d = ex.get("direction", "INPUT")

            if ft == "ELEMENTARY":
                comp = (finfo.get("compartment") or "").lower()
                sub = finfo.get("sub_compartment") or "unspecified"
                row = [fname, sub, unit, amt]
                if "resource" in comp:
                    res.append(row)
                elif "water" in comp:
                    water.append(row)
                elif "soil" in comp:
                    soil.append(row)
                else:
                    air.append(row)
            elif ft == "WASTE":
                waste.append([fname, unit, amt])
            elif ex.get("is_avoided"):
                avoided.append([fname, unit, amt])
            elif d == "OUTPUT":
                alloc = str(round((ex.get("allocation_factor") or 1.0) * 100.0, 2))
                prods.append([fname, unit, amt, alloc])
            else:
                mats.append([fname, unit, amt])

        for sec, rows in [
            ("Products", prods),
            ("Avoided products", avoided),
            ("Resources", res),
            ("Materials/fuels", mats),
            ("Emissions to air", air),
            ("Emissions to water", water),
            ("Emissions to soil", soil),
            ("Waste to treatment", waste),
        ]:
            if rows:
                w.writerow([sec])
                for r in rows:
                    w.writerow(r)
                w.writerow([])

        w.writerow(["End"])
        w.writerow([])

    if params:
        w.writerow(["Project Input parameters"])
        for par in params:
            w.writerow([par["name"], par["formula"] or par["value"], par.get("description", "")])
        w.writerow(["End"])

    return buf.getvalue()
