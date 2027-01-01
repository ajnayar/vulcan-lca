"""Bootstrap seeder for VU.LCA.N canonical registry, 27 LCIA methods, starter library, and 3 benchmark projects."""

from __future__ import annotations

from typing import Any

from app.data.extended_datasets import (
    get_construction_epd_project,
    get_energy_transition_project,
    get_extended_product_flows,
    get_extended_reference_processes,
)
from app.data.lcia_catalog import get_canonical_elementary_flows, get_lcia_methods_catalog
from app.data.starter_lci import (
    get_product_and_waste_flows,
    get_reference_library_processes,
    get_showcase_project_data,
)
from app.db.manager import LayeredWorkspaceManager


STARTER_LIB_ID = "vulcan-starter-lci-v1"


def _seed_project(manager: LayeredWorkspaceManager, pdata: dict[str, Any]) -> None:
    if manager.get_project(pdata["project_id"]):
        return
    manager.create_project(
        project_id=pdata["project_id"],
        name=pdata["name"],
        description=pdata["description"],
        linked_libraries=[STARTER_LIB_ID],
        functional_unit=pdata["functional_unit"],
        default_process_id=pdata["default_process_id"],
        default_method_id=pdata["default_method_id"],
    )
    proj_path = manager.get_project_path(pdata["project_id"])
    assert proj_path is not None
    for param in pdata["parameters"]:
        manager.upsert_project_parameter(pdata["project_id"], param)
    for proc in pdata["processes"]:
        manager.upsert_process(proj_path, proc, library_id=None)
    for scen in pdata["scenarios"]:
        manager.upsert_scenario(pdata["project_id"], scen)


def seed_workspace_if_empty(manager: LayeredWorkspaceManager) -> None:
    """Populate canonical flows, 27 LCIA methods, extended Reference Library, and 3 Benchmark Projects."""
    existing_methods = manager.list_lcia_methods(include_factors=False)
    has_all_projects = all(
        manager.get_project(pid) is not None
        for pid in ("proj-vulcan-showcase", "proj-construction-epd", "proj-energy-transition")
    )
    if len(existing_methods) >= 32 and has_all_projects:
        return

    # 1. Canonical Flows (Elementary + Product + Waste + Extended Construction & Energy)
    flows = (
        get_canonical_elementary_flows()
        + get_product_and_waste_flows()
        + get_extended_product_flows()
    )
    manager.upsert_flows(flows)

    # 2. All 27 LCIA Methods
    for method in get_lcia_methods_catalog():
        manager.upsert_lcia_method(method)

    # 3. Default Global Parameters
    manager.upsert_global_parameter(
        {
            "id": "gp-elec-loss",
            "name": "grid_transmission_loss",
            "value": 0.055,
            "unit": "fraction",
            "description": "Default medium-voltage grid transmission & distribution loss fraction",
        }
    )

    # 4. Sample Flow Mapping Workbench entries
    sample_mappings = [
        {"id": "fm-1", "source_system": "EcoSpold2 (ecoinvent 3.10)", "source_flow_name": "Carbon dioxide, fossil", "source_compartment": "air/unspecified", "target_flow_id": "ef-co2-fossil", "conversion_factor": 1.0, "status": "MAPPED"},
        {"id": "fm-2", "source_system": "SimaPro CSV", "source_flow_name": "Methane, fossil", "source_compartment": "Air / unspecified", "target_flow_id": "ef-ch4-fossil", "conversion_factor": 1.0, "status": "MAPPED"},
        {"id": "fm-3", "source_system": "openLCA JSON-LD", "source_flow_name": "Sulfur dioxide", "source_compartment": "Elementary flows/Emission to air/high population density", "target_flow_id": "ef-so2", "conversion_factor": 1.0, "status": "AUTO"},
        {"id": "fm-4", "source_system": "EcoSpold2 (ecoinvent 3.10)", "source_flow_name": "Water, cooling, unspecified natural origin", "source_compartment": "natural resource/in water", "target_flow_id": "ef-water-consumed", "conversion_factor": 1.0, "status": "MAPPED"},
        {"id": "fm-5", "source_system": "SimaPro CSV", "source_flow_name": "Particulates, < 2.5 um", "source_compartment": "Air / high. pop.", "target_flow_id": "ef-pm25", "conversion_factor": 1.0, "status": "MAPPED"},
        {"id": "fm-6", "source_system": "ILCD / EPD XML", "source_flow_name": "Zinc (+II) (long-term)", "source_compartment": "Emissions to water / fresh water long-term", "target_flow_id": "ef-zn-water-lt", "conversion_factor": 1.0, "status": "AUTO"},
    ]
    for m in sample_mappings:
        manager.upsert_flow_mapping(m)

    # 5. Immutable Reference LCI Library (33 industrial unit processes)
    lib_path = manager.create_library(
        lib_id=STARTER_LIB_ID,
        name="VU.LCA.N Open Industrial Reference Library",
        version="1.1.0",
        source_format="VULCAN-OPEN",
        description="Immutable background LCI library (33 unit processes): regional grids (US, DE, CN, NO, GLO), Solar PV (US-CA), Onshore Wind (US-PA), NGCC, metals (Al, BOF/EAF Steel, Cu), polymers, battery minerals (CL, CD, AU, CN), cement/SCM, FSC timber, freight, landfill & CHP incineration.",
        is_readonly=True,
    )
    for proc in get_reference_library_processes() + get_extended_reference_processes():
        manager.upsert_process(lib_path, proc, library_id=STARTER_LIB_ID)

    # 6. Seed all 3 Benchmark Foreground Projects
    _seed_project(manager, get_showcase_project_data())
    _seed_project(manager, get_construction_epd_project())
    _seed_project(manager, get_energy_transition_project())
