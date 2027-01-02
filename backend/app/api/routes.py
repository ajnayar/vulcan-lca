"""FastAPI REST & SSE API routes for VU.LCA.N."""

from __future__ import annotations

import copy
import uuid
from typing import Any, Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from app.core.models import (
    CalculationRequest,
    ComparisonRequest,
    Flow,
    FlowMappingEntry,
    LCIAMethod,
    MonteCarloRequest,
    Parameter,
    Process,
    ScenarioVariant,
    SensitivityRequest,
)
from app.core.units import list_units
from app.db.manager import LayeredWorkspaceManager
from app.engine.calculator import (
    calculate_lca,
    compare_scenarios,
    run_monte_carlo,
    run_sensitivity,
)
from app.engine.jobs import GLOBAL_JOB_MANAGER
from app.engine.linalg import GLOBAL_LU_CACHE, solver_backend_info
from app.exports.lci_exporter import export_project_to_olca_jsonld, export_project_to_simapro_csv
from app.exports.report_exporter import export_iso_html_report, export_lca_to_csv
from app.exports.xlsx_exporter import export_lca_to_xlsx
from app.importers.ecospold2 import import_ecospold2
from app.importers.ilcd_xml import import_ilcd_xml
from app.importers.olca_jsonld import import_olca_jsonld
from app.importers.simapro_csv import import_simapro_csv


router = APIRouter()


def _mgr(request: Request) -> LayeredWorkspaceManager:
    return request.app.state.workspace


# ------------------------------------------------------------------
# Health, Units & Flows
# ------------------------------------------------------------------
@router.get("/health")
def health(request: Request) -> dict[str, Any]:
    mgr = _mgr(request)
    return {
        "status": "ok",
        "app": "VU.LCA.N",
        "version": "0.1.0",
        "solver": solver_backend_info(),
        "projects": len(mgr.list_projects()),
        "libraries": len(mgr.list_libraries()),
        "methods": len(mgr.list_lcia_methods(include_factors=False)),
    }


@router.get("/units")
def get_units() -> list[dict[str, Any]]:
    return list_units()


@router.get("/flows")
def get_flows(request: Request, flow_type: Optional[str] = None, q: str = "") -> list[dict[str, Any]]:
    return _mgr(request).list_flows(flow_type=flow_type, query=q)


@router.post("/flows")
def create_flow(request: Request, flow: Flow) -> dict[str, Any]:
    mgr = _mgr(request)
    mgr.upsert_flows([flow.model_dump()])
    return flow.model_dump()


# ------------------------------------------------------------------
# Reference Libraries & Projects
# ------------------------------------------------------------------
@router.get("/libraries")
def get_libraries(request: Request) -> list[dict[str, Any]]:
    return _mgr(request).list_libraries()


class CreateProjectBody(BaseModel):
    name: str
    description: str = ""
    functional_unit: str = "1 item"
    linked_libraries: list[str] = ["vulcan-starter-lci-v1"]
    default_method_id: str = "ef-3.1"
    system_boundary: str = "CRADLE_TO_CRADLE"


class UpdateProjectBody(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    functional_unit: Optional[str] = None
    linked_libraries: Optional[list[str]] = None
    default_process_id: Optional[str] = None
    default_method_id: Optional[str] = None
    system_boundary: Optional[str] = None


@router.get("/projects")
def list_projects(request: Request) -> list[dict[str, Any]]:
    return _mgr(request).list_projects()


@router.post("/projects")
def create_project(request: Request, body: CreateProjectBody) -> dict[str, Any]:
    return _mgr(request).create_project(
        project_id=None,
        name=body.name,
        description=body.description,
        linked_libraries=body.linked_libraries,
        functional_unit=body.functional_unit,
        default_method_id=body.default_method_id or "ef-3.1",
        system_boundary=body.system_boundary or "CRADLE_TO_CRADLE",
    )


@router.get("/projects/{project_id}")
def get_project(request: Request, project_id: str) -> dict[str, Any]:
    proj = _mgr(request).get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj


@router.patch("/projects/{project_id}")
@router.put("/projects/{project_id}")
def update_project(request: Request, project_id: str, body: UpdateProjectBody) -> dict[str, Any]:
    updated = _mgr(request).update_project(
        project_id=project_id,
        name=body.name,
        description=body.description,
        functional_unit=body.functional_unit,
        linked_libraries=body.linked_libraries,
        default_process_id=body.default_process_id,
        default_method_id=body.default_method_id,
        system_boundary=body.system_boundary,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found")
    GLOBAL_LU_CACHE.clear()
    return updated


@router.delete("/projects/{project_id}")
def delete_project(request: Request, project_id: str) -> dict[str, Any]:
    mgr = _mgr(request)
    if len(mgr.list_projects()) <= 1:
        raise HTTPException(status_code=400, detail="Cannot delete the last remaining project")
    ok = mgr.delete_project(project_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found")
    GLOBAL_LU_CACHE.clear()
    return {"deleted": True, "project_id": project_id}


# ------------------------------------------------------------------
# Processes (Layered Composed Read + Foreground CRUD + Fork)
# ------------------------------------------------------------------
@router.get("/projects/{project_id}/processes")
def list_project_processes(request: Request, project_id: str) -> list[dict[str, Any]]:
    try:
        composed = _mgr(request).load_composed_processes(project_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return list(composed.values())


@router.post("/projects/{project_id}/processes")
def save_project_process(request: Request, project_id: str, proc: Process) -> dict[str, Any]:
    mgr = _mgr(request)
    proj_path = mgr.get_project_path(project_id)
    if not proj_path:
        raise HTTPException(status_code=404, detail="Project not found")
    data = proc.model_dump()
    if not data["id"]:
        data["id"] = f"fg-{uuid.uuid4().hex[:8]}"
    mgr.upsert_process(proj_path, data, library_id=None)
    GLOBAL_LU_CACHE.clear()
    return mgr.load_composed_processes(project_id)[data["id"]]


class LayoutPatchBody(BaseModel):
    canvas_x: float
    canvas_y: float
    subsystem: Optional[str] = None


@router.patch("/projects/{project_id}/processes/{process_id}/layout")
def patch_process_layout(request: Request, project_id: str, process_id: str, body: LayoutPatchBody) -> dict[str, Any]:
    ok = _mgr(request).update_process_layout(project_id, process_id, body.canvas_x, body.canvas_y, body.subsystem)
    return {"updated": ok}


@router.delete("/projects/{project_id}/processes/{process_id}")
def delete_process(request: Request, project_id: str, process_id: str) -> dict[str, Any]:
    ok = _mgr(request).delete_foreground_process(project_id, process_id)
    if not ok:
        raise HTTPException(status_code=400, detail="Cannot delete read-only background library process or process not found")
    GLOBAL_LU_CACHE.clear()
    return {"deleted": True}


@router.post("/projects/{project_id}/processes/{process_id}/fork")
def fork_background_process(request: Request, project_id: str, process_id: str) -> dict[str, Any]:
    """Clone an immutable Reference Library process into the editable project foreground."""
    mgr = _mgr(request)
    composed = mgr.load_composed_processes(project_id)
    if process_id not in composed:
        raise HTTPException(status_code=404, detail="Process not found")
    proj_path = mgr.get_project_path(project_id)
    assert proj_path is not None
    clone = copy.deepcopy(composed[process_id])
    clone["id"] = f"fg-fork-{uuid.uuid4().hex[:6]}"
    clone["name"] = f"{clone['name']} (Foreground Copy)"
    clone["library_id"] = None
    for ex in clone["exchanges"]:
        ex["id"] = f"ex-{uuid.uuid4().hex[:8]}"
    mgr.upsert_process(proj_path, clone, library_id=None)
    GLOBAL_LU_CACHE.clear()
    return mgr.load_composed_processes(project_id)[clone["id"]]


# ------------------------------------------------------------------
# Parameters & Scenarios
# ------------------------------------------------------------------
@router.get("/projects/{project_id}/parameters")
def get_parameters(request: Request, project_id: str) -> dict[str, Any]:
    mgr = _mgr(request)
    return {
        "global": mgr.list_global_parameters(),
        "project": mgr.list_project_parameters(project_id),
    }


@router.post("/projects/{project_id}/parameters")
def save_parameter(request: Request, project_id: str, param: Parameter) -> dict[str, Any]:
    mgr = _mgr(request)
    data = param.model_dump()
    if data["scope"] == "GLOBAL":
        mgr.upsert_global_parameter(data)
    else:
        mgr.upsert_project_parameter(project_id, data)
    GLOBAL_LU_CACHE.clear()
    return data


@router.delete("/projects/{project_id}/parameters/{param_id}")
def delete_parameter(request: Request, project_id: str, param_id: str) -> dict[str, Any]:
    ok = _mgr(request).delete_project_parameter(project_id, param_id)
    GLOBAL_LU_CACHE.clear()
    return {"deleted": ok}


@router.get("/projects/{project_id}/scenarios")
def get_scenarios(request: Request, project_id: str) -> list[dict[str, Any]]:
    return _mgr(request).list_scenarios(project_id)


@router.post("/projects/{project_id}/scenarios")
def save_scenario(request: Request, project_id: str, scen: ScenarioVariant) -> dict[str, Any]:
    _mgr(request).upsert_scenario(project_id, scen.model_dump())
    return scen.model_dump()


# ------------------------------------------------------------------
# LCIA Methods (27 Built-in + Custom Authoring)
# ------------------------------------------------------------------
@router.get("/methods")
def list_methods(request: Request) -> list[dict[str, Any]]:
    return _mgr(request).list_lcia_methods(include_factors=False)


@router.get("/methods/{method_id}")
def get_method_detail(request: Request, method_id: str) -> dict[str, Any]:
    m = _mgr(request).get_lcia_method(method_id)
    if not m:
        raise HTTPException(status_code=404, detail="LCIA method not found")
    return m


@router.post("/methods")
def create_custom_method(request: Request, method: LCIAMethod) -> dict[str, Any]:
    mgr = _mgr(request)
    data = method.model_dump()
    mgr.upsert_lcia_method(data)
    return mgr.get_lcia_method(data["id"])  # type: ignore[return-value]


# ------------------------------------------------------------------
# Calculations: Deterministic LCA, Comparison, Sensitivity, Monte Carlo + SSE Jobs
# ------------------------------------------------------------------
@router.post("/calculate")
def api_calculate(request: Request, body: CalculationRequest) -> dict[str, Any]:
    try:
        return calculate_lca(_mgr(request), body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compare")
def api_compare(request: Request, body: ComparisonRequest) -> dict[str, Any]:
    try:
        return compare_scenarios(_mgr(request), body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sensitivity")
def api_sensitivity(request: Request, body: SensitivityRequest) -> dict[str, Any]:
    try:
        return run_sensitivity(_mgr(request), body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/monte-carlo")
def api_monte_carlo(request: Request, body: MonteCarloRequest, async_job: bool = False) -> dict[str, Any]:
    mgr = _mgr(request)
    if async_job:
        job = GLOBAL_JOB_MANAGER.submit(
            "monte-carlo",
            lambda cb: run_monte_carlo(mgr, body, progress_cb=cb),
        )
        return {"job_id": job.id, "status": job.status}
    try:
        return run_monte_carlo(mgr, body)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/jobs/{job_id}")
def get_job_status(job_id: str) -> dict[str, Any]:
    job = GLOBAL_JOB_MANAGER.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "kind": job.kind,
        "status": job.status,
        "progress": job.progress,
        "message": job.message,
        "result": job.result if job.status == "COMPLETED" else None,
        "error": job.error,
    }


@router.get("/jobs/{job_id}/events")
async def stream_job_events(job_id: str) -> StreamingResponse:
    return StreamingResponse(
        GLOBAL_JOB_MANAGER.stream_sse(job_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


# ------------------------------------------------------------------
# Importers (EcoSpold2, openLCA JSON-LD, SimaPro CSV, ILCD XML) & Flow Mapping Workbench
# ------------------------------------------------------------------
@router.post("/import/{fmt}")
async def api_import_file(
    request: Request,
    fmt: str,
    file: UploadFile = File(...),
    project_id: Optional[str] = Form(default=None),
    library_name: Optional[str] = Form(default=None),
    async_job: bool = False,
) -> dict[str, Any]:
    mgr = _mgr(request)
    raw = await file.read()
    fname = file.filename or "upload"
    fmt_low = fmt.lower()

    def _run_import(cb=None) -> dict[str, Any]:
        if fmt_low == "ecospold2":
            res = import_ecospold2(mgr, raw, fname, target_project_id=project_id, library_name=library_name or None, progress_cb=cb)
        elif fmt_low in ("olca", "openlca", "jsonld"):
            res = import_olca_jsonld(mgr, raw, fname, target_project_id=project_id, library_name=library_name or None, progress_cb=cb)
        elif fmt_low in ("simapro", "simapro-csv"):
            if cb:
                cb(30.0, f"Parsing SimaPro CSV {fname}...")
            res = import_simapro_csv(mgr, raw, fname, target_project_id=project_id, library_name=library_name or None)
            if cb:
                cb(100.0, "Import completed")
        elif fmt_low in ("ilcd", "epd"):
            if cb:
                cb(30.0, f"Parsing ILCD/EPD XML {fname}...")
            res = import_ilcd_xml(mgr, raw, fname, target_project_id=project_id, library_name=library_name or None)
            if cb:
                cb(100.0, "Import completed")
        else:
            raise ValueError(f"Unsupported import format '{fmt}'")
        GLOBAL_LU_CACHE.clear()
        return res

    if async_job:
        job = GLOBAL_JOB_MANAGER.submit(f"import-{fmt_low}", _run_import)
        return {"job_id": job.id, "status": job.status}

    try:
        return _run_import()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Import failed: {exc}") from exc


@router.get("/flow-mappings")
def list_mappings(request: Request, status: Optional[str] = None) -> list[dict[str, Any]]:
    return _mgr(request).list_flow_mappings(status=status)


@router.put("/flow-mappings/{mapping_id}")
def update_mapping(request: Request, mapping_id: str, entry: FlowMappingEntry) -> dict[str, Any]:
    data = entry.model_dump()
    data["id"] = mapping_id
    _mgr(request).upsert_flow_mapping(data)
    return data


# ------------------------------------------------------------------
# Publication Exports (XLSX, CSV, ISO 14040/14044 HTML/PDF Report)
# ------------------------------------------------------------------
@router.post("/export/xlsx")
def api_export_xlsx(request: Request, body: CalculationRequest) -> Response:
    res = calculate_lca(_mgr(request), body)
    xlsx_bytes = export_lca_to_xlsx(res)
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="vulcan-lca-results.xlsx"'},
    )


@router.post("/export/csv")
def api_export_csv(request: Request, body: CalculationRequest) -> Response:
    res = calculate_lca(_mgr(request), body)
    csv_text = export_lca_to_csv(res)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="vulcan-lca-results.csv"'},
    )


@router.post("/export/report")
def api_export_report(request: Request, body: CalculationRequest) -> HTMLResponse:
    res = calculate_lca(_mgr(request), body)
    html_text = export_iso_html_report(res)
    return HTMLResponse(
        content=html_text,
        headers={"Content-Disposition": 'inline; filename="vulcan-iso-14044-report.html"'},
    )


@router.get("/projects/{project_id}/export/olca-jsonld")
def api_export_project_olca(request: Request, project_id: str) -> Response:
    try:
        payload = export_project_to_olca_jsonld(_mgr(request), project_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=payload,
        media_type="application/ld+json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{project_id}-olca.jsonld"'},
    )


@router.get("/projects/{project_id}/export/simapro-csv")
def api_export_project_simapro(request: Request, project_id: str) -> Response:
    try:
        payload = export_project_to_simapro_csv(_mgr(request), project_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{project_id}-simapro.csv"'},
    )
