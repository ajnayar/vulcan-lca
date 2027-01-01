"""Multi-sheet Excel (.xlsx) workbook exporter for VU.LCA.N.

Uses openpyxl when installed, and seamlessly falls back to a built-in spec-compliant
OOXML .xlsx generator using Python's stdlib zipfile when running offline.
"""

from __future__ import annotations

import io
import zipfile
from typing import Any
from xml.sax.saxutils import escape


def _col_letter(idx: int) -> str:
    res = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def _build_sheet_xml(rows: list[list[Any]]) -> bytes:
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "<sheetData>",
    ]
    for r_idx, row in enumerate(rows, start=1):
        lines.append(f'<row r="{r_idx}">')
        for c_idx, val in enumerate(row):
            if val is None or val == "":
                continue
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                lines.append(f'<c r="{ref}" t="n"><v>{val}</v></c>')
            else:
                txt = escape(str(val))
                lines.append(f'<c r="{ref}" t="inlineStr"><is><t>{txt}</t></is></c>')
        lines.append("</row>")
    lines.append("</sheetData></worksheet>")
    return "\n".join(lines).encode("utf-8")


def _write_ooxml_xlsx(sheets: list[tuple[str, list[list[Any]]]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        ct_overrides = "\n".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  {ct_overrides}
</Types>""",
        )
        zf.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>""",
        )
        sheet_tags = "\n".join(
            f'<sheet name="{escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>'
            for i, (name, _) in enumerate(sheets, start=1)
        )
        zf.writestr(
            "xl/workbook.xml",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>{sheet_tags}</sheets>
</workbook>""",
        )
        rel_tags = "\n".join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {rel_tags}
</Relationships>""",
        )
        for i, (_, rows) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", _build_sheet_xml(rows))
    return buf.getvalue()


def export_lca_to_xlsx(result: dict[str, Any]) -> bytes:
    """Build a multi-sheet .xlsx workbook containing complete LCA results."""
    meta = result["meta"]
    sheets: list[tuple[str, list[list[Any]]]] = []

    # Sheet 1: Summary & Metadata
    summary_rows: list[list[Any]] = [
        ["VU.LCA.N — Life Cycle Assessment Workbook (ISO 14040 / 14044)"],
        [],
        ["Product System", meta["target_process_name"]],
        ["Functional Unit", f"{meta['functional_unit_amount']} {meta['functional_unit_unit']}"],
        ["LCIA Method", meta["method_name"]],
        ["Method Group / Level", f"{meta['method_group']} / {meta['method_level']}"],
        ["Long-Term Emissions (>100y)", "Included (LT)" if meta["include_long_term"] else "Excluded (no-LT)"],
        ["Biogenic Carbon", "Included" if meta["include_biogenic"] else "Excluded"],
        ["Single Score", result["single_score"] if result["single_score"] is not None else "N/A", meta["single_score_unit"]],
        ["Impact-Weighted DQI", result["dqi"]["composite_score"], result["dqi"]["rating"]],
    ]
    sheets.append(("Summary", summary_rows))

    # Sheet 2: LCIA Results
    lcia_rows: list[list[Any]] = [
        ["Category", "Damage Area", "Unit", "Characterized", "Normalized", f"Weighted ({meta['single_score_unit']})"]
    ]
    for c in result["categories"]:
        lcia_rows.append([c["name"], c["damage_area"], c["unit"], c["characterized"], c["normalized"], c["weighted"]])
    sheets.append(("LCIA Results", lcia_rows))

    # Sheet 3: EN 15804 Stage Breakdown
    stages = ["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D", "UNASSIGNED"]
    stage_rows: list[list[Any]] = [["Category", "Unit"] + stages + ["Net Total"]]
    all_st = result.get("stage_breakdown_all", {})
    for c in result["categories"]:
        st_map = all_st.get(c["category_id"], {})
        vals = [st_map.get(s, 0.0) for s in stages]
        stage_rows.append([c["name"], c["unit"]] + vals + [sum(vals)])
    sheets.append(("EN15804 Stages", stage_rows))

    # Sheet 4: Process Contributions
    proc_rows: list[list[Any]] = [
        ["Process", "Location", "Stage", "Scaling", "Direct Impact", "Direct %", "Cumulative Impact", "Cumulative %"]
    ]
    for p in result["process_contributions"]:
        proc_rows.append([
            p["name"], p["location"], p["stage"], p["scaling"],
            p["direct_impact"], p["direct_share_pct"], p["cumulative_impact"], p["cumulative_share_pct"],
        ])
    sheets.append(("Process Contrib", proc_rows))

    # Sheet 5: Structural Path Analysis (SPA)
    spa_rows: list[list[Any]] = [["Rank", "Supply Chain Path", "Leaf Location", "Stage", "Depth", "Impact", "Share %"]]
    for idx, p in enumerate(result["spa_paths"], start=1):
        spa_rows.append([idx, p["path_label"], p["leaf_location"], p["leaf_stage"], p["depth"], p["impact"], p["share_pct"]])
    sheets.append(("Structural Paths", spa_rows))

    # Sheet 6: LCI Elementary Inventory
    lci_rows: list[list[Any]] = [["Elementary Flow", "Compartment", "Sub-compartment", "Long-Term", "Amount", "Unit"]]
    for item in result["lci_inventory"]:
        lci_rows.append([
            item["flow_name"], item["compartment"], item["sub_compartment"],
            "Yes" if item["is_long_term"] else "No", item["amount"], item["unit"],
        ])
    sheets.append(("LCI Inventory", lci_rows))

    try:
        import openpyxl  # type: ignore

        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, rows in sheets:
            ws = wb.create_sheet(title=name[:31])
            for row in rows:
                ws.append(row)
        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()
    except ImportError:
        return _write_ooxml_xlsx(sheets)
