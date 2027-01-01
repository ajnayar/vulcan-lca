"""ISO 14040 / 14044 & EN 15804 HTML/PDF Report and CSV Exporter for VU.LCA.N."""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime, timezone
from typing import Any


def _fmt(val: Any) -> str:
    if val is None:
        return "—"
    v = float(val)
    if v == 0:
        return "0"
    av = abs(v)
    if av >= 1000 or av < 0.01:
        return f"{v:.3e}"
    return f"{v:.4g}"


def export_lca_to_csv(result: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    meta = result["meta"]
    writer.writerow(["VU.LCA.N Life Cycle Impact Assessment Export"])
    writer.writerow(["Product System", meta["target_process_name"]])
    writer.writerow(["Functional Unit", f"{meta['functional_unit_amount']} {meta['functional_unit_unit']}"])
    writer.writerow(["LCIA Method", meta["method_name"]])
    writer.writerow(["LT Mode", "LT (include >100y)" if meta["include_long_term"] else "no-LT"])
    writer.writerow([])
    writer.writerow(["Category", "Damage Area", "Unit", "Characterized", "Normalized", f"Weighted ({meta['single_score_unit']})"])
    for c in result["categories"]:
        writer.writerow([c["name"], c["damage_area"], c["unit"], c["characterized"], c["normalized"] or "", c["weighted"] or ""])
    writer.writerow([])
    writer.writerow(["Top Process Contributions", f"({meta['selected_category_name']})"])
    writer.writerow(["Process", "Location", "Stage", "Direct Impact", "Direct %", "Cumulative Impact", "Cumulative %"])
    for p in result["process_contributions"][:25]:
        writer.writerow([p["name"], p["location"], p["stage"], p["direct_impact"], round(p["direct_share_pct"], 2), p["cumulative_impact"], round(p["cumulative_share_pct"], 2)])
    return buf.getvalue()


def export_iso_html_report(result: dict[str, Any]) -> str:
    """Generate a formal ISO 14040/14044 & EN 15804 printable HTML/PDF study report."""
    meta = result["meta"]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    e = html.escape

    cat_rows = "".join(
        f"""<tr>
            <td><strong>{e(c['name'])}</strong></td>
            <td>{e(c['damage_area'])}</td>
            <td>{e(c['unit'])}</td>
            <td class="num">{_fmt(c['characterized'])}</td>
            <td class="num">{_fmt(c['normalized'])}</td>
            <td class="num">{_fmt(c['weighted'])}</td>
        </tr>"""
        for c in result["categories"]
    )

    stages = ["A1-A3", "A4-A5", "B1-B7", "C1-C4", "D"]
    all_st = result.get("stage_breakdown_all", {})
    stage_rows = ""
    for c in result["categories"]:
        sm = all_st.get(c["category_id"], {})
        cells = "".join(f'<td class="num">{_fmt(sm.get(s, 0.0))}</td>' for s in stages)
        net = sum(sm.get(s, 0.0) for s in stages)
        stage_rows += f"<tr><td>{e(c['short_name'])}</td><td>{e(c['unit'])}</td>{cells}<td class='num'><strong>{_fmt(net)}</strong></td></tr>"

    proc_rows = "".join(
        f"""<tr>
            <td>{e(p['name'])}</td>
            <td>{e(p['location'])}</td>
            <td>{e(p['stage'])}</td>
            <td class="num">{_fmt(p['direct_impact'])}</td>
            <td class="num">{p['direct_share_pct']:.1f}%</td>
            <td class="num">{_fmt(p['cumulative_impact'])}</td>
            <td class="num">{p['cumulative_share_pct']:.1f}%</td>
        </tr>"""
        for p in result["process_contributions"][:15]
    )

    spa_rows = "".join(
        f"""<tr>
            <td class="num">{i}</td>
            <td>{e(p['path_label'])}</td>
            <td>{e(p['leaf_location'])}</td>
            <td class="num">{_fmt(p['impact'])}</td>
            <td class="num">{p['share_pct']:.1f}%</td>
        </tr>"""
        for i, p in enumerate(result["spa_paths"][:12], start=1)
    )

    dqi = result["dqi"]
    ov = dqi["overall"]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>VU.LCA.N ISO 14040/14044 Report — {e(meta['target_process_name'])}</title>
  <style>
    @page {{ size: A4; margin: 18mm; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif; color: #16202a; line-height: 1.5; max-width: 980px; margin: 0 auto; padding: 32px; background: #fff; }}
    header {{ border-bottom: 3px solid #00205b; padding-bottom: 16px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: flex-end; }}
    .brand-row {{ display: flex; align-items: center; gap: 14px; flex-wrap: nowrap; }}
    .brand {{ display: inline-flex; align-items: center; gap: 6px; font-size: 24px; font-weight: 800; letter-spacing: 0.04em; color: #00205b; line-height: 1; white-space: nowrap; }}
    .brand .lca {{ color: #0e86b8; }}
    .brand .dot {{ display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: #7d91aa; }}
    .sub {{ font-size: 12.5px; color: #526171; letter-spacing: 0.015em; border-left: 1px solid #cbd5e1; padding-left: 12px; white-space: nowrap; }}
    .sub strong {{ font-weight: 800; color: #102a43; }}
    h1 {{ font-size: 20px; margin: 8px 0 0; color: #102a43; }}
    h2 {{ font-size: 15px; color: #00205b; border-bottom: 1px solid #d9e2ec; padding-bottom: 4px; margin-top: 28px; text-transform: uppercase; letter-spacing: 0.04em; }}
    .meta-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; background: #f7f9fc; border: 1px solid #d9e2ec; border-radius: 6px; padding: 14px; font-size: 13px; }}
    .meta-item label {{ display: block; font-size: 11px; color: #627d98; text-transform: uppercase; letter-spacing: 0.05em; }}
    .meta-item strong {{ font-size: 14px; color: #102a43; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 12px; }}
    th, td {{ border-bottom: 1px solid #e4e9f0; padding: 6px 8px; text-align: left; }}
    th {{ background: #f0f4f8; color: #243b53; font-weight: 600; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .dqi-bar {{ display: flex; gap: 12px; margin-top: 8px; font-size: 12px; }}
    .dqi-pill {{ background: #eef6fc; border: 1px solid #bcccdc; border-radius: 4px; padding: 6px 10px; }}
    footer {{ margin-top: 36px; border-top: 1px solid #d9e2ec; padding-top: 12px; font-size: 11px; color: #627d98; display: flex; justify-content: space-between; }}
    @media print {{ .no-print {{ display: none; }} body {{ padding: 0; }} }}
  </style>
</head>
<body>
  <header>
    <div>
      <div class="brand-row">
        <div class="brand"><span>VU</span><span class="dot"></span><span class="lca">LCA</span><span class="dot"></span><span>N</span></div>
        <div class="sub"><strong>V</strong>ery <strong>U</strong>seful <strong>L</strong>ife <strong>C</strong>ycle <strong>A</strong>nalysis <strong>T</strong>ool by <strong>N</strong>ayar · ISO 14040 / 14044 &amp; EN 15804</div>
      </div>
      <h1>{e(meta['target_process_name'])}</h1>
    </div>
    <div style="text-align:right;font-size:12px;color:#526171">
      <div>Generated: {now}</div>
      <button class="no-print" onclick="window.print()" style="margin-top:8px;padding:6px 12px;background:#00205b;color:#fff;border:none;border-radius:4px;cursor:pointer;">Print / Save as PDF</button>
    </div>
  </header>

  <section class="meta-grid">
    <div class="meta-item"><label>Functional Unit</label><strong>{meta['functional_unit_amount']} {e(meta['functional_unit_unit'])}</strong></div>
    <div class="meta-item"><label>LCIA Method</label><strong>{e(meta['method_name'])}</strong></div>
    <div class="meta-item"><label>Long-Term / Biogenic</label><strong>{'LT (>100y)' if meta['include_long_term'] else 'no-LT'} · {'Biogenic ON' if meta['include_biogenic'] else 'Biogenic OFF'}</strong></div>
    <div class="meta-item"><label>Single Score</label><strong>{_fmt(result['single_score'])} {e(meta['single_score_unit']) if result['single_score'] is not None else ''}</strong></div>
    <div class="meta-item"><label>Focal Category</label><strong>{e(meta['selected_category_name'])} ({e(meta['selected_category_unit'])})</strong></div>
    <div class="meta-item"><label>Impact-Weighted DQI</label><strong>{dqi['composite_score']} / 5.0 ({e(dqi['rating'])})</strong></div>
  </section>

  <h2>1. Life Cycle Impact Assessment (LCIA) Summary</h2>
  <table>
    <thead><tr><th>Impact Category</th><th>Level / Area</th><th>Unit</th><th class="num">Characterized</th><th class="num">Normalized</th><th class="num">Weighted ({e(meta['single_score_unit'])})</th></tr></thead>
    <tbody>{cat_rows}</tbody>
  </table>

  <h2>2. EN 15804 / ISO 21930 Lifecycle Module Breakdown (A1–D)</h2>
  <table>
    <thead><tr><th>Category</th><th>Unit</th><th class="num">A1–A3</th><th class="num">A4–A5</th><th class="num">B1–B7</th><th class="num">C1–C4</th><th class="num">Module D</th><th class="num">Net Total</th></tr></thead>
    <tbody>{stage_rows}</tbody>
  </table>

  <h2>3. Process Contribution Analysis — {e(meta['selected_category_name'])}</h2>
  <table>
    <thead><tr><th>Process</th><th>Loc</th><th>Stage</th><th class="num">Direct ({e(meta['selected_category_unit'])})</th><th class="num">Direct %</th><th class="num">Cumulative</th><th class="num">Cumul. %</th></tr></thead>
    <tbody>{proc_rows}</tbody>
  </table>

  <h2>4. Structural Path Analysis (Top Supply-Chain Pathways)</h2>
  <table>
    <thead><tr><th class="num">#</th><th>Supply-Chain Path</th><th>Loc</th><th class="num">Impact</th><th class="num">Share %</th></tr></thead>
    <tbody>{spa_rows}</tbody>
  </table>

  <h2>5. Data Quality Indicators (ISO 14044 Pedigree Matrix)</h2>
  <div class="dqi-bar">
    <div class="dqi-pill">Reliability: <strong>{ov['reliability']}</strong></div>
    <div class="dqi-pill">Completeness: <strong>{ov['completeness']}</strong></div>
    <div class="dqi-pill">Temporal: <strong>{ov['temporal']}</strong></div>
    <div class="dqi-pill">Geographical: <strong>{ov['geographical']}</strong></div>
    <div class="dqi-pill">Technological: <strong>{ov['technological']}</strong></div>
  </div>

  <footer>
    <span>Generated by VU.LCA.N Open Source LCA Platform (Apache 2.0)</span>
    <span>Solver: {e(str(meta['solver']['backend']))}</span>
  </footer>
</body>
</html>"""
