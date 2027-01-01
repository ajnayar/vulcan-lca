"""Extended Open LCI Datasets & Domain Showcase Projects for VU.LCA.N.

Adds:
1. Construction, Structural Materials & Clean Energy background unit processes
   (Portland Cement CEM I, GGBFS SCM Cement CEM III, Crushed Aggregate, BOF & EAF Rebar,
    Sustainable Softwood Lumber with biogenic CO2 uptake, PUR Adhesive, Polysilicon,
    Mono-Si PV Module, Wind Blade Composite, Utility Solar PV [US-CA], Onshore Wind [US-PA],
    Natural Gas CCGT [US], Biomass/Waste CHP Incineration [DE]).
2. Project 2: EN 15804+A2 Construction & EPD Benchmark — OPC Concrete vs. SCM Concrete vs. CLT Mass Timber.
3. Project 3: Power Generation & Decarbonization Benchmark (1 MWh) — Solar PV vs. Onshore Wind vs. NGCC vs. Regional Grids.
"""

from __future__ import annotations

from typing import Any

from app.data.starter_lci import _ex, _u


def get_extended_product_flows() -> list[dict[str, Any]]:
    return [
        # Construction & Structural Materials
        {"id": "pf-cement-opc", "name": "Portland cement, CEM I (ordinary)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Construction"},
        {"id": "pf-cement-scm", "name": "Blended slag cement, CEM III/B (60% GGBFS)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Construction"},
        {"id": "pf-aggregate", "name": "Crushed limestone aggregate & sand", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Construction"},
        {"id": "pf-rebar-bof", "name": "Reinforcing steel rebar, primary BOF", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Metals"},
        {"id": "pf-rebar-eaf", "name": "Reinforcing steel rebar, recycled EAF", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Metals"},
        {"id": "pf-softwood-kd", "name": "Kiln-dried softwood structural lumber (spruce/pine)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Timber"},
        {"id": "pf-pur-adhesive", "name": "Polyurethane structural wood adhesive (PUR)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Chemicals"},
        {"id": "pf-opc-concrete-el", "name": "1 m3 Reinforced OPC Concrete Structural Element", "flow_type": "PRODUCT", "unit": "m3", "compartment": "Construction / EPD"},
        {"id": "pf-scm-concrete-el", "name": "1 m3 Low-Carbon SCM Concrete Structural Element", "flow_type": "PRODUCT", "unit": "m3", "compartment": "Construction / EPD"},
        {"id": "pf-clt-timber-el", "name": "1 m3 Cross-Laminated Timber (CLT) Structural Element", "flow_type": "PRODUCT", "unit": "m3", "compartment": "Construction / EPD"},
        {"id": "pf-clt-mfg", "name": "Cross-laminated timber panel fabrication (1 m3)", "flow_type": "PRODUCT", "unit": "m3", "compartment": "Construction"},
        {"id": "pf-site-delivery", "name": "Construction site heavy-freight delivery (1 m3 eq)", "flow_type": "PRODUCT", "unit": "m3", "compartment": "Logistics"},
        {"id": "pf-clt-eol", "name": "Timber End-of-Life biomass CHP energy recovery (1 m3)", "flow_type": "PRODUCT", "unit": "m3", "compartment": "End-of-Life"},
        {"id": "pf-conc-eol", "name": "Concrete demolition, crushing & landfilling (1 m3)", "flow_type": "PRODUCT", "unit": "m3", "compartment": "End-of-Life"},
        {"id": "wf-incineration", "name": "Combustible waste / biomass to CHP incineration", "flow_type": "WASTE", "unit": "kg", "compartment": "Waste Treatment"},
        # Clean Energy & Power Supply Chain
        {"id": "pf-polysilicon", "name": "Polysilicon, solar grade (Siemens process)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Semiconductors"},
        {"id": "pf-pv-module", "name": "Photovoltaic module, monocrystalline-Si", "flow_type": "PRODUCT", "unit": "m2", "compartment": "Energy Equipment"},
        {"id": "pf-wind-gfrp", "name": "Wind turbine blade composite (GFRP)", "flow_type": "PRODUCT", "unit": "kg", "compartment": "Energy Equipment"},
        {"id": "pf-power-1mwh", "name": "Delivered utility electricity (1 MWh benchmark)", "flow_type": "PRODUCT", "unit": "MWh", "compartment": "Energy"},
    ]


def get_extended_reference_processes() -> list[dict[str, Any]]:
    return [
        # --- Construction & Structural Materials ---
        {
            "id": "bg-cement-opc", "name": "Portland cement CEM I clinker & grinding", "category": "Construction / Cement",
            "location": "US", "stage": "A1-A3",
            "description": "Ordinary Portland cement including limestone calcination (~0.53 kg CO2/kg) and rotary kiln fuel.",
            "exchanges": [
                _ex("cem-ref", "pf-cement-opc", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("cem-el", "pf-electricity", "PRODUCT", "INPUT", 0.11, "kWh", provider="bg-elec-us"),
                _ex("cem-ht", "pf-heat-ng", "PRODUCT", "INPUT", 3.25, "MJ", provider="bg-heat-ng"),
                _ex("cem-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.62, "kg", uncertainty=_u("LOGNORMAL", 0.62, 1.08, 1, 2, 1, 1, 2), comment="Calcination + kiln process CO2"),
                _ex("cem-nox", "ef-nox", "ELEMENTARY", "OUTPUT", 0.0014, "kg"),
                _ex("cem-so2", "ef-so2", "ELEMENTARY", "OUTPUT", 0.00055, "kg"),
                _ex("cem-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.00016, "kg"),
                _ex("cem-hg", "ef-hg-air", "ELEMENTARY", "OUTPUT", 2.5e-8, "kg"),
                _ex("cem-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.0011, "m3"),
            ],
        },
        {
            "id": "bg-cement-scm", "name": "Blended slag cement CEM III/B (60% GGBFS)", "category": "Construction / Cement",
            "location": "DE", "stage": "A1-A3",
            "description": "Low-carbon blended cement substituting 60% clinker with ground granulated blast-furnace slag.",
            "exchanges": [
                _ex("scm-ref", "pf-cement-scm", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("scm-opc", "pf-cement-opc", "PRODUCT", "INPUT", 0.40, "kg", provider="bg-cement-opc"),
                _ex("scm-el", "pf-electricity", "PRODUCT", "INPUT", 0.085, "kWh", provider="bg-elec-de"),
                _ex("scm-ht", "pf-heat-ng", "PRODUCT", "INPUT", 0.45, "MJ", provider="bg-heat-ng"),
                _ex("scm-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.035, "kg"),
                _ex("scm-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.00008, "kg"),
            ],
        },
        {
            "id": "bg-aggregate", "name": "Crushed limestone aggregate & sand quarrying", "category": "Construction / Aggregates",
            "location": "US", "stage": "A1-A3",
            "exchanges": [
                _ex("agg-ref", "pf-aggregate", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("agg-el", "pf-electricity", "PRODUCT", "INPUT", 0.008, "kWh", provider="bg-elec-us"),
                _ex("agg-oil", "ef-energy-oil", "ELEMENTARY", "INPUT", 0.065, "MJ"),
                _ex("agg-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.0048, "kg"),
                _ex("agg-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.000025, "kg"),
                _ex("agg-land", "ef-land-occ", "ELEMENTARY", "INPUT", 0.0012, "m2*yr"),
            ],
        },
        {
            "id": "bg-rebar-bof", "name": "Reinforcing steel rebar (Primary BF-BOF)", "category": "Materials / Metals",
            "location": "CN", "stage": "A1-A3",
            "exchanges": [
                _ex("bof-ref", "pf-rebar-bof", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("bof-el", "pf-electricity", "PRODUCT", "INPUT", 0.48, "kWh", provider="bg-elec-cn"),
                _ex("bof-coal", "ef-energy-coal", "ELEMENTARY", "INPUT", 18.5, "MJ"),
                _ex("bof-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 1.98, "kg", uncertainty=_u("LOGNORMAL", 1.98, 1.12, 2, 2, 2, 2, 2)),
                _ex("bof-so2", "ef-so2", "ELEMENTARY", "OUTPUT", 0.0042, "kg"),
                _ex("bof-nox", "ef-nox", "ELEMENTARY", "OUTPUT", 0.0029, "kg"),
                _ex("bof-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.00062, "kg"),
                _ex("bof-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.011, "m3"),
            ],
        },
        {
            "id": "bg-rebar-eaf", "name": "Reinforcing steel rebar (Recycled Scrap EAF)", "category": "Materials / Metals",
            "location": "US", "stage": "A1-A3",
            "exchanges": [
                _ex("eaf-ref", "pf-rebar-eaf", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("eaf-el", "pf-electricity", "PRODUCT", "INPUT", 0.56, "kWh", provider="bg-elec-us"),
                _ex("eaf-ht", "pf-heat-ng", "PRODUCT", "INPUT", 1.9, "MJ", provider="bg-heat-ng"),
                _ex("eaf-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.19, "kg", uncertainty=_u("LOGNORMAL", 0.19, 1.14, 2, 2, 1, 1, 2)),
                _ex("eaf-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.00018, "kg"),
                _ex("eaf-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.0032, "m3"),
            ],
        },
        {
            "id": "bg-softwood-lumber", "name": "Kiln-dried softwood structural lumber (FSC forestry)", "category": "Construction / Timber",
            "location": "CA", "stage": "A1-A3",
            "description": "Sustainably harvested Canadian spruce-pine-fir lumber storing -1.58 kg biogenic CO2 per kg dry timber.",
            "exchanges": [
                _ex("sw-ref", "pf-softwood-kd", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("sw-el", "pf-electricity", "PRODUCT", "INPUT", 0.18, "kWh", provider="bg-elec-us"),
                _ex("sw-ht", "pf-heat-ng", "PRODUCT", "INPUT", 1.15, "MJ", provider="bg-heat-ng"),
                _ex("sw-bio-up", "ef-co2-biogenic", "ELEMENTARY", "OUTPUT", -1.58, "kg", comment="Biogenic carbon sequestration via forest growth (negative emission)"),
                _ex("sw-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.068, "kg"),
                _ex("sw-bio-en", "ef-energy-biomass", "ELEMENTARY", "INPUT", 18.2, "MJ", comment="Feedstock biomass calorific energy"),
                _ex("sw-land", "ef-land-occ", "ELEMENTARY", "INPUT", 1.85, "m2*yr", comment="Managed forestry land occupation"),
            ],
        },
        {
            "id": "bg-pur-adhesive", "name": "Polyurethane structural adhesive (PUR)", "category": "Materials / Chemicals",
            "location": "DE", "stage": "A1-A3",
            "exchanges": [
                _ex("pur-ref", "pf-pur-adhesive", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("pur-el", "pf-electricity", "PRODUCT", "INPUT", 1.4, "kWh", provider="bg-elec-de"),
                _ex("pur-oil", "ef-energy-oil", "ELEMENTARY", "INPUT", 56.0, "MJ"),
                _ex("pur-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 3.85, "kg"),
                _ex("pur-nmvoc", "ef-nmvoc", "ELEMENTARY", "OUTPUT", 0.0085, "kg"),
                _ex("pur-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.024, "m3"),
            ],
        },
        {
            "id": "bg-incineration-chp", "name": "Biomass / wood CHP incineration with energy recovery", "category": "Waste Treatment",
            "location": "DE", "stage": "C1-C4",
            "description": "End-of-life timber combustion releasing stored biogenic CO2 while displacing grid electricity & gas heat.",
            "exchanges": [
                _ex("chp-ref", "wf-incineration", "WASTE", "INPUT", 1.0, "kg", is_reference=True),
                _ex("chp-co2b", "ef-co2-biogenic", "ELEMENTARY", "OUTPUT", 1.56, "kg", comment="Biogenic CO2 released upon EoL combustion"),
                _ex("chp-nox", "ef-nox", "ELEMENTARY", "OUTPUT", 0.0012, "kg"),
                _ex("chp-pm", "ef-pm25", "ELEMENTARY", "OUTPUT", 0.00014, "kg"),
                _ex("chp-el-cr", "pf-electricity", "PRODUCT", "OUTPUT", 1.15, "kWh", is_avoided=True, provider="bg-elec-us", comment="Avoided grid electricity credit from CHP"),
                _ex("chp-ht-cr", "pf-heat-ng", "PRODUCT", "OUTPUT", 6.8, "MJ", is_avoided=True, provider="bg-heat-ng", comment="Avoided natural gas district heat credit"),
            ],
        },
        # --- Clean Energy Supply Chain & Power Generation ---
        {
            "id": "bg-polysilicon", "name": "Solar-grade polysilicon (Siemens process)", "category": "Energy / Solar Supply Chain",
            "location": "CN", "stage": "A1-A3",
            "exchanges": [
                _ex("psi-ref", "pf-polysilicon", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("psi-el", "pf-electricity", "PRODUCT", "INPUT", 58.0, "kWh", provider="bg-elec-cn", uncertainty=_u("LOGNORMAL", 58.0, 1.18, 2, 2, 2, 2, 2)),
                _ex("psi-ht", "pf-heat-ng", "PRODUCT", "INPUT", 42.0, "MJ", provider="bg-heat-ng"),
                _ex("psi-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 4.1, "kg"),
                _ex("psi-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.14, "m3"),
            ],
        },
        {
            "id": "bg-pv-module", "name": "Solar PV module manufacturing (Mono-Si, 215 Wp/m2)", "category": "Energy / Solar Supply Chain",
            "location": "CN", "stage": "A1-A3",
            "exchanges": [
                _ex("pvm-ref", "pf-pv-module", "PRODUCT", "OUTPUT", 1.0, "m2", is_reference=True),
                _ex("pvm-psi", "pf-polysilicon", "PRODUCT", "INPUT", 0.62, "kg", provider="bg-polysilicon"),
                _ex("pvm-al", "pf-al-primary", "PRODUCT", "INPUT", 1.85, "kg", provider="bg-al-primary-glo", comment="Extruded aluminium module frame"),
                _ex("pvm-cu", "pf-copper-foil", "PRODUCT", "INPUT", 0.16, "kg", provider="bg-copper-foil"),
                _ex("pvm-el", "pf-electricity", "PRODUCT", "INPUT", 48.0, "kWh", provider="bg-elec-cn"),
                _ex("pvm-shp", "pf-ship-freight", "PRODUCT", "INPUT", 145.0, "t*km", provider="bg-transport-ship"),
                _ex("pvm-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 14.5, "kg", comment="Tempered solar glass & encapsulant"),
                _ex("pvm-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.085, "m3"),
            ],
        },
        {
            "id": "bg-wind-gfrp", "name": "Wind turbine blade fiberglass composite (GFRP)", "category": "Energy / Wind Supply Chain",
            "location": "DE", "stage": "A1-A3",
            "exchanges": [
                _ex("gfrp-ref", "pf-wind-gfrp", "PRODUCT", "OUTPUT", 1.0, "kg", is_reference=True),
                _ex("gfrp-el", "pf-electricity", "PRODUCT", "INPUT", 3.4, "kWh", provider="bg-elec-de"),
                _ex("gfrp-oil", "ef-energy-oil", "ELEMENTARY", "INPUT", 48.0, "MJ"),
                _ex("gfrp-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 4.65, "kg"),
                _ex("gfrp-nmvoc", "ef-nmvoc", "ELEMENTARY", "OUTPUT", 0.012, "kg"),
            ],
        },
        {
            "id": "bg-elec-solar-pv", "name": "Electricity, utility-scale Solar PV (US-CA)", "category": "Energy / Renewables",
            "location": "US-CA", "stage": "A1-A3",
            "description": "Utility-scale single-axis tracking Mono-Si Solar PV in California (30-year lifetime, 2,100 kWh/kWp/yr).",
            "exchanges": [
                _ex("spv-ref", "pf-electricity", "PRODUCT", "OUTPUT", 1.0, "kWh", is_reference=True),
                _ex("spv-mod", "pf-pv-module", "PRODUCT", "INPUT", 0.00018, "m2", provider="bg-pv-module"),
                _ex("spv-stl", "pf-rebar-eaf", "PRODUCT", "INPUT", 0.0038, "kg", provider="bg-rebar-eaf", comment="Galvanized steel tracker racking"),
                _ex("spv-sol", "ef-energy-solar", "ELEMENTARY", "INPUT", 3.85, "MJ"),
                _ex("spv-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.00016, "m3", comment="Panel washing in US-CA high-AWARE basin"),
                _ex("spv-land", "ef-land-occ", "ELEMENTARY", "INPUT", 0.0065, "m2*yr"),
            ],
        },
        {
            "id": "bg-elec-wind-onshore", "name": "Electricity, onshore Wind 4 MW (US-PA)", "category": "Energy / Renewables",
            "location": "US-PA", "stage": "A1-A3",
            "description": "4 MW onshore wind turbine in Pennsylvania (25-year lifetime, 36% capacity factor).",
            "exchanges": [
                _ex("wnd-ref", "pf-electricity", "PRODUCT", "OUTPUT", 1.0, "kWh", is_reference=True),
                _ex("wnd-stl", "pf-rebar-eaf", "PRODUCT", "INPUT", 0.0042, "kg", provider="bg-rebar-eaf", comment="Steel tower & nacelle"),
                _ex("wnd-cem", "pf-cement-opc", "PRODUCT", "INPUT", 0.0045, "kg", provider="bg-cement-opc", comment="Reinforced concrete foundation"),
                _ex("wnd-bld", "pf-wind-gfrp", "PRODUCT", "INPUT", 0.00072, "kg", provider="bg-wind-gfrp"),
                _ex("wnd-cu", "pf-copper-foil", "PRODUCT", "INPUT", 0.00018, "kg", provider="bg-copper-foil"),
                _ex("wnd-en", "ef-energy-wind", "ELEMENTARY", "INPUT", 3.72, "MJ"),
                _ex("wnd-land", "ef-land-occ", "ELEMENTARY", "INPUT", 0.0018, "m2*yr"),
            ],
        },
        {
            "id": "bg-elec-ngcc", "name": "Electricity, Natural Gas Combined Cycle (US)", "category": "Energy / Fossil",
            "location": "US", "stage": "A1-A3",
            "description": "Modern 58%-efficiency natural gas combined-cycle power plant (includes upstream methane leakage).",
            "exchanges": [
                _ex("ngc-ref", "pf-electricity", "PRODUCT", "OUTPUT", 1.0, "kWh", is_reference=True),
                _ex("ngc-gas", "ef-energy-gas", "ELEMENTARY", "INPUT", 6.55, "MJ"),
                _ex("ngc-co2", "ef-co2-fossil", "ELEMENTARY", "OUTPUT", 0.368, "kg", uncertainty=_u("LOGNORMAL", 0.368, 1.07, 1, 1, 1, 1, 1)),
                _ex("ngc-ch4", "ef-ch4-fossil", "ELEMENTARY", "OUTPUT", 0.0022, "kg", uncertainty=_u("LOGNORMAL", 0.0022, 1.38, 3, 2, 2, 2, 2), comment="Upstream gas supply chain fugitive CH4"),
                _ex("ngc-nox", "ef-nox", "ELEMENTARY", "OUTPUT", 0.00016, "kg"),
                _ex("ngc-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.00085, "m3"),
            ],
        },
    ]


def get_construction_epd_project() -> dict[str, Any]:
    """Project 2: Construction & EN 15804+A2 EPD Benchmark (Concrete vs. SCM vs. Mass Timber CLT)."""
    parameters = [
        {"id": "cp-cem", "name": "concrete_cement_kg_m3", "scope": "PROJECT", "value": 360.0, "unit": "kg/m3", "min_value": 260.0, "max_value": 450.0, "description": "Total cementitious binder dosage per m3 structural concrete"},
        {"id": "cp-reb", "name": "rebar_kg_m3", "scope": "PROJECT", "value": 115.0, "unit": "kg/m3", "min_value": 75.0, "max_value": 180.0, "description": "Steel reinforcement ratio per m3 concrete"},
        {"id": "cp-clt-d", "name": "clt_density_kg_m3", "scope": "PROJECT", "value": 485.0, "unit": "kg/m3", "min_value": 420.0, "max_value": 560.0, "description": "Oven-dry density of spruce/pine Cross-Laminated Timber"},
        {"id": "cp-dist", "name": "site_transport_km", "scope": "PROJECT", "value": 120.0, "unit": "km", "min_value": 25.0, "max_value": 500.0, "description": "Truck delivery distance to construction site"},
        {"id": "cp-chp", "name": "clt_chp_recovery_rate", "scope": "PROJECT", "value": 0.75, "unit": "fraction", "min_value": 0.0, "max_value": 1.0, "description": "Fraction of EoL CLT directed to CHP energy recovery vs landfill"},
    ]

    processes = [
        {
            "id": "fg-clt-panel-mfg", "name": "CLT Panel Pressing, Finger-Jointing & CNC (1 m3)", "category": "Construction / A1-A3",
            "location": "CA", "stage": "A1-A3", "subsystem": "Production (A1-A3)", "canvas_x": 100, "canvas_y": 380,
            "exchanges": [
                _ex("cltm-ref", "pf-clt-mfg", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("cltm-wd", "pf-softwood-kd", "PRODUCT", "INPUT", 533.5, "kg", formula="clt_density_kg_m3 * 1.10", provider="bg-softwood-lumber"),
                _ex("cltm-pur", "pf-pur-adhesive", "PRODUCT", "INPUT", 5.8, "kg", provider="bg-pur-adhesive"),
                _ex("cltm-el", "pf-electricity", "PRODUCT", "INPUT", 92.0, "kWh", provider="bg-elec-us"),
            ],
        },
        {
            "id": "fg-site-delivery-conc", "name": "Site Delivery & Pumping — Concrete (A4-A5)", "category": "Construction / A4-A5",
            "location": "US", "stage": "A4-A5", "subsystem": "Construction (A4-A5)", "canvas_x": 460, "canvas_y": 140,
            "exchanges": [
                _ex("sdc-ref", "pf-site-delivery", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("sdc-trk", "pf-truck-freight", "PRODUCT", "INPUT", 288.0, "t*km", formula="2.40 * site_transport_km", provider="bg-transport-truck"),
                _ex("sdc-el", "pf-electricity", "PRODUCT", "INPUT", 18.0, "kWh", provider="bg-elec-us"),
            ],
        },
        {
            "id": "fg-site-delivery-clt", "name": "Site Delivery & Crane Erection — CLT (A4-A5)", "category": "Construction / A4-A5",
            "location": "US", "stage": "A4-A5", "subsystem": "Construction (A4-A5)", "canvas_x": 460, "canvas_y": 380,
            "exchanges": [
                _ex("sdw-ref", "pf-site-delivery", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("sdw-trk", "pf-truck-freight", "PRODUCT", "INPUT", 58.2, "t*km", formula="(clt_density_kg_m3 / 1000) * site_transport_km", provider="bg-transport-truck"),
                _ex("sdw-el", "pf-electricity", "PRODUCT", "INPUT", 11.0, "kWh", provider="bg-elec-us"),
            ],
        },
        {
            "id": "fg-conc-eol", "name": "Concrete Demolition, Crushing & Landfill (C1-C4)", "category": "Construction / C1-C4",
            "location": "US", "stage": "C1-C4", "subsystem": "End-of-Life (C1-C4)", "canvas_x": 460, "canvas_y": 250,
            "exchanges": [
                _ex("ceol-ref", "pf-conc-eol", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("ceol-lf", "wf-landfill", "WASTE", "OUTPUT", 1600.0, "kg", provider="bg-landfill-msw"),
                _ex("ceol-trk", "pf-truck-freight", "PRODUCT", "INPUT", 96.0, "t*km", provider="bg-transport-truck"),
                _ex("ceol-reb-cr", "pf-rebar-bof", "PRODUCT", "OUTPUT", 80.5, "kg", formula="rebar_kg_m3 * 0.70", is_avoided=True, provider="bg-rebar-bof", comment="Module D steel scrap recovery credit"),
            ],
        },
        {
            "id": "fg-clt-eol", "name": "CLT Deconstruction & Biomass CHP Recovery (C1-C4 & D)", "category": "Construction / C1-C4 & D",
            "location": "DE", "stage": "D", "subsystem": "End-of-Life & Module D", "canvas_x": 460, "canvas_y": 500,
            "exchanges": [
                _ex("weol-ref", "pf-clt-eol", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("weol-chp", "wf-incineration", "WASTE", "OUTPUT", 363.75, "kg", formula="clt_density_kg_m3 * clt_chp_recovery_rate", provider="bg-incineration-chp"),
                _ex("weol-lf", "wf-landfill", "WASTE", "OUTPUT", 121.25, "kg", formula="clt_density_kg_m3 * (1 - clt_chp_recovery_rate)", provider="bg-landfill-msw"),
            ],
        },
        # Top-Level EPD Structural Variants
        {
            "id": "fg-beam-opc-concrete", "name": "EPD System: Reinforced OPC Concrete (CEM I + BOF Rebar, 1 m3)", "category": "Product Systems / EPD",
            "location": "US", "stage": "A1-A3", "subsystem": "Functional Unit (1 m3)", "canvas_x": 840, "canvas_y": 100,
            "exchanges": [
                _ex("opc-ref", "pf-opc-concrete-el", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("opc-cem", "pf-cement-opc", "PRODUCT", "INPUT", 360.0, "kg", formula="concrete_cement_kg_m3", provider="bg-cement-opc"),
                _ex("opc-agg", "pf-aggregate", "PRODUCT", "INPUT", 1850.0, "kg", provider="bg-aggregate"),
                _ex("opc-reb", "pf-rebar-bof", "PRODUCT", "INPUT", 115.0, "kg", formula="rebar_kg_m3", provider="bg-rebar-bof"),
                _ex("opc-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.18, "m3"),
                _ex("opc-del", "pf-site-delivery", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-site-delivery-conc"),
                _ex("opc-eol", "pf-conc-eol", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-conc-eol"),
            ],
        },
        {
            "id": "fg-beam-scm-concrete", "name": "EPD System: Low-Carbon SCM Concrete (CEM III + EAF Rebar, 1 m3)", "category": "Product Systems / EPD",
            "location": "US", "stage": "A1-A3", "subsystem": "Functional Unit (1 m3)", "canvas_x": 840, "canvas_y": 260,
            "exchanges": [
                _ex("scmb-ref", "pf-scm-concrete-el", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("scmb-cem", "pf-cement-scm", "PRODUCT", "INPUT", 360.0, "kg", formula="concrete_cement_kg_m3", provider="bg-cement-scm"),
                _ex("scmb-agg", "pf-aggregate", "PRODUCT", "INPUT", 1850.0, "kg", provider="bg-aggregate"),
                _ex("scmb-reb", "pf-rebar-eaf", "PRODUCT", "INPUT", 115.0, "kg", formula="rebar_kg_m3", provider="bg-rebar-eaf"),
                _ex("scmb-wat", "ef-water-consumed", "ELEMENTARY", "INPUT", 0.18, "m3"),
                _ex("scmb-del", "pf-site-delivery", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-site-delivery-conc"),
                _ex("scmb-eol", "pf-conc-eol", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-conc-eol"),
            ],
        },
        {
            "id": "fg-beam-clt-timber", "name": "EPD System: Cross-Laminated Mass Timber CLT (1 m3)", "category": "Product Systems / EPD",
            "location": "US", "stage": "A1-A3", "subsystem": "Functional Unit (1 m3)", "canvas_x": 840, "canvas_y": 420,
            "description": "Demonstrates biogenic carbon uptake in A1-A3 and biomass CHP energy substitution in Module D.",
            "exchanges": [
                _ex("cltb-ref", "pf-clt-timber-el", "PRODUCT", "OUTPUT", 1.0, "m3", is_reference=True),
                _ex("cltb-mfg", "pf-clt-mfg", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-clt-panel-mfg"),
                _ex("cltb-fst", "pf-rebar-eaf", "PRODUCT", "INPUT", 12.0, "kg", provider="bg-rebar-eaf", comment="Steel screws & shear brackets"),
                _ex("cltb-del", "pf-site-delivery", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-site-delivery-clt"),
                _ex("cltb-eol", "pf-clt-eol", "PRODUCT", "INPUT", 1.0, "m3", provider="fg-clt-eol"),
            ],
        },
    ]

    scenarios = [
        {"id": "scen-opc", "name": "OPC Concrete (CEM I + BOF, 1 m3)", "target_process_id": "fg-beam-opc-concrete", "functional_unit_amount": 1.0, "functional_unit_unit": "m3", "parameter_overrides": {}},
        {"id": "scen-scm", "name": "Low-Carbon SCM Concrete (1 m3)", "target_process_id": "fg-beam-scm-concrete", "functional_unit_amount": 1.0, "functional_unit_unit": "m3", "parameter_overrides": {}},
        {"id": "scen-clt", "name": "Mass Timber CLT (1 m3)", "target_process_id": "fg-beam-clt-timber", "functional_unit_amount": 1.0, "functional_unit_unit": "m3", "parameter_overrides": {}},
    ]

    return {
        "project_id": "proj-construction-epd",
        "name": "Construction & EPD Benchmark (OPC Concrete vs. SCM vs. CLT Mass Timber)",
        "description": "EN 15804+A2 / ISO 21930 & BEES+ comparative structural building benchmark showcasing biogenic carbon sequestration and CHP Module D credits.",
        "functional_unit": "1 m3 equivalent structural element",
        "default_process_id": "fg-beam-clt-timber",
        "default_method_id": "en15804-a2",
        "parameters": parameters,
        "processes": processes,
        "scenarios": scenarios,
    }


def get_energy_transition_project() -> dict[str, Any]:
    """Project 3: Clean Power Generation & Decarbonization Benchmark (1 MWh)."""
    parameters = [
        {"id": "ep-loss", "name": "transmission_loss_frac", "scope": "PROJECT", "value": 0.055, "unit": "fraction", "min_value": 0.02, "max_value": 0.12, "description": "High/medium voltage grid transmission & distribution loss fraction"},
    ]

    def _mwh_proc(pid: str, name: str, loc: str, prov: str, y: int) -> dict[str, Any]:
        return {
            "id": pid, "name": name, "category": "Product Systems / Power (1 MWh)",
            "location": loc, "stage": "A1-A3", "subsystem": "Power Generation", "canvas_x": 420, "canvas_y": y,
            "exchanges": [
                _ex(f"{pid}-ref", "pf-power-1mwh", "PRODUCT", "OUTPUT", 1.0, "MWh", is_reference=True),
                _ex(f"{pid}-el", "pf-electricity", "PRODUCT", "INPUT", 1055.0, "kWh", formula="1000 * (1 + transmission_loss_frac)", provider=prov),
            ],
        }

    processes = [
        _mwh_proc("fg-power-solar-ca", "1 MWh Delivered Power — Utility Solar PV (US-CA)", "US-CA", "bg-elec-solar-pv", 80),
        _mwh_proc("fg-power-wind-pa", "1 MWh Delivered Power — Onshore Wind 4 MW (US-PA)", "US-PA", "bg-elec-wind-onshore", 210),
        _mwh_proc("fg-power-ngcc-us", "1 MWh Delivered Power — Natural Gas CCGT (US)", "US", "bg-elec-ngcc", 340),
        _mwh_proc("fg-power-grid-us", "1 MWh Delivered Power — US Average Grid Mix", "US", "bg-elec-us", 470),
        _mwh_proc("fg-power-grid-no", "1 MWh Delivered Power — Norway Hydro Grid", "NO", "bg-elec-no", 600),
    ]

    scenarios = [
        {"id": "scen-pwr-solar", "name": "Solar PV (US-CA, 1 MWh)", "target_process_id": "fg-power-solar-ca", "functional_unit_amount": 1.0, "functional_unit_unit": "MWh", "parameter_overrides": {}},
        {"id": "scen-pwr-wind", "name": "Onshore Wind (US-PA, 1 MWh)", "target_process_id": "fg-power-wind-pa", "functional_unit_amount": 1.0, "functional_unit_unit": "MWh", "parameter_overrides": {}},
        {"id": "scen-pwr-ngcc", "name": "Natural Gas CCGT (US, 1 MWh)", "target_process_id": "fg-power-ngcc-us", "functional_unit_amount": 1.0, "functional_unit_unit": "MWh", "parameter_overrides": {}},
        {"id": "scen-pwr-us", "name": "US Grid Mix (1 MWh)", "target_process_id": "fg-power-grid-us", "functional_unit_amount": 1.0, "functional_unit_unit": "MWh", "parameter_overrides": {}},
    ]

    return {
        "project_id": "proj-energy-transition",
        "name": "Power Generation & Decarbonization Benchmark (1 MWh)",
        "description": "Compares Utility Solar PV (US-CA), Onshore Wind (US-PA), Natural Gas CCGT, US Grid, and Norway Hydro across IPCC GWP20/100, CED, AWARE, and TRACI 2.2 regionalized indicators.",
        "functional_unit": "1 MWh delivered electricity",
        "default_process_id": "fg-power-solar-ca",
        "default_method_id": "ipcc-2021-gwp100",
        "parameters": parameters,
        "processes": processes,
        "scenarios": scenarios,
    }
