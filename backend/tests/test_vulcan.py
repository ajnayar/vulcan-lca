"""Comprehensive test suite for VU.LCA.N LCA engine, 27 LCIA methods, importers, exports, and API."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.formulas import evaluate_formula
from app.core.models import (
    AllocationMethod,
    CalculationRequest,
    ComparisonRequest,
    MonteCarloRequest,
    ScenarioVariant,
    SensitivityRequest,
)
from app.core.units import convert_amount
from app.db.manager import LayeredWorkspaceManager
from app.db.seed import seed_workspace_if_empty
from app.engine.calculator import (
    calculate_lca,
    compare_scenarios,
    run_monte_carlo,
    run_sensitivity,
)
from app.exports.report_exporter import export_iso_html_report, export_lca_to_csv
from app.exports.xlsx_exporter import export_lca_to_xlsx
from app.importers.ecospold2 import import_ecospold2
from app.importers.ilcd_xml import import_ilcd_xml
from app.importers.olca_jsonld import import_olca_jsonld
from app.importers.simapro_csv import import_simapro_csv


class TestVulcanCoreAndEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.mgr = LayeredWorkspaceManager(Path(cls._tmpdir.name))
        seed_workspace_if_empty(cls.mgr)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def test_units_and_formulas(self) -> None:
        self.assertAlmostEqual(convert_amount(1.0, "kWh", "MJ"), 3.6, places=6)
        self.assertAlmostEqual(convert_amount(500.0, "g", "kg"), 0.5, places=6)
        self.assertAlmostEqual(evaluate_formula("1.06 * (1 - pcr) + sqrt(4)", {"pcr": 0.72}), 1.06 * 0.28 + 2.0, places=6)

    def test_all_32_lcia_methods_seeded_and_solvable(self) -> None:
        methods = self.mgr.list_lcia_methods()
        self.assertGreaterEqual(len(methods), 32)
        for m in methods:
            target = "fg-pet-bottle" if m["id"] == "marilca-1.0" else "fg-ev-battery-1kwh"
            res = calculate_lca(
                self.mgr,
                CalculationRequest(
                    project_id="proj-vulcan-showcase",
                    target_process_id=target,
                    method_id=m["id"],
                ),
            )
            self.assertGreater(len(res["categories"]), 0, f"No categories for {m['id']}")
            any_nonzero = any(abs(c["characterized"]) > 0 for c in res["categories"])
            self.assertTrue(any_nonzero, f"All zero impacts for method {m['id']}")

    def test_ef31_ordering_and_stage_conservation(self) -> None:
        res = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-al-can-virgin",
                method_id="ef-3.1",
            ),
        )
        # First category must be Climate Change (canonical order)
        self.assertEqual(res["categories"][0]["category_id"], "ef-3.1-cc")
        cc_total = res["categories"][0]["characterized"]
        stage_sum = sum(res["stage_breakdown"].values())
        self.assertAlmostEqual(cc_total, stage_sum, places=4)
        # Module D must be a negative avoided-burden credit
        self.assertLess(res["stage_breakdown"]["D"], 0.0)
        self.assertIsNotNone(res["single_score"])
        self.assertGreater(len(res["spa_paths"]), 0)
        self.assertGreater(len(res["sankey"]["nodes"]), 3)

    def test_lt_vs_nolt_toggle(self) -> None:
        res_lt = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-ev-battery-1kwh",
                method_id="ef-3.1",
                include_long_term=True,
            ),
        )
        res_nolt = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-ev-battery-1kwh",
                method_id="ef-3.1",
                include_long_term=False,
            ),
        )
        etox_lt = next(c["characterized"] for c in res_lt["categories"] if c["category_id"] == "ef-3.1-etox")
        etox_nolt = next(c["characterized"] for c in res_nolt["categories"] if c["category_id"] == "ef-3.1-etox")
        self.assertGreater(etox_lt, etox_nolt)

    def test_allocation_methods_change_primary_aluminum(self) -> None:
        r_none = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="bg-al-primary-glo",
                method_id="ipcc-2021-gwp100",
                allocation_method=AllocationMethod.NONE,
            ),
        )
        r_econ = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="bg-al-primary-glo",
                method_id="ipcc-2021-gwp100",
                allocation_method=AllocationMethod.ECONOMIC,
            ),
        )
        self.assertGreater(r_none["categories"][0]["characterized"], r_econ["categories"][0]["characterized"])

    def test_regionalized_aware_water_scarcity(self) -> None:
        res = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-ev-battery-1kwh",
                method_id="aware-1.2",
            ),
        )
        locs = {g["location"] for g in res["geo_contributions"]}
        self.assertIn("CL", locs)  # Chile lithium brine
        self.assertIn("AU", locs)  # Australia nickel

    def test_comparative_sensitivity_and_monte_carlo(self) -> None:
        comp = compare_scenarios(
            self.mgr,
            ComparisonRequest(
                project_id="proj-vulcan-showcase",
                method_id="ef-3.1",
                variants=[
                    ScenarioVariant(id="v1", name="Virgin Al", target_process_id="fg-al-can-virgin"),
                    ScenarioVariant(id="v2", name="Recycled Al", target_process_id="fg-al-can-recycled"),
                    ScenarioVariant(id="v3", name="PET Bottle", target_process_id="fg-pet-bottle"),
                ],
            ),
        )
        self.assertEqual(len(comp["variants"]), 3)
        self.assertGreater(len(comp["waterfall_deltas"]), 2)

        sens = run_sensitivity(
            self.mgr,
            SensitivityRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-al-can-recycled",
                method_id="ipcc-2021-gwp100",
                perturbation_pct=20.0,
            ),
        )
        self.assertGreater(len(sens["tornado"]), 0)
        self.assertGreater(len(sens["sweeps"]), 0)

        mc = run_monte_carlo(
            self.mgr,
            MonteCarloRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-al-can-recycled",
                compare_process_id="fg-pet-bottle",
                method_id="ipcc-2021-gwp100",
                iterations=40,
            ),
        )
        cat0 = mc["categories"][0]
        self.assertEqual(cat0["category_id"], "ipcc-gwp100-total")
        self.assertLess(cat0["p5"], cat0["p95"])
        self.assertIn("compare", cat0)

    def test_all_four_importers(self) -> None:
        # 1. EcoSpold2
        spold = b"""<?xml version="1.0" encoding="UTF-8"?>
        <ecoSpold xmlns="http://www.EcoInvent.org/EcoSpold02">
          <activityDataset>
            <activityDescription>
              <activity id="eco-test-1"><activityName>Test EcoSpold2 Wind Turbine</activityName></activity>
              <geography><shortname>DE</shortname></geography>
            </activityDescription>
            <flowData>
              <intermediateExchange id="ie1" amount="1"><name>Wind power</name><unitName>kWh</unitName><outputGroup>0</outputGroup></intermediateExchange>
              <elementaryExchange id="ee1" amount="0.012" casNumber="124-38-9"><name>Carbon dioxide, fossil</name><unitName>kg</unitName><compartment><compartment>air</compartment><subcompartment>unspecified</subcompartment></compartment><outputGroup>4</outputGroup></elementaryExchange>
            </flowData>
          </activityDataset>
        </ecoSpold>"""
        r1 = import_ecospold2(self.mgr, spold, "wind.spold", target_project_id="proj-vulcan-showcase")
        self.assertEqual(r1["processes_imported"], 1)
        self.assertGreaterEqual(r1["auto_mapped_flows"], 1)

        # 2. openLCA JSON-LD (process + method)
        olca_payload = json.dumps([
            {
                "@type": "Process", "@id": "olca-test-1", "name": "Test openLCA Glass",
                "location": {"code": "US"},
                "exchanges": [
                    {"isInput": False, "isQuantitativeReference": True, "amount": 1.0, "unit": {"name": "kg"}, "flow": {"name": "Flat glass", "flowType": "PRODUCT_FLOW"}},
                    {"isInput": False, "amount": 0.85, "unit": {"name": "kg"}, "flow": {"name": "Carbon dioxide, fossil", "flowType": "ELEMENTARY_FLOW", "category": "Air/unspecified"}},
                ],
            },
            {
                "@type": "ImpactMethod", "@id": "olca-method-test", "name": "Imported openLCA Carbon Test",
                "impactCategories": [
                    {"@id": "olca-cat-1", "name": "Carbon", "refUnit": "kg CO2 eq", "impactFactors": [{"value": 1.0, "flow": {"name": "Carbon dioxide, fossil", "category": "Air"}}]}
                ],
            },
        ]).encode()
        r2 = import_olca_jsonld(self.mgr, olca_payload, "glass.json", target_project_id="proj-vulcan-showcase")
        self.assertEqual(r2["processes_imported"], 1)
        self.assertEqual(r2["methods_imported"], 1)

        # 3. SimaPro CSV
        sp_csv = b"CSV separator: Semicolon\nProcess\nProcess name;Test SimaPro Cement\nGeography;US\nProducts\nPortland cement;kg;1;100\nEmissions to air\nCarbon dioxide, fossil;unspecified;kg;0.82\nEnd\n"
        r3 = import_simapro_csv(self.mgr, sp_csv, "cement.csv", target_project_id="proj-vulcan-showcase")
        self.assertEqual(r3["processes_imported"], 1)

        # 4. ILCD XML
        ilcd = b"""<?xml version="1.0" encoding="UTF-8"?>
        <processDataSet>
          <processInformation>
            <dataSetInformation><UUID>ilcd-test-1</UUID><name><baseName>Test ILCD Timber Beam</baseName></name></dataSetInformation>
            <quantitativeReference><referenceToReferenceFlow>1</referenceToReferenceFlow></quantitativeReference>
            <geography><locationOfOperationSupplyOrProduction location="DE"/></geography>
          </processInformation>
          <exchanges>
            <exchange dataSetInternalID="1"><referenceToFlowDataSet type="product flow"><shortDescription>Cross-laminated timber</shortDescription></referenceToFlowDataSet><exchangeDirection>Output</exchangeDirection><meanAmount>1.0</meanAmount></exchange>
            <exchange dataSetInternalID="2"><referenceToFlowDataSet type="elementary flow"><shortDescription>Carbon dioxide, fossil</shortDescription></referenceToFlowDataSet><exchangeDirection>Output</exchangeDirection><meanAmount>0.19</meanAmount></exchange>
          </exchanges>
        </processDataSet>"""
        r4 = import_ilcd_xml(self.mgr, ilcd, "timber.xml", target_project_id="proj-vulcan-showcase")
        self.assertEqual(r4["processes_imported"], 1)

    def test_exports_xlsx_csv_and_html_report(self) -> None:
        res = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-al-can-virgin",
                method_id="ef-3.1",
            ),
        )
        xlsx = export_lca_to_xlsx(res)
        with zipfile.ZipFile(io.BytesIO(xlsx)) as zf:
            names = zf.namelist()
            self.assertIn("xl/workbook.xml", names)
            self.assertIn("xl/worksheets/sheet1.xml", names)
            self.assertIn("xl/worksheets/sheet6.xml", names)

        csv_out = export_lca_to_csv(res)
        self.assertIn("VU.LCA.N", csv_out)
        self.assertIn("Climate change", csv_out)

        html_out = export_iso_html_report(res)
        self.assertIn("<strong>V</strong>ery <strong>U</strong>seful", html_out)
        self.assertIn("EN 15804", html_out)
        self.assertNotIn("villanova", html_out.lower())

    def test_extended_construction_epd_and_biogenic_toggle(self) -> None:
        self.assertGreaterEqual(len(self.mgr.list_projects()), 3)
        libs = self.mgr.list_libraries()
        self.assertGreaterEqual(libs[0]["process_count"], 30)

        opc = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-construction-epd",
                target_process_id="fg-beam-opc-concrete",
                method_id="en15804-a2",
            ),
        )
        clt_bio_on = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-construction-epd",
                target_process_id="fg-beam-clt-timber",
                method_id="en15804-a2",
                include_biogenic=True,
            ),
        )
        clt_bio_off = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-construction-epd",
                target_process_id="fg-beam-clt-timber",
                method_id="en15804-a2",
                include_biogenic=False,
            ),
        )
        opc_gwp = opc["categories"][0]["characterized"]
        clt_gwp_on = clt_bio_on["categories"][0]["characterized"]
        clt_gwp_off = clt_bio_off["categories"][0]["characterized"]
        self.assertLess(clt_gwp_on, opc_gwp)
        self.assertNotAlmostEqual(clt_gwp_on, clt_gwp_off, places=1)

    def test_extended_power_generation_and_regionalization(self) -> None:
        solar = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-energy-transition",
                target_process_id="fg-power-solar-ca",
                method_id="ipcc-2021-gwp100",
            ),
        )
        wind = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-energy-transition",
                target_process_id="fg-power-wind-pa",
                method_id="ipcc-2021-gwp100",
            ),
        )
        ngcc = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-energy-transition",
                target_process_id="fg-power-ngcc-us",
                method_id="ipcc-2021-gwp100",
            ),
        )
        self.assertLess(solar["categories"][0]["characterized"], ngcc["categories"][0]["characterized"] * 0.25)
        self.assertLess(wind["categories"][0]["characterized"], ngcc["categories"][0]["characterized"] * 0.15)

    def test_bidirectional_olca_and_simapro_export_roundtrip(self) -> None:
        from app.exports.lci_exporter import export_project_to_olca_jsonld, export_project_to_simapro_csv

        olca_json = export_project_to_olca_jsonld(self.mgr, "proj-construction-epd")
        parsed = json.loads(olca_json)
        self.assertGreaterEqual(len(parsed), 5)

        sp_csv = export_project_to_simapro_csv(self.mgr, "proj-construction-epd")
        self.assertIn("Process name;", sp_csv)

        # Round-trip re-import into a fresh project
        proj = self.mgr.create_project(None, "Roundtrip Test", linked_libraries=["vulcan-starter-lci-v1"])
        r_olca = import_olca_jsonld(self.mgr, olca_json.encode(), "roundtrip.jsonld", target_project_id=proj["id"])
        self.assertEqual(r_olca["processes_imported"], len(parsed))
        r_sp = import_simapro_csv(self.mgr, sp_csv.encode(), "roundtrip.csv", target_project_id=proj["id"])
        self.assertGreaterEqual(r_sp["processes_imported"], 5)

    def test_uncharacterized_flows_diagnostic(self) -> None:
        # Single-issue IPCC GWP100 will leave non-GHG emissions uncharacterized
        res = calculate_lca(
            self.mgr,
            CalculationRequest(
                project_id="proj-vulcan-showcase",
                target_process_id="fg-ev-battery-1kwh",
                method_id="ipcc-2021-gwp100",
                include_long_term=False,
            ),
        )
        warnings = res["warnings"]
        self.assertIn("uncharacterized_flows", warnings)
        self.assertGreater(len(warnings["uncharacterized_flows"]), 0)
        self.assertLess(warnings["flow_coverage_pct"], 100.0)
        reasons = {f["reason"] for f in warnings["uncharacterized_flows"]}
        self.assertTrue(any("no-LT" in r for r in reasons))

    def test_olca_lcia_method_pack_zip_with_nw_set(self) -> None:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("locations/us.json", json.dumps({"@type": "Location", "@id": "loc-us", "code": "US"}))
            zf.writestr("flows/co2.json", json.dumps({"@type": "Flow", "@id": "fl-1", "name": "Carbon dioxide, fossil", "flowType": "ELEMENTARY_FLOW", "category": "Air/unspecified"}))
            zf.writestr("lcia_categories/cat1.json", json.dumps({
                "@type": "ImpactCategory", "@id": "zip-cat-1", "name": "ZIP Climate", "refUnit": "kg CO2 eq",
                "impactFactors": [{"value": 1.0, "flow": {"@id": "fl-1"}, "location": {"@id": "loc-us"}, "unit": {"name": "kg"}}],
            }))
            zf.writestr("nw_sets/nw1.json", json.dumps({
                "@type": "NwSet", "@id": "zip-nw-1", "weightedScoreUnit": "Pt",
                "factors": [{"impactCategory": {"@id": "zip-cat-1"}, "normalisationFactor": 8000.0, "weightingFactor": 100.0}],
            }))
            zf.writestr("lcia_methods/m1.json", json.dumps({
                "@type": "ImpactMethod", "@id": "zip-method-1", "name": "Zipped LCIA Method Pack",
                "impactCategories": [{"@id": "zip-cat-1"}], "nwSets": [{"@id": "zip-nw-1"}],
            }))
        out = import_olca_jsonld(self.mgr, buf.getvalue(), "pack.zip")
        self.assertEqual(out["methods_imported"], 1)
        m = self.mgr.get_lcia_method("zip-method-1")
        self.assertIsNotNone(m)
        assert m is not None
        self.assertTrue(m["has_normalization"])
        self.assertTrue(m["has_weighting"])
        self.assertEqual(m["categories"][0]["normalization_factor"], 8000.0)

    def test_project_settings_update_and_delete(self) -> None:
        created = self.mgr.create_project(
            None,
            name="Bike",
            description="Initial bike study",
            functional_unit="1000 fully functional bicycles per year",
            linked_libraries=["vulcan-starter-lci-v1"],
            default_method_id="ef-3.1",
        )
        updated = self.mgr.update_project(
            created["id"],
            name="Commuter Bicycle LCA",
            functional_unit="1,000 aluminum bicycles per year (5-year lifetime)",
            description="Updated scope with cradle-to-grave boundary",
            default_method_id="traci-2.2",
            linked_libraries=[],
        )
        self.assertIsNotNone(updated)
        assert updated is not None
        self.assertEqual(updated["name"], "Commuter Bicycle LCA")
        self.assertEqual(updated["functional_unit"], "1,000 aluminum bicycles per year (5-year lifetime)")
        self.assertEqual(updated["default_method_id"], "traci-2.2")
        self.assertEqual(updated["linked_libraries"], [])
        self.assertTrue(self.mgr.delete_project(created["id"]))
        self.assertIsNone(self.mgr.get_project(created["id"]))

    def test_system_boundary_filtering(self) -> None:
        from app.core.models import SystemBoundary

        def _calc(boundary: SystemBoundary) -> dict:
            return calculate_lca(
                self.mgr,
                CalculationRequest(
                    project_id="proj-vulcan-showcase",
                    target_process_id="fg-al-can-virgin",
                    method_id="ef-3.1",
                    system_boundary=boundary,
                ),
            )

        c2c = _calc(SystemBoundary.CRADLE_TO_CRADLE)
        c2g_grave = _calc(SystemBoundary.CRADLE_TO_GRAVE)
        c2site = _calc(SystemBoundary.CRADLE_TO_SITE)
        c2gate = _calc(SystemBoundary.CRADLE_TO_GATE)
        g2g = _calc(SystemBoundary.GATE_TO_GATE)

        gwp_c2c = c2c["categories"][0]["characterized"]
        gwp_grave = c2g_grave["categories"][0]["characterized"]
        gwp_site = c2site["categories"][0]["characterized"]
        gwp_gate = c2gate["categories"][0]["characterized"]
        gwp_g2g = g2g["categories"][0]["characterized"]

        # Removing Module D aluminium recycling credit raises net GWP (Cradle-to-Grave > Cradle-to-Cradle)
        self.assertGreater(gwp_grave, gwp_c2c)
        self.assertEqual(c2g_grave["stage_breakdown"]["D"], 0.0)
        # Cradle-to-Site excludes Use (B1-B7), EoL (C1-C4), and Module D
        self.assertEqual(c2site["stage_breakdown"]["B1-B7"], 0.0)
        self.assertEqual(c2site["stage_breakdown"]["C1-C4"], 0.0)
        self.assertEqual(c2site["stage_breakdown"]["D"], 0.0)
        self.assertGreater(c2site["stage_breakdown"]["A4-A5"], 0.0)
        # Cradle-to-Gate excludes downstream Distribution (A4-A5), Use, EoL, and Module D
        self.assertEqual(c2gate["stage_breakdown"]["A4-A5"], 0.0)
        self.assertEqual(c2gate["stage_breakdown"]["B1-B7"], 0.0)
        self.assertGreater(gwp_site, gwp_gate)
        self.assertGreater(gwp_gate, 0.0)
        # Gate-to-Gate excludes upstream background library processes
        self.assertLess(gwp_g2g, gwp_gate)
        self.assertEqual(c2gate["meta"]["system_boundary"], "CRADLE_TO_GATE")


if __name__ == "__main__":
    unittest.main()
