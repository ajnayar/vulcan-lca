"""Canonical Elementary Flow Registry and comprehensive 27-method LCIA Catalog for VU.LCA.N.

Covers:
- Multi-Issue: EF 3.1, EF 3.0, ReCiPe 2016 Midpoint (H/I/E) & Endpoint (H), TRACI 2.2 (regionalized) & 2.1,
  IMPACT World+ v2.1, CML-IA v4.8, ILCD 2011 Midpoint+, IMPACT 2002+
- Single-Issue & Specialized: IPCC 2021 AR6 (GWP100, GWP20, GWP500, GTP100), AWARE v1.2 (regionalized),
  USEtox 2, CED, CExD, MarILCA, Crustal Scarcity Indicator (CSI)
- Regional, Sector & Monetary: EN 15804+A2 / ISO 21930, Ecological Scarcity 2021 (Swiss UBP),
  BEES+, Environmental Prices (EUR), EPS 2020d (ELU)
"""

from __future__ import annotations

from typing import Any


def get_canonical_elementary_flows() -> list[dict[str, Any]]:
    return [
        # Greenhouse gases — Air
        {"id": "ef-co2-fossil", "name": "Carbon dioxide, fossil", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "124-38-9", "synonyms": ["CO2", "Carbon dioxide", "Carbon dioxide, in air"]},
        {"id": "ef-co2-biogenic", "name": "Carbon dioxide, non-fossil (biogenic)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "124-38-9", "synonyms": ["CO2, biogenic", "Carbon dioxide, biogenic"]},
        {"id": "ef-co2-luluc", "name": "Carbon dioxide, from soil or biomass stock (LULUC)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "124-38-9", "synonyms": ["CO2, land transformation"]},
        {"id": "ef-ch4-fossil", "name": "Methane, fossil", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "74-82-8", "synonyms": ["CH4", "Methane"]},
        {"id": "ef-ch4-biogenic", "name": "Methane, non-fossil (biogenic)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "74-82-8", "synonyms": ["CH4, biogenic"]},
        {"id": "ef-n2o", "name": "Dinitrogen monoxide (N2O)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "10024-97-2", "synonyms": ["N2O", "Nitrous oxide"]},
        {"id": "ef-cf4", "name": "Methane, tetrafluoro-, R-14 (CF4)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "75-73-0", "synonyms": ["CF4", "Tetrafluoromethane", "PFC-14"]},
        {"id": "ef-sf6", "name": "Sulfur hexafluoride (SF6)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "2551-62-4", "synonyms": ["SF6"]},
        {"id": "ef-cfc11", "name": "Methane, trichlorofluoro-, CFC-11", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "75-69-4", "synonyms": ["CFC-11", "R-11"]},
        # Air pollutants
        {"id": "ef-so2", "name": "Sulfur dioxide", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "7446-09-5", "synonyms": ["SO2", "SOx", "Sulfur oxides"]},
        {"id": "ef-nox", "name": "Nitrogen oxides", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "11104-93-1", "synonyms": ["NOx", "Nitrogen dioxide", "NO2"]},
        {"id": "ef-nh3", "name": "Ammonia", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "non-urban air", "cas_number": "7664-41-7", "synonyms": ["NH3"]},
        {"id": "ef-nmvoc", "name": "NMVOC, non-methane volatile organic compounds", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "", "synonyms": ["NMVOC", "VOC"]},
        {"id": "ef-pm25", "name": "Particulates, < 2.5 um (PM2.5)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "", "synonyms": ["PM2.5", "Particulate matter < 2.5 um"]},
        {"id": "ef-co", "name": "Carbon monoxide, fossil", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "630-08-0", "synonyms": ["CO"]},
        {"id": "ef-pah", "name": "PAH, polycyclic aromatic hydrocarbons", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "urban air close to ground", "cas_number": "130498-29-2", "synonyms": ["PAH", "Benzo(a)pyrene"]},
        {"id": "ef-hg-air", "name": "Mercury", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "7439-97-6", "synonyms": ["Hg"]},
        {"id": "ef-pb-air", "name": "Lead", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "7439-92-1", "synonyms": ["Pb"]},
        {"id": "ef-cd-air", "name": "Cadmium", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "7440-43-9", "synonyms": ["Cd"]},
        {"id": "ef-radon-222", "name": "Radon-222", "flow_type": "ELEMENTARY", "unit": "kBq", "compartment": "Air", "sub_compartment": "unspecified", "cas_number": "14859-67-7", "synonyms": ["Rn-222"]},
        # Water emissions (short-term & long-term >100y)
        {"id": "ef-po4-water", "name": "Phosphate", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "14265-44-2", "synonyms": ["PO4", "Phosphorus, water"]},
        {"id": "ef-no3-water", "name": "Nitrate", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "14797-55-8", "synonyms": ["NO3"]},
        {"id": "ef-cod-water", "name": "COD, Chemical Oxygen Demand", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "", "synonyms": ["COD"]},
        {"id": "ef-cu-water", "name": "Copper, ion", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "15158-11-9", "synonyms": ["Copper II", "Cu2+"]},
        {"id": "ef-ni-water", "name": "Nickel, ion", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "14701-22-5", "synonyms": ["Nickel II", "Ni2+"]},
        {"id": "ef-co-water", "name": "Cobalt, ion", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "surface water", "cas_number": "22541-53-3", "synonyms": ["Cobalt II", "Co2+"]},
        {"id": "ef-zn-water-lt", "name": "Zinc, ion (long-term >100y)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "ground-, long-term", "is_long_term": True, "cas_number": "23713-49-7", "synonyms": ["Zinc, long-term"]},
        {"id": "ef-cd-water-lt", "name": "Cadmium, ion (long-term >100y)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "ground-, long-term", "is_long_term": True, "cas_number": "22537-48-0", "synonyms": ["Cadmium, long-term"]},
        {"id": "ef-as-water-lt", "name": "Arsenic, ion (long-term >100y)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "ground-, long-term", "is_long_term": True, "cas_number": "17428-41-0", "synonyms": ["Arsenic, long-term"]},
        # Soil & Marine litter
        {"id": "ef-pb-soil", "name": "Lead (soil)", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Soil", "sub_compartment": "industrial", "cas_number": "7439-92-1", "synonyms": ["Lead, soil"]},
        {"id": "ef-macroplastic-marine", "name": "Plastic, macroplastic litter", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "ocean", "cas_number": "", "synonyms": ["Macroplastic", "Marine plastic debris"]},
        {"id": "ef-microplastic-marine", "name": "Plastic, microplastic particles", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Water", "sub_compartment": "ocean", "cas_number": "", "synonyms": ["Microplastic"]},
        # Resources: water, land, primary energy, minerals
        {"id": "ef-water-consumed", "name": "Water, fresh, consumed", "flow_type": "ELEMENTARY", "unit": "m3", "compartment": "Resource", "sub_compartment": "in water", "cas_number": "7732-18-5", "synonyms": ["Water, cooling", "Water, river", "Water consumption"]},
        {"id": "ef-land-occ", "name": "Occupation, industrial area", "flow_type": "ELEMENTARY", "unit": "m2*yr", "compartment": "Resource", "sub_compartment": "land", "cas_number": "", "synonyms": ["Land occupation"]},
        {"id": "ef-energy-coal", "name": "Coal, hard, in ground", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "", "synonyms": ["Hard coal, resource"]},
        {"id": "ef-energy-gas", "name": "Gas, natural, in ground", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "", "synonyms": ["Natural gas, resource"]},
        {"id": "ef-energy-oil", "name": "Oil, crude, in ground", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "", "synonyms": ["Crude oil, resource"]},
        {"id": "ef-energy-uranium", "name": "Energy, nuclear (uranium in ground)", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "", "synonyms": ["Uranium, resource"]},
        {"id": "ef-energy-hydro", "name": "Energy, potential (hydropower)", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in water", "cas_number": "", "synonyms": ["Hydropower, resource"]},
        {"id": "ef-energy-wind", "name": "Energy, kinetic (wind)", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in air", "cas_number": "", "synonyms": ["Wind energy, resource"]},
        {"id": "ef-energy-solar", "name": "Energy, solar, converted", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "in air", "cas_number": "", "synonyms": ["Solar energy, resource"]},
        {"id": "ef-energy-biomass", "name": "Energy, biomass (renewable)", "flow_type": "ELEMENTARY", "unit": "MJ", "compartment": "Resource", "sub_compartment": "biotic", "cas_number": "", "synonyms": ["Biomass energy, resource"]},
        {"id": "ef-ore-bauxite", "name": "Aluminium, in bauxite ore", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "7429-90-5", "synonyms": ["Bauxite, in ground"]},
        {"id": "ef-ore-lithium", "name": "Lithium, in ground", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "7439-93-2", "synonyms": ["Lithium, in brine"]},
        {"id": "ef-ore-cobalt", "name": "Cobalt, in ground", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "7440-48-4", "synonyms": ["Cobalt ore"]},
        {"id": "ef-ore-nickel", "name": "Nickel, in ground", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "7440-02-0", "synonyms": ["Nickel ore"]},
        {"id": "ef-ore-copper", "name": "Copper, in ground", "flow_type": "ELEMENTARY", "unit": "kg", "compartment": "Resource", "sub_compartment": "in ground", "cas_number": "7440-50-8", "synonyms": ["Copper ore"]},
    ]


def _cf(flow_id: str, value: float, location: str = "GLO", is_long_term: bool = False) -> dict[str, Any]:
    return {"flow_id": flow_id, "location": location, "value": value, "is_long_term": is_long_term}


# Shared regionalized AWARE v1.2 country/watershed water scarcity factors (m3 world eq / m3 consumed)
AWARE_REGIONAL_CFS: list[dict[str, Any]] = [
    _cf("ef-water-consumed", 42.95, "GLO"),
    _cf("ef-water-consumed", 33.30, "US"),
    _cf("ef-water-consumed", 78.40, "US-CA"),
    _cf("ef-water-consumed", 14.80, "US-PA"),
    _cf("ef-water-consumed", 1.37, "DE"),
    _cf("ef-water-consumed", 42.20, "CN"),
    _cf("ef-water-consumed", 0.51, "NO"),
    _cf("ef-water-consumed", 54.60, "AU"),
    _cf("ef-water-consumed", 2.14, "BR"),
    _cf("ef-water-consumed", 58.90, "IN"),
    _cf("ef-water-consumed", 68.50, "CL"),
    _cf("ef-water-consumed", 4.10, "CD"),
    _cf("ef-water-consumed", 3.85, "FR"),
    _cf("ef-water-consumed", 6.20, "GB"),
    _cf("ef-water-consumed", 2.65, "CA"),
    _cf("ef-water-consumed", 18.40, "JP"),
    _cf("ef-water-consumed", 42.95, "RoW"),
]


def _ghg_cfs(ch4_f: float, ch4_b: float, n2o: float, cf4: float, sf6: float, include_bio: float = 0.0, luluc: float = 1.0) -> list[dict[str, Any]]:
    factors = [
        _cf("ef-co2-fossil", 1.0),
        _cf("ef-co2-luluc", luluc),
        _cf("ef-ch4-fossil", ch4_f),
        _cf("ef-ch4-biogenic", ch4_b),
        _cf("ef-n2o", n2o),
        _cf("ef-cf4", cf4),
        _cf("ef-sf6", sf6),
    ]
    if include_bio != 0.0:
        factors.append(_cf("ef-co2-biogenic", include_bio))
    return factors


def _ef_categories(method_id: str, gwp_ch4_f: float = 29.8, gwp_n2o: float = 273.0) -> list[dict[str, Any]]:
    """Build the 16 official EU Environmental Footprint (EF 3.0 / 3.1) categories with JRC NF & WF."""
    return [
        {
            "id": f"{method_id}-cc", "name": "Climate change", "short_name": "Climate Change",
            "unit": "kg CO2 eq", "damage_area": "Midpoint",
            "normalization_factor": 7550.0, "weighting_factor": 21.06,
            "factors": _ghg_cfs(gwp_ch4_f, gwp_ch4_f - 2.8, gwp_n2o, 7380.0, 24300.0, include_bio=0.0),
        },
        {
            "id": f"{method_id}-odp", "name": "Ozone depletion", "short_name": "Ozone Depletion",
            "unit": "kg CFC-11 eq", "damage_area": "Midpoint",
            "normalization_factor": 0.0523, "weighting_factor": 6.31,
            "factors": [_cf("ef-cfc11", 1.0), _cf("ef-n2o", 0.017)],
        },
        {
            "id": f"{method_id}-ir", "name": "Ionising radiation", "short_name": "Ionising Rad.",
            "unit": "kBq U-235 eq", "damage_area": "Midpoint",
            "normalization_factor": 4220.0, "weighting_factor": 5.01,
            "factors": [_cf("ef-radon-222", 0.00025), _cf("ef-energy-uranium", 0.018)],
        },
        {
            "id": f"{method_id}-pocp", "name": "Photochemical ozone formation", "short_name": "Photo. Ozone",
            "unit": "kg NMVOC eq", "damage_area": "Midpoint",
            "normalization_factor": 40.9, "weighting_factor": 4.78,
            "factors": [_cf("ef-nmvoc", 1.0), _cf("ef-nox", 1.0), _cf("ef-so2", 0.081), _cf("ef-co", 0.0456), _cf("ef-ch4-fossil", 0.0101)],
        },
        {
            "id": f"{method_id}-pm", "name": "Particulate matter", "short_name": "Particulate Matter",
            "unit": "disease inc.", "damage_area": "Midpoint",
            "normalization_factor": 5.95e-4, "weighting_factor": 8.96,
            "factors": [_cf("ef-pm25", 6.29e-4), _cf("ef-so2", 1.32e-5), _cf("ef-nox", 6.48e-6), _cf("ef-nh3", 1.67e-5)],
        },
        {
            "id": f"{method_id}-htnc", "name": "Human toxicity, non-cancer", "short_name": "Hum. Tox. (NC)",
            "unit": "CTUh", "damage_area": "Midpoint",
            "normalization_factor": 1.29e-4, "weighting_factor": 1.84,
            "factors": [
                _cf("ef-hg-air", 1.6e-3), _cf("ef-pb-air", 1.5e-5), _cf("ef-cd-air", 6.1e-4),
                _cf("ef-pb-soil", 1.8e-6), _cf("ef-zn-water-lt", 2.9e-7, is_long_term=True),
                _cf("ef-cd-water-lt", 4.4e-4, is_long_term=True), _cf("ef-as-water-lt", 2.1e-4, is_long_term=True),
            ],
        },
        {
            "id": f"{method_id}-htc", "name": "Human toxicity, cancer", "short_name": "Hum. Tox. (C)",
            "unit": "CTUh", "damage_area": "Midpoint",
            "normalization_factor": 1.73e-5, "weighting_factor": 2.13,
            "factors": [
                _cf("ef-pah", 2.7e-4), _cf("ef-cd-air", 1.2e-4), _cf("ef-ni-water", 1.9e-6),
                _cf("ef-as-water-lt", 8.5e-5, is_long_term=True), _cf("ef-cd-water-lt", 6.2e-5, is_long_term=True),
            ],
        },
        {
            "id": f"{method_id}-ap", "name": "Acidification", "short_name": "Acidification",
            "unit": "mol H+ eq", "damage_area": "Midpoint",
            "normalization_factor": 55.6, "weighting_factor": 6.20,
            "factors": [_cf("ef-so2", 1.31), _cf("ef-nox", 0.74), _cf("ef-nh3", 3.02)],
        },
        {
            "id": f"{method_id}-epf", "name": "Eutrophication, freshwater", "short_name": "Eutroph. Freshw.",
            "unit": "kg P eq", "damage_area": "Midpoint",
            "normalization_factor": 1.61, "weighting_factor": 2.80,
            "factors": [_cf("ef-po4-water", 0.326)],
        },
        {
            "id": f"{method_id}-epm", "name": "Eutrophication, marine", "short_name": "Eutroph. Marine",
            "unit": "kg N eq", "damage_area": "Midpoint",
            "normalization_factor": 19.5, "weighting_factor": 2.96,
            "factors": [_cf("ef-no3-water", 0.226), _cf("ef-nox", 0.389), _cf("ef-nh3", 0.092), _cf("ef-cod-water", 0.022)],
        },
        {
            "id": f"{method_id}-ept", "name": "Eutrophication, terrestrial", "short_name": "Eutroph. Terr.",
            "unit": "mol N eq", "damage_area": "Midpoint",
            "normalization_factor": 177.0, "weighting_factor": 3.71,
            "factors": [_cf("ef-nox", 4.26), _cf("ef-nh3", 13.47)],
        },
        {
            "id": f"{method_id}-etox", "name": "Ecotoxicity, freshwater", "short_name": "Ecotox. Freshw.",
            "unit": "CTUe", "damage_area": "Midpoint",
            "normalization_factor": 56700.0, "weighting_factor": 1.92,
            "factors": [
                _cf("ef-cu-water", 55100.0), _cf("ef-ni-water", 14200.0), _cf("ef-co-water", 8900.0),
                _cf("ef-pah", 18500.0), _cf("ef-zn-water-lt", 38600.0, is_long_term=True),
                _cf("ef-cd-water-lt", 112000.0, is_long_term=True), _cf("ef-as-water-lt", 21400.0, is_long_term=True),
            ],
        },
        {
            "id": f"{method_id}-lu", "name": "Land use", "short_name": "Land Use",
            "unit": "Pt", "damage_area": "Midpoint",
            "normalization_factor": 819000.0, "weighting_factor": 7.94,
            "factors": [_cf("ef-land-occ", 79.4)],
        },
        {
            "id": f"{method_id}-wu", "name": "Water use (AWARE)", "short_name": "Water Use",
            "unit": "m3 depriv.", "damage_area": "Midpoint",
            "normalization_factor": 11500.0, "weighting_factor": 8.51,
            "factors": list(AWARE_REGIONAL_CFS),
        },
        {
            "id": f"{method_id}-adpf", "name": "Resource use, fossils", "short_name": "Fossil Resources",
            "unit": "MJ", "damage_area": "Midpoint",
            "normalization_factor": 65000.0, "weighting_factor": 8.32,
            "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0), _cf("ef-energy-uranium", 1.0)],
        },
        {
            "id": f"{method_id}-adpm", "name": "Resource use, minerals and metals", "short_name": "Minerals & Metals",
            "unit": "kg Sb eq", "damage_area": "Midpoint",
            "normalization_factor": 0.0636, "weighting_factor": 7.55,
            "factors": [
                _cf("ef-ore-bauxite", 1.09e-9), _cf("ef-ore-lithium", 1.15e-5),
                _cf("ef-ore-cobalt", 1.57e-5), _cf("ef-ore-nickel", 6.53e-5), _cf("ef-ore-copper", 1.37e-3),
            ],
        },
    ]


def _recipe_midpoint(method_id: str, perspective: str) -> dict[str, Any]:
    """ReCiPe 2016 Midpoint across Individualist (I), Hierarchist (H), Egalitarian (E)."""
    if perspective == "I":
        gwp = _ghg_cfs(82.5, 79.7, 273.0, 5300.0, 18300.0)
        lt_scale = 0.05
        desc = "ReCiPe 2016 Midpoint (Individualist — 20-year optimistic short-term perspective)."
    elif perspective == "E":
        gwp = _ghg_cfs(7.95, 5.2, 130.0, 10600.0, 34100.0)
        lt_scale = 1.8
        desc = "ReCiPe 2016 Midpoint (Egalitarian — 1000-year precautionary perspective)."
    else:
        gwp = _ghg_cfs(29.8, 27.0, 273.0, 7380.0, 24300.0)
        lt_scale = 1.0
        desc = "ReCiPe 2016 Midpoint (Hierarchist — consensus 100-year perspective, 18 midpoint categories)."

    return {
        "id": method_id,
        "name": f"ReCiPe 2016 Midpoint ({perspective})",
        "version": "1.1",
        "group": "MULTI_ISSUE",
        "level": "MIDPOINT",
        "geographic_focus": "Global (European origin)",
        "perspective": perspective,
        "supports_lt_toggle": True,
        "supports_biogenic_toggle": True,
        "has_normalization": True,
        "has_weighting": False,
        "single_score_unit": "Pt",
        "description": desc,
        "categories": [
            {"id": f"{method_id}-gw", "name": "Global warming", "short_name": "Global Warming", "unit": "kg CO2 eq", "damage_area": "Midpoint", "normalization_factor": 7990.0, "factors": gwp},
            {"id": f"{method_id}-sod", "name": "Stratospheric ozone depletion", "short_name": "Ozone Depl.", "unit": "kg CFC11 eq", "damage_area": "Midpoint", "normalization_factor": 0.06, "factors": [_cf("ef-cfc11", 1.0), _cf("ef-n2o", 0.011)]},
            {"id": f"{method_id}-ir", "name": "Ionizing radiation", "short_name": "Ionizing Rad.", "unit": "kBq Co-60 eq", "damage_area": "Midpoint", "normalization_factor": 480.0, "factors": [_cf("ef-radon-222", 0.00015), _cf("ef-energy-uranium", 0.009)]},
            {"id": f"{method_id}-ofh", "name": "Ozone formation, Human health", "short_name": "Ozone (Health)", "unit": "kg NOx eq", "damage_area": "Midpoint", "normalization_factor": 20.6, "factors": [_cf("ef-nox", 1.0), _cf("ef-nmvoc", 0.18), _cf("ef-co", 0.02)]},
            {"id": f"{method_id}-pm", "name": "Fine particulate matter formation", "short_name": "PM2.5 Form.", "unit": "kg PM2.5 eq", "damage_area": "Midpoint", "normalization_factor": 25.6, "factors": [_cf("ef-pm25", 1.0), _cf("ef-so2", 0.29), _cf("ef-nox", 0.11), _cf("ef-nh3", 0.24)]},
            {"id": f"{method_id}-ofe", "name": "Ozone formation, Terrestrial ecosystems", "short_name": "Ozone (Eco)", "unit": "kg NOx eq", "damage_area": "Midpoint", "normalization_factor": 17.8, "factors": [_cf("ef-nox", 1.0), _cf("ef-nmvoc", 0.29)]},
            {"id": f"{method_id}-ta", "name": "Terrestrial acidification", "short_name": "Acidification", "unit": "kg SO2 eq", "damage_area": "Midpoint", "normalization_factor": 41.0, "factors": [_cf("ef-so2", 1.0), _cf("ef-nox", 0.36), _cf("ef-nh3", 1.96)]},
            {"id": f"{method_id}-fe", "name": "Freshwater eutrophication", "short_name": "Freshw. Eutr.", "unit": "kg P eq", "damage_area": "Midpoint", "normalization_factor": 0.65, "factors": [_cf("ef-po4-water", 0.33)]},
            {"id": f"{method_id}-me", "name": "Marine eutrophication", "short_name": "Marine Eutr.", "unit": "kg N eq", "damage_area": "Midpoint", "normalization_factor": 4.62, "factors": [_cf("ef-no3-water", 0.23), _cf("ef-nox", 0.039), _cf("ef-nh3", 0.013)]},
            {"id": f"{method_id}-tet", "name": "Terrestrial ecotoxicity", "short_name": "Terr. Ecotox.", "unit": "kg 1,4-DCB", "damage_area": "Midpoint", "normalization_factor": 1040.0, "factors": [_cf("ef-pb-soil", 8.5), _cf("ef-pb-air", 45.0), _cf("ef-hg-air", 320.0), _cf("ef-cd-air", 190.0)]},
            {"id": f"{method_id}-fet", "name": "Freshwater ecotoxicity", "short_name": "Freshw. Ecotox.", "unit": "kg 1,4-DCB", "damage_area": "Midpoint", "normalization_factor": 1.23, "factors": [_cf("ef-cu-water", 14.5), _cf("ef-ni-water", 6.2), _cf("ef-co-water", 4.1), _cf("ef-zn-water-lt", 11.2 * lt_scale, is_long_term=True), _cf("ef-cd-water-lt", 38.0 * lt_scale, is_long_term=True)]},
            {"id": f"{method_id}-met", "name": "Marine ecotoxicity", "short_name": "Marine Ecotox.", "unit": "kg 1,4-DCB", "damage_area": "Midpoint", "normalization_factor": 1.03, "factors": [_cf("ef-cu-water", 19.2), _cf("ef-ni-water", 8.4), _cf("ef-zn-water-lt", 14.8 * lt_scale, is_long_term=True), _cf("ef-cd-water-lt", 44.0 * lt_scale, is_long_term=True)]},
            {"id": f"{method_id}-htc", "name": "Human carcinogenic toxicity", "short_name": "Hum. Tox. (C)", "unit": "kg 1,4-DCB", "damage_area": "Midpoint", "normalization_factor": 2.77, "factors": [_cf("ef-pah", 210.0), _cf("ef-cd-air", 84.0), _cf("ef-as-water-lt", 62.0 * lt_scale, is_long_term=True)]},
            {"id": f"{method_id}-htnc", "name": "Human non-carcinogenic toxicity", "short_name": "Hum. Tox. (NC)", "unit": "kg 1,4-DCB", "damage_area": "Midpoint", "normalization_factor": 149.0, "factors": [_cf("ef-hg-air", 2400.0), _cf("ef-pb-air", 190.0), _cf("ef-zn-water-lt", 8.5 * lt_scale, is_long_term=True), _cf("ef-cd-water-lt", 310.0 * lt_scale, is_long_term=True)]},
            {"id": f"{method_id}-lu", "name": "Land use", "short_name": "Land Use", "unit": "m2a crop eq", "damage_area": "Midpoint", "normalization_factor": 6170.0, "factors": [_cf("ef-land-occ", 0.73)]},
            {"id": f"{method_id}-mrs", "name": "Mineral resource scarcity", "short_name": "Minerals", "unit": "kg Cu eq", "damage_area": "Midpoint", "normalization_factor": 120000.0, "factors": [_cf("ef-ore-bauxite", 0.085), _cf("ef-ore-lithium", 2.4), _cf("ef-ore-cobalt", 7.8), _cf("ef-ore-nickel", 3.1), _cf("ef-ore-copper", 1.0)]},
            {"id": f"{method_id}-frs", "name": "Fossil resource scarcity", "short_name": "Fossils", "unit": "kg oil eq", "damage_area": "Midpoint", "normalization_factor": 980.0, "factors": [_cf("ef-energy-oil", 0.0238), _cf("ef-energy-gas", 0.0214), _cf("ef-energy-coal", 0.0245)]},
            {"id": f"{method_id}-wc", "name": "Water consumption", "short_name": "Water Cons.", "unit": "m3", "damage_area": "Midpoint", "normalization_factor": 267.0, "factors": [_cf("ef-water-consumed", 1.0)]},
        ],
    }


def get_lcia_methods_catalog() -> list[dict[str, Any]]:
    """Return all 27 LCIA methods across Multi-Issue, Single-Issue, and Regional/Sector/Monetary groups."""
    methods: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # GROUP 1: MULTI-ISSUE METHODS (MIDPOINT & ENDPOINT)
    # ------------------------------------------------------------------
    methods.append(
        {
            "id": "ef-3.1",
            "name": "EF 3.1 (Environmental Footprint)",
            "version": "3.1",
            "group": "MULTI_ISSUE",
            "level": "COMBINED",
            "geographic_focus": "Europe / Global",
            "perspective": "H",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": True,
            "has_normalization": True,
            "has_weighting": True,
            "single_score_unit": "mPt",
            "description": "European Commission PEF 3.1 method covering 16 midpoint impact categories with official JRC global normalization and weighting to Single Score.",
            "categories": _ef_categories("ef-3.1", gwp_ch4_f=29.8, gwp_n2o=273.0),
        }
    )
    methods.append(
        {
            "id": "ef-3.0",
            "name": "EF 3.0 (Environmental Footprint)",
            "version": "3.0",
            "group": "MULTI_ISSUE",
            "level": "COMBINED",
            "geographic_focus": "Europe",
            "perspective": "H",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": True,
            "has_normalization": True,
            "has_weighting": True,
            "single_score_unit": "mPt",
            "description": "EU Product Environmental Footprint 3.0 (AR5 GHG factors) with 16 midpoint categories and PEF weighting.",
            "categories": _ef_categories("ef-3.0", gwp_ch4_f=36.8, gwp_n2o=298.0),
        }
    )

    methods.append(_recipe_midpoint("recipe-2016-mid-h", "H"))
    methods.append(_recipe_midpoint("recipe-2016-mid-i", "I"))
    methods.append(_recipe_midpoint("recipe-2016-mid-e", "E"))

    # ReCiPe 2016 Endpoint across all 3 cultural perspectives (H/A, I/A, E/A)
    for persp, mid, w_hh, w_eco, w_res, hh_scale, lt_scale, p_desc in [
        ("H", "recipe-2016-end-h", 400.0, 400.0, 200.0, 1.0, 1.0, "Hierarchist consensus 100-yr perspective (weighting 400/400/200)."),
        ("I", "recipe-2016-end-i", 550.0, 250.0, 200.0, 0.35, 0.05, "Individualist optimistic 20-yr perspective (weighting 550/250/200)."),
        ("E", "recipe-2016-end-e", 300.0, 500.0, 200.0, 4.1, 1.85, "Egalitarian precautionary 1000-yr perspective (weighting 300/500/200)."),
    ]:
        methods.append(
            {
                "id": mid,
                "name": f"ReCiPe 2016 Endpoint ({persp}/A)",
                "version": "1.1",
                "group": "MULTI_ISSUE",
                "level": "ENDPOINT",
                "geographic_focus": "Global",
                "perspective": persp,
                "supports_lt_toggle": True,
                "supports_biogenic_toggle": False,
                "has_normalization": True,
                "has_weighting": True,
                "single_score_unit": "Pt",
                "description": f"ReCiPe 2016 Endpoint damage-oriented framework (Human Health [DALY], Ecosystems [species.yr], Resources [USD2013]) — {p_desc}",
                "categories": [
                    {
                        "id": f"{mid}-hh", "name": "Human health", "short_name": "Human Health",
                        "unit": "DALY", "damage_area": "Human Health",
                        "normalization_factor": 0.0238, "weighting_factor": w_hh,
                        "factors": [
                            _cf("ef-co2-fossil", 9.28e-7 * hh_scale), _cf("ef-ch4-fossil", 2.76e-5 * hh_scale),
                            _cf("ef-n2o", 2.53e-4 * hh_scale), _cf("ef-cf4", 6.85e-3 * hh_scale),
                            _cf("ef-pm25", 6.29e-4), _cf("ef-so2", 1.82e-4),
                            _cf("ef-nox", 7.0e-5), _cf("ef-nh3", 1.51e-4), _cf("ef-pah", 1.9e-3),
                            _cf("ef-hg-air", 4.1e-3), _cf("ef-water-consumed", 2.22e-6),
                            _cf("ef-cd-water-lt", 8.5e-4 * lt_scale, is_long_term=True),
                        ],
                    },
                    {
                        "id": f"{mid}-eco", "name": "Ecosystems", "short_name": "Ecosystems",
                        "unit": "species.yr", "damage_area": "Ecosystems",
                        "normalization_factor": 0.00071, "weighting_factor": w_eco,
                        "factors": [
                            _cf("ef-co2-fossil", 2.8e-9 * hh_scale), _cf("ef-ch4-fossil", 8.34e-8 * hh_scale),
                            _cf("ef-n2o", 7.64e-7 * hh_scale), _cf("ef-cf4", 2.07e-5 * hh_scale),
                            _cf("ef-so2", 2.12e-7), _cf("ef-nox", 1.15e-7),
                            _cf("ef-nh3", 4.15e-7), _cf("ef-po4-water", 2.21e-7), _cf("ef-land-occ", 8.88e-9),
                            _cf("ef-cu-water", 1.0e-8), _cf("ef-water-consumed", 1.35e-8),
                            _cf("ef-zn-water-lt", 7.8e-9 * lt_scale, is_long_term=True),
                        ],
                    },
                    {
                        "id": f"{mid}-res", "name": "Resources", "short_name": "Resources",
                        "unit": "USD2013", "damage_area": "Resources",
                        "normalization_factor": 28000.0, "weighting_factor": w_res,
                        "factors": [
                            _cf("ef-energy-oil", 0.011), _cf("ef-energy-gas", 0.0078), _cf("ef-energy-coal", 0.0014),
                            _cf("ef-ore-bauxite", 0.019), _cf("ef-ore-lithium", 0.56), _cf("ef-ore-cobalt", 1.82),
                            _cf("ef-ore-nickel", 0.72), _cf("ef-ore-copper", 0.23),
                        ],
                    },
                ],
            }
        )

    # TRACI 2.2 (Regionalized US EPA) and TRACI 2.1
    for ver, mid, regional in [("2.2", "traci-2.2", True), ("2.1", "traci-2.1", False)]:
        so2_ap = [_cf("ef-so2", 1.0, "GLO"), _cf("ef-nox", 0.70, "GLO"), _cf("ef-nh3", 1.88, "GLO")]
        if regional:
            so2_ap.extend([_cf("ef-so2", 1.18, "US"), _cf("ef-so2", 1.32, "US-PA"), _cf("ef-so2", 0.85, "US-CA"), _cf("ef-so2", 1.05, "DE"), _cf("ef-so2", 1.24, "CN")])
        methods.append(
            {
                "id": mid,
                "name": f"TRACI {ver} (US EPA)" + (" — Regionalized" if regional else ""),
                "version": ver,
                "group": "MULTI_ISSUE",
                "level": "MIDPOINT",
                "geographic_focus": "North America (US EPA)",
                "perspective": "",
                "supports_lt_toggle": True,
                "supports_biogenic_toggle": False,
                "has_normalization": True,
                "has_weighting": False,
                "single_score_unit": "Pt",
                "description": (
                    "US EPA Tool for Reduction and Assessment of Chemicals and Other Environmental Impacts v2.2 with state/country regionalized CFs."
                    if regional
                    else "US EPA TRACI 2.1 standard North American midpoint LCIA method (10 impact categories)."
                ),
                "categories": [
                    {"id": f"{mid}-gw", "name": "Global warming", "short_name": "Global Warming", "unit": "kg CO2 eq", "damage_area": "Midpoint", "normalization_factor": 24200.0, "factors": _ghg_cfs(25.0 if not regional else 29.8, 25.0, 298.0 if not regional else 273.0, 7390.0, 22800.0)},
                    {"id": f"{mid}-od", "name": "Ozone depletion", "short_name": "Ozone Depl.", "unit": "kg CFC-11 eq", "damage_area": "Midpoint", "normalization_factor": 0.161, "factors": [_cf("ef-cfc11", 1.0), _cf("ef-n2o", 0.017)]},
                    {"id": f"{mid}-smog", "name": "Smog formation", "short_name": "Smog", "unit": "kg O3 eq", "damage_area": "Midpoint", "normalization_factor": 1390.0, "factors": [_cf("ef-nox", 24.8), _cf("ef-nmvoc", 3.6), _cf("ef-co", 0.056), _cf("ef-ch4-fossil", 0.014)]},
                    {"id": f"{mid}-ap", "name": "Acidification", "short_name": "Acidification", "unit": "kg SO2 eq", "damage_area": "Midpoint", "normalization_factor": 90.9, "factors": so2_ap},
                    {"id": f"{mid}-eu", "name": "Eutrophication", "short_name": "Eutrophication", "unit": "kg N eq", "damage_area": "Midpoint", "normalization_factor": 21.6, "factors": [_cf("ef-po4-water", 2.38), _cf("ef-no3-water", 0.237), _cf("ef-nox", 0.0443), _cf("ef-nh3", 0.119), _cf("ef-cod-water", 0.05)]},
                    {"id": f"{mid}-carc", "name": "Carcinogenics", "short_name": "Carcinogenics", "unit": "CTUh", "damage_area": "Midpoint", "normalization_factor": 5.27e-5, "factors": [_cf("ef-pah", 2.6e-4), _cf("ef-cd-air", 1.1e-4), _cf("ef-as-water-lt", 8.1e-5, is_long_term=True)]},
                    {"id": f"{mid}-ncarc", "name": "Non-carcinogenics", "short_name": "Non-carc.", "unit": "CTUh", "damage_area": "Midpoint", "normalization_factor": 1.05e-3, "factors": [_cf("ef-hg-air", 1.5e-3), _cf("ef-pb-air", 1.4e-5), _cf("ef-cd-water-lt", 4.1e-4, is_long_term=True), _cf("ef-zn-water-lt", 2.8e-7, is_long_term=True)]},
                    {"id": f"{mid}-resp", "name": "Respiratory effects", "short_name": "Resp. Effects", "unit": "kg PM2.5 eq", "damage_area": "Midpoint", "normalization_factor": 24.3, "factors": [_cf("ef-pm25", 1.0), _cf("ef-so2", 0.061), _cf("ef-nox", 0.0072), _cf("ef-nh3", 0.067)]},
                    {"id": f"{mid}-etox", "name": "Ecotoxicity", "short_name": "Ecotoxicity", "unit": "CTUe", "damage_area": "Midpoint", "normalization_factor": 11000.0, "factors": [_cf("ef-cu-water", 55100.0), _cf("ef-ni-water", 14200.0), _cf("ef-co-water", 8900.0), _cf("ef-zn-water-lt", 38600.0, is_long_term=True)]},
                    {"id": f"{mid}-ff", "name": "Fossil fuel depletion", "short_name": "Fossil Fuel", "unit": "MJ surplus", "damage_area": "Midpoint", "normalization_factor": 17300.0, "factors": [_cf("ef-energy-oil", 0.149), _cf("ef-energy-gas", 0.118), _cf("ef-energy-coal", 0.031)]},
                ],
            }
        )

    # IMPACT World+ v2.1 (Short-term 100y vs Long-term)
    methods.append(
        {
            "id": "impact-world-2.1",
            "name": "IMPACT World+ (v2.1)",
            "version": "2.1",
            "group": "MULTI_ISSUE",
            "level": "COMBINED",
            "geographic_focus": "Global (Regionalized)",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "Pt",
            "description": "Globally regionalized midpoint & endpoint framework separating short-term (first 100 yr) and long-term damages.",
            "categories": [
                {"id": "iw-cc-st", "name": "Climate change, short term (100y)", "short_name": "Climate (100y)", "unit": "kg CO2 eq", "damage_area": "Midpoint", "factors": _ghg_cfs(29.8, 27.0, 273.0, 7380.0, 24300.0)},
                {"id": "iw-cc-lt", "name": "Climate change, long term (>100y)", "short_name": "Climate (Long)", "unit": "kg CO2 eq", "damage_area": "Midpoint", "factors": _ghg_cfs(4.6, 3.0, 152.0, 10600.0, 34100.0)},
                {"id": "iw-ws", "name": "Water scarcity (AWARE)", "short_name": "Water Scarcity", "unit": "m3 world eq", "damage_area": "Midpoint", "factors": list(AWARE_REGIONAL_CFS)},
                {"id": "iw-pm", "name": "Particulate matter formation", "short_name": "PM Formation", "unit": "kg PM2.5 eq", "damage_area": "Midpoint", "factors": [_cf("ef-pm25", 1.0), _cf("ef-so2", 0.25), _cf("ef-nox", 0.09), _cf("ef-nh3", 0.22)]},
                {"id": "iw-fa", "name": "Freshwater acidification", "short_name": "Freshw. Acid.", "unit": "kg SO2 eq", "damage_area": "Midpoint", "factors": [_cf("ef-so2", 1.0), _cf("ef-nox", 0.44), _cf("ef-nh3", 1.78)]},
                {"id": "iw-hh", "name": "Human health (Endpoint)", "short_name": "Human Health", "unit": "DALY", "damage_area": "Human Health", "factors": [_cf("ef-co2-fossil", 8.18e-7), _cf("ef-pm25", 6.4e-4), _cf("ef-so2", 1.6e-4), _cf("ef-water-consumed", 2.1e-6), _cf("ef-cd-water-lt", 8.2e-4, is_long_term=True)]},
                {"id": "iw-eq", "name": "Ecosystem quality (Endpoint)", "short_name": "Ecosystem Qual.", "unit": "PDF.m2.yr", "damage_area": "Ecosystems", "factors": [_cf("ef-co2-fossil", 0.145), _cf("ef-so2", 11.2), _cf("ef-po4-water", 18.4), _cf("ef-land-occ", 0.65), _cf("ef-cu-water", 9.8), _cf("ef-zn-water-lt", 6.9, is_long_term=True)]},
            ],
        }
    )

    # CML-IA v4.8 (Baseline)
    methods.append(
        {
            "id": "cml-ia-4.8",
            "name": "CML-IA (v4.8 Baseline)",
            "version": "4.8",
            "group": "MULTI_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Europe / Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": True,
            "has_weighting": False,
            "single_score_unit": "Pt",
            "description": "Leiden University CML-IA baseline midpoint method restricting modeling to early cause-effect chains.",
            "categories": [
                {"id": "cml-gwp", "name": "Global warming (GWP100a)", "short_name": "GWP100a", "unit": "kg CO2 eq", "damage_area": "Midpoint", "normalization_factor": 7800.0, "factors": _ghg_cfs(28.0, 25.0, 265.0, 6630.0, 23500.0)},
                {"id": "cml-adpe", "name": "Abiotic depletion (elements)", "short_name": "ADP Elements", "unit": "kg Sb eq", "damage_area": "Midpoint", "normalization_factor": 0.064, "factors": [_cf("ef-ore-bauxite", 1.09e-9), _cf("ef-ore-lithium", 1.15e-5), _cf("ef-ore-cobalt", 1.57e-5), _cf("ef-ore-nickel", 6.53e-5), _cf("ef-ore-copper", 1.37e-3)]},
                {"id": "cml-adpf", "name": "Abiotic depletion (fossil fuels)", "short_name": "ADP Fossil", "unit": "MJ", "damage_area": "Midpoint", "normalization_factor": 64000.0, "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0)]},
                {"id": "cml-odp", "name": "Ozone layer depletion (ODP)", "short_name": "ODP", "unit": "kg CFC-11 eq", "damage_area": "Midpoint", "normalization_factor": 0.052, "factors": [_cf("ef-cfc11", 1.0)]},
                {"id": "cml-ht", "name": "Human toxicity", "short_name": "Human Tox.", "unit": "kg 1,4-DB eq", "damage_area": "Midpoint", "normalization_factor": 3100.0, "factors": [_cf("ef-pah", 570000.0), _cf("ef-hg-air", 6000.0), _cf("ef-pb-air", 470.0), _cf("ef-cd-air", 145000.0), _cf("ef-so2", 0.096), _cf("ef-nox", 1.2), _cf("ef-cd-water-lt", 23.0, is_long_term=True)]},
                {"id": "cml-faetp", "name": "Fresh water aquatic ecotoxicity", "short_name": "Freshw. Ecotox.", "unit": "kg 1,4-DB eq", "damage_area": "Midpoint", "normalization_factor": 1200.0, "factors": [_cf("ef-cu-water", 1160.0), _cf("ef-ni-water", 3240.0), _cf("ef-co-water", 2680.0), _cf("ef-zn-water-lt", 91.7, is_long_term=True)]},
                {"id": "cml-maetp", "name": "Marine aquatic ecotoxicity", "short_name": "Marine Ecotox.", "unit": "kg 1,4-DB eq", "damage_area": "Midpoint", "normalization_factor": 140000.0, "factors": [_cf("ef-cu-water", 1450000.0), _cf("ef-ni-water", 3200000.0), _cf("ef-zn-water-lt", 62000.0, is_long_term=True)]},
                {"id": "cml-tetp", "name": "Terrestrial ecotoxicity", "short_name": "Terr. Ecotox.", "unit": "kg 1,4-DB eq", "damage_area": "Midpoint", "normalization_factor": 49.0, "factors": [_cf("ef-hg-air", 28300.0), _cf("ef-cd-air", 81.2), _cf("ef-pb-soil", 16.0)]},
                {"id": "cml-pocp", "name": "Photochemical oxidation", "short_name": "Photo. Oxid.", "unit": "kg C2H4 eq", "damage_area": "Midpoint", "normalization_factor": 7.5, "factors": [_cf("ef-nmvoc", 0.416), _cf("ef-so2", 0.048), _cf("ef-co", 0.027), _cf("ef-ch4-fossil", 0.006)]},
                {"id": "cml-ap", "name": "Acidification", "short_name": "Acidification", "unit": "kg SO2 eq", "damage_area": "Midpoint", "normalization_factor": 48.0, "factors": [_cf("ef-so2", 1.2), _cf("ef-nox", 0.5), _cf("ef-nh3", 1.6)]},
                {"id": "cml-ep", "name": "Eutrophication", "short_name": "Eutrophication", "unit": "kg PO4 eq", "damage_area": "Midpoint", "normalization_factor": 26.0, "factors": [_cf("ef-po4-water", 1.0), _cf("ef-no3-water", 0.1), _cf("ef-nox", 0.13), _cf("ef-nh3", 0.35), _cf("ef-cod-water", 0.022)]},
            ],
        }
    )

    # ILCD 2011 Midpoint+
    methods.append(
        {
            "id": "ilcd-2011",
            "name": "ILCD 2011 Midpoint+",
            "version": "1.0.10",
            "group": "MULTI_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Europe",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": True,
            "has_weighting": False,
            "single_score_unit": "Pt",
            "description": "European Commission JRC ILCD 2011 Midpoint+ precursor to the Environmental Footprint framework.",
            "categories": _ef_categories("ilcd-2011", gwp_ch4_f=25.0, gwp_n2o=298.0),
        }
    )

    # IMPACT 2002+
    methods.append(
        {
            "id": "impact-2002-plus",
            "name": "IMPACT 2002+",
            "version": "2.15",
            "group": "MULTI_ISSUE",
            "level": "COMBINED",
            "geographic_focus": "Europe / Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": True,
            "has_weighting": True,
            "single_score_unit": "Pt",
            "description": "Legacy combined midpoint-to-endpoint framework linking 14 midpoint categories to 4 endpoint damage areas (Human Health, Ecosystem Quality, Climate Change, Resources).",
            "categories": [
                {"id": "imp2002-hh", "name": "Human health (damage)", "short_name": "Human Health", "unit": "DALY", "damage_area": "Human Health", "normalization_factor": 0.0071, "weighting_factor": 1.0, "factors": [_cf("ef-pm25", 7.0e-4), _cf("ef-so2", 5.46e-5), _cf("ef-nox", 8.87e-5), _cf("ef-pah", 2.1e-3), _cf("ef-hg-air", 3.2e-3)]},
                {"id": "imp2002-eq", "name": "Ecosystem quality (damage)", "short_name": "Ecosystem Qual.", "unit": "PDF*m2*yr", "damage_area": "Ecosystems", "normalization_factor": 13700.0, "weighting_factor": 1.0, "factors": [_cf("ef-so2", 1.04), _cf("ef-nox", 5.71), _cf("ef-land-occ", 1.09), _cf("ef-cu-water", 24.0), _cf("ef-zn-water-lt", 12.5, is_long_term=True)]},
                {"id": "imp2002-cc", "name": "Climate change (damage)", "short_name": "Climate Change", "unit": "kg CO2 eq", "damage_area": "Climate Change", "normalization_factor": 9950.0, "weighting_factor": 1.0, "factors": _ghg_cfs(25.0, 22.0, 298.0, 7390.0, 22800.0)},
                {"id": "imp2002-res", "name": "Resources (damage)", "short_name": "Resources", "unit": "MJ primary", "damage_area": "Resources", "normalization_factor": 152000.0, "weighting_factor": 1.0, "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0), _cf("ef-energy-uranium", 1.0), _cf("ef-ore-copper", 14.0), _cf("ef-ore-bauxite", 0.35)]},
            ],
        }
    )

    methods.append(
        {
            "id": "impact-2002-plus-mid",
            "name": "IMPACT 2002+ Midpoint (14 Categories)",
            "version": "2.15",
            "group": "MULTI_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Europe / Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "Pt",
            "description": "Full 14 midpoint problem-oriented categories of IMPACT 2002+ prior to endpoint damage aggregation.",
            "categories": [
                {"id": "imp2m-gw", "name": "Global warming", "short_name": "Global Warming", "unit": "kg CO2 eq", "damage_area": "Midpoint", "factors": _ghg_cfs(25.0, 22.0, 298.0, 7390.0, 22800.0)},
                {"id": "imp2m-carc", "name": "Carcinogens", "short_name": "Carcinogens", "unit": "kg C2H3Cl eq", "damage_area": "Midpoint", "factors": [_cf("ef-pah", 320.0), _cf("ef-cd-air", 145.0), _cf("ef-as-water-lt", 92.0, is_long_term=True)]},
                {"id": "imp2m-ncarc", "name": "Non-carcinogens", "short_name": "Non-carc.", "unit": "kg C2H3Cl eq", "damage_area": "Midpoint", "factors": [_cf("ef-hg-air", 1850.0), _cf("ef-pb-air", 42.0), _cf("ef-cd-water-lt", 410.0, is_long_term=True)]},
                {"id": "imp2m-ri", "name": "Respiratory inorganics", "short_name": "Resp. Inorg.", "unit": "kg PM2.5 eq", "damage_area": "Midpoint", "factors": [_cf("ef-pm25", 1.0), _cf("ef-so2", 0.078), _cf("ef-nox", 0.127), _cf("ef-nh3", 0.121)]},
                {"id": "imp2m-ir", "name": "Ionizing radiation", "short_name": "Ionizing Rad.", "unit": "Bq C-14 eq", "damage_area": "Midpoint", "factors": [_cf("ef-radon-222", 24.0), _cf("ef-energy-uranium", 110.0)]},
                {"id": "imp2m-od", "name": "Ozone layer depletion", "short_name": "Ozone Depl.", "unit": "kg CFC-11 eq", "damage_area": "Midpoint", "factors": [_cf("ef-cfc11", 1.0)]},
                {"id": "imp2m-ro", "name": "Respiratory organics", "short_name": "Resp. Org.", "unit": "kg C2H4 eq", "damage_area": "Midpoint", "factors": [_cf("ef-nmvoc", 0.42), _cf("ef-ch4-fossil", 0.006)]},
                {"id": "imp2m-aet", "name": "Aquatic ecotoxicity", "short_name": "Aquat. Ecotox.", "unit": "kg TEG water", "damage_area": "Midpoint", "factors": [_cf("ef-cu-water", 42000.0), _cf("ef-ni-water", 18000.0), _cf("ef-zn-water-lt", 24000.0, is_long_term=True)]},
                {"id": "imp2m-tet", "name": "Terrestrial ecotoxicity", "short_name": "Terr. Ecotox.", "unit": "kg TEG soil", "damage_area": "Midpoint", "factors": [_cf("ef-pb-soil", 850.0), _cf("ef-hg-air", 19000.0), _cf("ef-cd-air", 6200.0)]},
                {"id": "imp2m-tan", "name": "Terrestrial acid/nutri", "short_name": "Terr. Acid/Nutr.", "unit": "kg SO2 eq", "damage_area": "Midpoint", "factors": [_cf("ef-so2", 1.0), _cf("ef-nox", 5.5), _cf("ef-nh3", 13.5)]},
                {"id": "imp2m-lo", "name": "Land occupation", "short_name": "Land Occ.", "unit": "m2 org.arable", "damage_area": "Midpoint", "factors": [_cf("ef-land-occ", 1.09)]},
                {"id": "imp2m-aa", "name": "Aquatic acidification", "short_name": "Aquat. Acid.", "unit": "kg SO2 eq", "damage_area": "Midpoint", "factors": [_cf("ef-so2", 1.0), _cf("ef-nox", 0.70), _cf("ef-nh3", 1.88)]},
                {"id": "imp2m-ae", "name": "Aquatic eutrophication", "short_name": "Aquat. Eutr.", "unit": "kg PO4 P-lim", "damage_area": "Midpoint", "factors": [_cf("ef-po4-water", 1.0), _cf("ef-cod-water", 0.022)]},
                {"id": "imp2m-nre", "name": "Non-renewable energy & minerals", "short_name": "NR Energy/Min.", "unit": "MJ primary", "damage_area": "Midpoint", "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0), _cf("ef-energy-uranium", 1.0), _cf("ef-ore-copper", 14.0)]},
            ],
        }
    )

    # ------------------------------------------------------------------
    # GROUP 2: SINGLE-ISSUE & SPECIALIZED METHODS
    # ------------------------------------------------------------------
    methods.append(
        {
            "id": "ipcc-2021-gwp100",
            "name": "IPCC 2021 — GWP 100 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "100y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC Sixth Assessment Report Global Warming Potential (100-year horizon) with biogenic carbon & LULUC toggle.",
            "categories": [
                {"id": "ipcc-gwp100-total", "name": "Climate change — GWP 100 (total)", "short_name": "GWP100 Total", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(29.8, 27.0, 273.0, 7380.0, 24300.0, include_bio=1.0, luluc=1.0)},
                {"id": "ipcc-gwp100-fossil", "name": "Climate change — GWP 100 (fossil)", "short_name": "GWP100 Fossil", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(29.8, 0.0, 273.0, 7380.0, 24300.0, include_bio=0.0, luluc=0.0)},
                {"id": "ipcc-gwp100-bio", "name": "Climate change — GWP 100 (biogenic & LULUC)", "short_name": "GWP100 Bio/LUC", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": [_cf("ef-co2-biogenic", 1.0), _cf("ef-co2-luluc", 1.0), _cf("ef-ch4-biogenic", 27.0)]},
            ],
        }
    )
    methods.append(
        {
            "id": "ipcc-2021-gwp20",
            "name": "IPCC 2021 — GWP 20 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "20y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC AR6 20-year Global Warming Potential highlighting short-lived climate forcers like methane.",
            "categories": [
                {"id": "ipcc-gwp20-total", "name": "Climate change — GWP 20", "short_name": "GWP20", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(82.5, 79.7, 273.0, 5300.0, 18300.0, include_bio=1.0, luluc=1.0)},
            ],
        }
    )
    methods.append(
        {
            "id": "ipcc-2021-gwp500",
            "name": "IPCC 2021 — GWP 500 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "500y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC AR6 500-year Global Warming Potential emphasizing ultra-long-lived gases (CF4, SF6, CO2).",
            "categories": [
                {"id": "ipcc-gwp500-total", "name": "Climate change — GWP 500", "short_name": "GWP500", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(7.95, 5.2, 130.0, 10600.0, 34100.0, include_bio=1.0, luluc=1.0)},
            ],
        }
    )
    methods.append(
        {
            "id": "ipcc-2021-gtp100",
            "name": "IPCC 2021 — GTP 100 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "100y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC AR6 Global Temperature Change Potential at 100 years (end-point temperature response metric).",
            "categories": [
                {"id": "ipcc-gtp100-total", "name": "Climate change — GTP 100", "short_name": "GTP100", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(7.5, 4.7, 233.0, 8920.0, 28200.0, include_bio=1.0, luluc=1.0)},
            ],
        }
    )
    methods.append(
        {
            "id": "ipcc-2021-gtp20",
            "name": "IPCC 2021 — GTP 20 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "20y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC AR6 Global Temperature Change Potential at 20 years (near-term temperature response).",
            "categories": [
                {"id": "ipcc-gtp20-total", "name": "Climate change — GTP 20", "short_name": "GTP20", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(67.0, 64.2, 277.0, 5660.0, 19800.0, include_bio=1.0, luluc=1.0)},
            ],
        }
    )
    methods.append(
        {
            "id": "ipcc-2021-gtp500",
            "name": "IPCC 2021 — GTP 500 (AR6)",
            "version": "AR6 (2021)",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "500y",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": True,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg CO2 eq",
            "description": "IPCC AR6 Global Temperature Change Potential at 500 years (long-term climate stabilization metric).",
            "categories": [
                {"id": "ipcc-gtp500-total", "name": "Climate change — GTP 500", "short_name": "GTP500", "unit": "kg CO2 eq", "damage_area": "Climate", "factors": _ghg_cfs(1.8, 0.9, 64.0, 11800.0, 36900.0, include_bio=1.0, luluc=1.0)},
            ],
        }
    )
    methods.append(
        {
            "id": "aware-1.2",
            "name": "AWARE (v1.2 Water Scarcity)",
            "version": "1.2c",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global (Regionalized Watersheds)",
            "perspective": "",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "m3 world eq",
            "description": "WULCA consensus water scarcity footprint (Available WAter REmaining) using country/region-specific characterization factors.",
            "categories": [
                {"id": "aware-deprivation", "name": "Water scarcity footprint (AWARE)", "short_name": "Water Scarcity", "unit": "m3 world eq", "damage_area": "Water", "factors": list(AWARE_REGIONAL_CFS)},
            ],
        }
    )
    methods.append(
        {
            "id": "usetox-2",
            "name": "USEtox 2 (UNEP-SETAC)",
            "version": "2.12",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "CTU",
            "description": "UNEP-SETAC scientific consensus model for Human Toxicity (cancer & non-cancer, CTUh) and Freshwater Ecotoxicity (CTUe).",
            "categories": [
                {"id": "usetox-htc", "name": "Human toxicity, cancer", "short_name": "Hum. Tox. (C)", "unit": "CTUh", "damage_area": "Toxicity", "factors": [_cf("ef-pah", 2.7e-4), _cf("ef-cd-air", 1.2e-4), _cf("ef-ni-water", 1.9e-6), _cf("ef-as-water-lt", 8.5e-5, is_long_term=True)]},
                {"id": "usetox-htnc", "name": "Human toxicity, non-cancer", "short_name": "Hum. Tox. (NC)", "unit": "CTUh", "damage_area": "Toxicity", "factors": [_cf("ef-hg-air", 1.6e-3), _cf("ef-pb-air", 1.5e-5), _cf("ef-pb-soil", 1.8e-6), _cf("ef-cd-water-lt", 4.4e-4, is_long_term=True), _cf("ef-zn-water-lt", 2.9e-7, is_long_term=True)]},
                {"id": "usetox-ecotox", "name": "Freshwater ecotoxicity", "short_name": "Freshw. Ecotox.", "unit": "CTUe", "damage_area": "Toxicity", "factors": [_cf("ef-cu-water", 55100.0), _cf("ef-ni-water", 14200.0), _cf("ef-co-water", 8900.0), _cf("ef-pah", 18500.0), _cf("ef-zn-water-lt", 38600.0, is_long_term=True), _cf("ef-cd-water-lt", 112000.0, is_long_term=True)]},
            ],
        }
    )
    methods.append(
        {
            "id": "ced-1.11",
            "name": "Cumulative Energy Demand (CED)",
            "version": "1.11",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": True,
            "single_score_unit": "MJ",
            "description": "Direct and indirect primary energy demand split into non-renewable (fossil, nuclear) and renewable (hydro, wind, solar, biomass) resources.",
            "categories": [
                {"id": "ced-nr-fossil", "name": "Non-renewable, fossil", "short_name": "NR Fossil", "unit": "MJ", "damage_area": "Energy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0)]},
                {"id": "ced-nr-nuclear", "name": "Non-renewable, nuclear", "short_name": "NR Nuclear", "unit": "MJ", "damage_area": "Energy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-uranium", 1.0)]},
                {"id": "ced-r-hydro", "name": "Renewable, water (hydro)", "short_name": "R Hydro", "unit": "MJ", "damage_area": "Energy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-hydro", 1.0)]},
                {"id": "ced-r-wind-solar", "name": "Renewable, wind & solar", "short_name": "R Wind/Solar", "unit": "MJ", "damage_area": "Energy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-wind", 1.0), _cf("ef-energy-solar", 1.0)]},
                {"id": "ced-r-biomass", "name": "Renewable, biomass", "short_name": "R Biomass", "unit": "MJ", "damage_area": "Energy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-biomass", 1.0)]},
            ],
        }
    )
    methods.append(
        {
            "id": "cexd-1.0",
            "name": "Cumulative Exergy Demand (CExD)",
            "version": "1.05",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": True,
            "single_score_unit": "MJ-eq",
            "description": "Total exergy (available useful work) removed from nature across energy carriers, water, and mineral ores.",
            "categories": [
                {"id": "cexd-fossil", "name": "Exergy — non-renewable fossil", "short_name": "Exergy Fossil", "unit": "MJ-eq", "damage_area": "Exergy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-coal", 1.06), _cf("ef-energy-gas", 1.04), _cf("ef-energy-oil", 1.07)]},
                {"id": "cexd-nuclear", "name": "Exergy — non-renewable nuclear", "short_name": "Exergy Nuclear", "unit": "MJ-eq", "damage_area": "Exergy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-uranium", 0.95)]},
                {"id": "cexd-renewable", "name": "Exergy — renewable energy", "short_name": "Exergy Renew.", "unit": "MJ-eq", "damage_area": "Exergy", "weighting_factor": 1.0, "factors": [_cf("ef-energy-hydro", 1.0), _cf("ef-energy-wind", 1.0), _cf("ef-energy-solar", 0.93), _cf("ef-energy-biomass", 1.05)]},
                {"id": "cexd-minerals", "name": "Exergy — metals & minerals", "short_name": "Exergy Metals", "unit": "MJ-eq", "damage_area": "Exergy", "weighting_factor": 1.0, "factors": [_cf("ef-ore-bauxite", 32.9), _cf("ef-ore-lithium", 118.0), _cf("ef-ore-cobalt", 84.5), _cf("ef-ore-nickel", 61.2), _cf("ef-ore-copper", 42.1)]},
                {"id": "cexd-water", "name": "Exergy — water resources", "short_name": "Exergy Water", "unit": "MJ-eq", "damage_area": "Exergy", "weighting_factor": 1.0, "factors": [_cf("ef-water-consumed", 50.0)]},
            ],
        }
    )
    methods.append(
        {
            "id": "marilca-1.0",
            "name": "MarILCA (Marine Litter & Plastics)",
            "version": "1.0",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global Marine",
            "perspective": "",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "PAF.m3.day",
            "description": "Specialized framework quantifying physical & entanglement impacts of macro- and microplastic marine litter.",
            "categories": [
                {"id": "marilca-biota", "name": "Physical effects on marine biota", "short_name": "Marine Biota", "unit": "PAF.m3.day", "damage_area": "Marine Litter", "factors": [_cf("ef-macroplastic-marine", 1420.0), _cf("ef-microplastic-marine", 6850.0)]},
                {"id": "marilca-mass", "name": "Marine plastic leakage footprint", "short_name": "Plastic Leakage", "unit": "kg plastic eq", "damage_area": "Marine Litter", "factors": [_cf("ef-macroplastic-marine", 1.0), _cf("ef-microplastic-marine", 1.0)]},
            ],
        }
    )
    methods.append(
        {
            "id": "csi-2020",
            "name": "Crustal Scarcity Indicator (CSI)",
            "version": "2020",
            "group": "SINGLE_ISSUE",
            "level": "MIDPOINT",
            "geographic_focus": "Global",
            "perspective": "",
            "supports_lt_toggle": False,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": False,
            "single_score_unit": "kg Si eq",
            "description": "Evaluates long-term abiotic mineral dissipation relative to Silicon crustal abundance (Arvidsson et al.).",
            "categories": [
                {
                    "id": "csi-mineral", "name": "Mineral resource dissipation (CSI)", "short_name": "Crustal Scarcity",
                    "unit": "kg Si eq", "damage_area": "Resources",
                    "factors": [
                        _cf("ef-ore-bauxite", 3.45), _cf("ef-ore-lithium", 16000.0),
                        _cf("ef-ore-cobalt", 16000.0), _cf("ef-ore-nickel", 5700.0),
                        _cf("ef-ore-copper", 10000.0),
                    ],
                },
            ],
        }
    )

    # ------------------------------------------------------------------
    # GROUP 3: REGIONAL, SECTOR-SPECIFIC & MONETARY METHODS
    # ------------------------------------------------------------------
    methods.append(
        {
            "id": "en15804-a2",
            "name": "EN 15804 + A2 / ISO 21930 (EPD)",
            "version": "A2 (2019)",
            "group": "REGIONAL_SECTOR_MONETARY",
            "level": "MIDPOINT",
            "geographic_focus": "Europe / International EPD",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": True,
            "has_normalization": True,
            "has_weighting": True,
            "single_score_unit": "EUR (MKI)",
            "description": "Standardized core impact category set for EN 15804+A2 / ISO 21930 Environmental Product Declarations (with NMD Dutch shadow-price MKI weighting).",
            "categories": [
                {"id": "epd-gwp-tot", "name": "GWP-total", "short_name": "GWP-total", "unit": "kg CO2 eq", "damage_area": "EPD Core", "normalization_factor": 7550.0, "weighting_factor": 0.05, "factors": _ghg_cfs(29.8, 27.0, 273.0, 7380.0, 24300.0, include_bio=1.0, luluc=1.0)},
                {"id": "epd-gwp-fos", "name": "GWP-fossil", "short_name": "GWP-fossil", "unit": "kg CO2 eq", "damage_area": "EPD Core", "factors": _ghg_cfs(29.8, 0.0, 273.0, 7380.0, 24300.0, include_bio=0.0, luluc=0.0)},
                {"id": "epd-gwp-bio", "name": "GWP-biogenic", "short_name": "GWP-biogenic", "unit": "kg CO2 eq", "damage_area": "EPD Core", "factors": [_cf("ef-co2-biogenic", 1.0), _cf("ef-ch4-biogenic", 27.0)]},
                {"id": "epd-gwp-luc", "name": "GWP-luluc", "short_name": "GWP-luluc", "unit": "kg CO2 eq", "damage_area": "EPD Core", "factors": [_cf("ef-co2-luluc", 1.0)]},
                {"id": "epd-odp", "name": "ODP (Ozone depletion)", "short_name": "ODP", "unit": "kg CFC-11 eq", "damage_area": "EPD Core", "normalization_factor": 0.0523, "weighting_factor": 30.0, "factors": [_cf("ef-cfc11", 1.0)]},
                {"id": "epd-ap", "name": "AP (Acidification)", "short_name": "AP", "unit": "mol H+ eq", "damage_area": "EPD Core", "normalization_factor": 55.6, "weighting_factor": 4.0, "factors": [_cf("ef-so2", 1.31), _cf("ef-nox", 0.74), _cf("ef-nh3", 3.02)]},
                {"id": "epd-epf", "name": "EP-freshwater", "short_name": "EP-freshwater", "unit": "kg P eq", "damage_area": "EPD Core", "normalization_factor": 1.61, "weighting_factor": 9.0, "factors": [_cf("ef-po4-water", 0.326)]},
                {"id": "epd-epm", "name": "EP-marine", "short_name": "EP-marine", "unit": "kg N eq", "damage_area": "EPD Core", "normalization_factor": 19.5, "weighting_factor": 3.1, "factors": [_cf("ef-no3-water", 0.226), _cf("ef-nox", 0.389), _cf("ef-nh3", 0.092)]},
                {"id": "epd-ept", "name": "EP-terrestrial", "short_name": "EP-terrestrial", "unit": "mol N eq", "damage_area": "EPD Core", "normalization_factor": 177.0, "factors": [_cf("ef-nox", 4.26), _cf("ef-nh3", 13.47)]},
                {"id": "epd-pocp", "name": "POCP (Photochemical ozone)", "short_name": "POCP", "unit": "kg NMVOC eq", "damage_area": "EPD Core", "normalization_factor": 40.9, "weighting_factor": 2.0, "factors": [_cf("ef-nmvoc", 1.0), _cf("ef-nox", 1.0), _cf("ef-so2", 0.081)]},
                {"id": "epd-adpm", "name": "ADP-minerals & metals", "short_name": "ADP-minerals", "unit": "kg Sb eq", "damage_area": "EPD Core", "normalization_factor": 0.0636, "weighting_factor": 0.16, "factors": [_cf("ef-ore-bauxite", 1.09e-9), _cf("ef-ore-lithium", 1.15e-5), _cf("ef-ore-cobalt", 1.57e-5), _cf("ef-ore-nickel", 6.53e-5), _cf("ef-ore-copper", 1.37e-3)]},
                {"id": "epd-adpf", "name": "ADP-fossil", "short_name": "ADP-fossil", "unit": "MJ", "damage_area": "EPD Core", "normalization_factor": 65000.0, "factors": [_cf("ef-energy-coal", 1.0), _cf("ef-energy-gas", 1.0), _cf("ef-energy-oil", 1.0), _cf("ef-energy-uranium", 1.0)]},
                {"id": "epd-wdp", "name": "WDP (Water deprivation)", "short_name": "WDP", "unit": "m3 world eq", "damage_area": "EPD Core", "normalization_factor": 11500.0, "factors": list(AWARE_REGIONAL_CFS)},
            ],
        }
    )

    methods.append(
        {
            "id": "eco-scarcity-2021",
            "name": "Ecological Scarcity 2021 (Swiss UBP)",
            "version": "2021",
            "group": "REGIONAL_SECTOR_MONETARY",
            "level": "SINGLE_SCORE",
            "geographic_focus": "Switzerland / Europe",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": True,
            "single_score_unit": "UBP",
            "description": "Swiss FOEN distance-to-target method aggregating environmental interventions directly into Eco-points (UBP).",
            "categories": [
                {"id": "ubp-ghg", "name": "Global warming (UBP)", "short_name": "GHG (UBP)", "unit": "UBP", "damage_area": "Eco-points", "weighting_factor": 1.0, "factors": [_cf("ef-co2-fossil", 570.0), _cf("ef-ch4-fossil", 16986.0), _cf("ef-n2o", 155610.0), _cf("ef-cf4", 4206600.0)]},
                {"id": "ubp-air", "name": "Main air pollutants & PM (UBP)", "short_name": "Air (UBP)", "unit": "UBP", "damage_area": "Eco-points", "weighting_factor": 1.0, "factors": [_cf("ef-so2", 21000.0), _cf("ef-nox", 38000.0), _cf("ef-nh3", 68000.0), _cf("ef-pm25", 520000.0), _cf("ef-nmvoc", 14000.0)]},
                {"id": "ubp-water", "name": "Water pollutants & consumption (UBP)", "short_name": "Water (UBP)", "unit": "UBP", "damage_area": "Eco-points", "weighting_factor": 1.0, "factors": [_cf("ef-po4-water", 260000.0), _cf("ef-no3-water", 18000.0), _cf("ef-cu-water", 2200000.0), _cf("ef-water-consumed", 2100.0), _cf("ef-cd-water-lt", 19000000.0, is_long_term=True)]},
                {"id": "ubp-res", "name": "Energy & mineral resources (UBP)", "short_name": "Resources (UBP)", "unit": "UBP", "damage_area": "Eco-points", "weighting_factor": 1.0, "factors": [_cf("ef-energy-oil", 14.0), _cf("ef-energy-gas", 11.0), _cf("ef-energy-coal", 12.0), _cf("ef-energy-uranium", 46.0), _cf("ef-ore-copper", 24000.0), _cf("ef-ore-cobalt", 85000.0)]},
            ],
        }
    )

    methods.append(
        {
            "id": "bees-plus",
            "name": "BEES+ (NIST US Building Products)",
            "version": "4.0",
            "group": "REGIONAL_SECTOR_MONETARY",
            "level": "COMBINED",
            "geographic_focus": "United States (NIST)",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": True,
            "has_weighting": True,
            "single_score_unit": "BEES Pt",
            "description": "NIST Building for Environmental and Economic Sustainability method with US normalization and stakeholder weights.",
            "categories": [
                {"id": "bees-gw", "name": "Global warming", "short_name": "Global Warming", "unit": "kg CO2 eq", "damage_area": "Midpoint", "normalization_factor": 24200.0, "weighting_factor": 29.0, "factors": _ghg_cfs(29.8, 27.0, 273.0, 7380.0, 24300.0)},
                {"id": "bees-ap", "name": "Acidification", "short_name": "Acidification", "unit": "kg H+ eq", "damage_area": "Midpoint", "normalization_factor": 7800.0, "weighting_factor": 3.0, "factors": [_cf("ef-so2", 50.8), _cf("ef-nox", 40.0), _cf("ef-nh3", 95.5)]},
                {"id": "bees-eu", "name": "Eutrophication", "short_name": "Eutrophication", "unit": "kg N eq", "damage_area": "Midpoint", "normalization_factor": 21.6, "weighting_factor": 6.0, "factors": [_cf("ef-po4-water", 2.38), _cf("ef-no3-water", 0.237), _cf("ef-nox", 0.044)]},
                {"id": "bees-smog", "name": "Smog formation", "short_name": "Smog", "unit": "kg O3 eq", "damage_area": "Midpoint", "normalization_factor": 1390.0, "weighting_factor": 4.0, "factors": [_cf("ef-nox", 24.8), _cf("ef-nmvoc", 3.6)]},
                {"id": "bees-ff", "name": "Fossil fuel depletion", "short_name": "Fossil Fuel", "unit": "MJ surplus", "damage_area": "Midpoint", "normalization_factor": 17300.0, "weighting_factor": 10.0, "factors": [_cf("ef-energy-oil", 0.149), _cf("ef-energy-gas", 0.118), _cf("ef-energy-coal", 0.031)]},
                {"id": "bees-wi", "name": "Water intake", "short_name": "Water Intake", "unit": "L", "damage_area": "Midpoint", "normalization_factor": 529000.0, "weighting_factor": 8.0, "factors": [_cf("ef-water-consumed", 1000.0)]},
                {"id": "bees-hh", "name": "Criteria air pollutants / Health", "short_name": "Health / PM", "unit": "kg PM2.5 eq", "damage_area": "Midpoint", "normalization_factor": 24.3, "weighting_factor": 22.0, "factors": [_cf("ef-pm25", 1.0), _cf("ef-so2", 0.061), _cf("ef-nox", 0.0072)]},
                {"id": "bees-ecotox", "name": "Ecological toxicity", "short_name": "Ecotoxicity", "unit": "CTUe", "damage_area": "Midpoint", "normalization_factor": 11000.0, "weighting_factor": 18.0, "factors": [_cf("ef-cu-water", 55100.0), _cf("ef-ni-water", 14200.0), _cf("ef-zn-water-lt", 38600.0, is_long_term=True)]},
            ],
        }
    )

    methods.append(
        {
            "id": "env-prices-2023",
            "name": "Environmental Prices (CE Delft, EUR)",
            "version": "2023 (EUR2021)",
            "group": "REGIONAL_SECTOR_MONETARY",
            "level": "MONETARY",
            "geographic_focus": "Europe / Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": True,
            "single_score_unit": "EUR",
            "description": "Monetizes midpoint environmental externalities into Euros (EUR2021) representing societal welfare losses.",
            "categories": [
                {"id": "ep-climate", "name": "Climate change (EUR)", "short_name": "Climate (EUR)", "unit": "EUR", "damage_area": "Monetary", "weighting_factor": 1.0, "factors": [_cf("ef-co2-fossil", 0.13), _cf("ef-ch4-fossil", 3.87), _cf("ef-n2o", 35.5), _cf("ef-cf4", 959.0)]},
                {"id": "ep-air", "name": "Air pollution & PM (EUR)", "short_name": "Air & PM (EUR)", "unit": "EUR", "damage_area": "Monetary", "weighting_factor": 1.0, "factors": [_cf("ef-pm25", 79.5), _cf("ef-so2", 24.9), _cf("ef-nox", 34.7), _cf("ef-nh3", 30.5), _cf("ef-nmvoc", 2.1)]},
                {"id": "ep-tox", "name": "Toxicity & heavy metals (EUR)", "short_name": "Toxicity (EUR)", "unit": "EUR", "damage_area": "Monetary", "weighting_factor": 1.0, "factors": [_cf("ef-hg-air", 34000.0), _cf("ef-pb-air", 1120.0), _cf("ef-cd-air", 2900.0), _cf("ef-pah", 1450.0), _cf("ef-cu-water", 42.0), _cf("ef-cd-water-lt", 850.0, is_long_term=True)]},
                {"id": "ep-eutr", "name": "Eutrophication & land (EUR)", "short_name": "Eutr./Land (EUR)", "unit": "EUR", "damage_area": "Monetary", "weighting_factor": 1.0, "factors": [_cf("ef-po4-water", 1.9), _cf("ef-no3-water", 3.11), _cf("ef-land-occ", 0.125)]},
            ],
        }
    )

    methods.append(
        {
            "id": "eps-2020d",
            "name": "EPS 2020d (Environmental Priority Strategies)",
            "version": "2020d",
            "group": "REGIONAL_SECTOR_MONETARY",
            "level": "MONETARY",
            "geographic_focus": "Global",
            "perspective": "",
            "supports_lt_toggle": True,
            "supports_biogenic_toggle": False,
            "has_normalization": False,
            "has_weighting": True,
            "single_score_unit": "ELU",
            "description": "Damage-oriented monetary endpoint method expressing willingness-to-pay to restore safeguard subjects in ELU (≈ EUR).",
            "categories": [
                {"id": "eps-hh", "name": "Human health (ELU)", "short_name": "Human Health", "unit": "ELU", "damage_area": "Human Health", "weighting_factor": 1.0, "factors": [_cf("ef-co2-fossil", 0.108), _cf("ef-ch4-fossil", 2.72), _cf("ef-n2o", 38.3), _cf("ef-pm25", 45.0), _cf("ef-so2", 3.27), _cf("ef-nox", 2.13), _cf("ef-hg-air", 19500.0)]},
                {"id": "eps-abio", "name": "Abiotic stock resources (ELU)", "short_name": "Abiotic Res.", "unit": "ELU", "damage_area": "Resources", "weighting_factor": 1.0, "factors": [_cf("ef-energy-oil", 0.012), _cf("ef-energy-gas", 0.025), _cf("ef-energy-coal", 0.0018), _cf("ef-ore-bauxite", 0.44), _cf("ef-ore-lithium", 9.6), _cf("ef-ore-cobalt", 248.0), _cf("ef-ore-nickel", 160.0), _cf("ef-ore-copper", 208.0)]},
                {"id": "eps-eco", "name": "Ecosystem services & biodiversity (ELU)", "short_name": "Ecosystems", "unit": "ELU", "damage_area": "Ecosystems", "weighting_factor": 1.0, "factors": [_cf("ef-co2-fossil", 0.0045), _cf("ef-land-occ", 0.018), _cf("ef-water-consumed", 0.095), _cf("ef-po4-water", 0.42), _cf("ef-macroplastic-marine", 12.5)]},
            ],
        }
    )

    return methods
