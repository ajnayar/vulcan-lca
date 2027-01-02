"""Layered SQLite Workspace Manager for VU.LCA.N."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

from app.db.schema import LCI_LAYER_SCHEMA_SQL, REGISTRY_SCHEMA_SQL


class LayeredWorkspaceManager:
    """Manages canonical registry.db, immutable reference libraries, and foreground project DBs."""

    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self.libraries_dir = self.data_dir / "libraries"
        self.projects_dir = self.data_dir / "projects"
        self.registry_path = self.data_dir / "registry.db"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.libraries_dir.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self._init_registry()

    def _connect(self, db_path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def registry_conn(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect(self.registry_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    @contextmanager
    def layer_conn(self, db_path: Path) -> Iterator[sqlite3.Connection]:
        conn = self._connect(db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_registry(self) -> None:
        with self.registry_conn() as conn:
            conn.executescript(REGISTRY_SCHEMA_SQL)
            # Idempotent migration for existing workspaces created before system_boundary was added
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(projects)").fetchall()}
            if "system_boundary" not in cols:
                conn.execute("ALTER TABLE projects ADD COLUMN system_boundary TEXT DEFAULT 'CRADLE_TO_CRADLE'")

    def _init_lci_db(self, db_path: Path) -> None:
        with self.layer_conn(db_path) as conn:
            conn.executescript(LCI_LAYER_SCHEMA_SQL)

    # ------------------------------------------------------------------
    # Flows & Registry
    # ------------------------------------------------------------------
    def upsert_flows(self, flows: list[dict[str, Any]]) -> None:
        with self.registry_conn() as conn:
            conn.executemany(
                """
                INSERT INTO flows (
                    id, name, flow_type, unit, compartment, sub_compartment,
                    is_long_term, cas_number, synonyms_json, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    flow_type=excluded.flow_type,
                    unit=excluded.unit,
                    compartment=excluded.compartment,
                    sub_compartment=excluded.sub_compartment,
                    is_long_term=excluded.is_long_term,
                    cas_number=excluded.cas_number,
                    synonyms_json=excluded.synonyms_json,
                    description=excluded.description
                """,
                [
                    (
                        f["id"],
                        f["name"],
                        f["flow_type"],
                        f["unit"],
                        f.get("compartment", ""),
                        f.get("sub_compartment", ""),
                        1 if f.get("is_long_term") else 0,
                        f.get("cas_number", ""),
                        json.dumps(f.get("synonyms", [])),
                        f.get("description", ""),
                    )
                    for f in flows
                ],
            )

    def list_flows(self, flow_type: Optional[str] = None, query: str = "") -> list[dict[str, Any]]:
        sql = "SELECT * FROM flows WHERE 1=1"
        params: list[Any] = []
        if flow_type:
            sql += " AND flow_type = ?"
            params.append(flow_type)
        if query:
            sql += " AND (LOWER(name) LIKE ? OR LOWER(compartment) LIKE ? OR LOWER(cas_number) LIKE ?)"
            q = f"%{query.lower()}%"
            params.extend([q, q, q])
        sql += " ORDER BY flow_type, compartment, name"
        with self.registry_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._flow_row(r) for r in rows]

    def get_flows_map(self) -> dict[str, dict[str, Any]]:
        with self.registry_conn() as conn:
            rows = conn.execute("SELECT * FROM flows").fetchall()
        return {r["id"]: self._flow_row(r) for r in rows}

    def _flow_row(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": r["id"],
            "name": r["name"],
            "flow_type": r["flow_type"],
            "unit": r["unit"],
            "compartment": r["compartment"],
            "sub_compartment": r["sub_compartment"],
            "is_long_term": bool(r["is_long_term"]),
            "cas_number": r["cas_number"],
            "synonyms": json.loads(r["synonyms_json"] or "[]"),
            "description": r["description"],
        }

    # ------------------------------------------------------------------
    # LCIA Methods
    # ------------------------------------------------------------------
    def upsert_lcia_method(self, method: dict[str, Any]) -> None:
        with self.registry_conn() as conn:
            conn.execute(
                """
                INSERT INTO lcia_methods (
                    id, name, version, method_group, level, geographic_focus,
                    perspective, supports_lt_toggle, supports_biogenic_toggle,
                    has_normalization, has_weighting, single_score_unit, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, version=excluded.version,
                    method_group=excluded.method_group, level=excluded.level,
                    geographic_focus=excluded.geographic_focus, perspective=excluded.perspective,
                    supports_lt_toggle=excluded.supports_lt_toggle,
                    supports_biogenic_toggle=excluded.supports_biogenic_toggle,
                    has_normalization=excluded.has_normalization,
                    has_weighting=excluded.has_weighting,
                    single_score_unit=excluded.single_score_unit,
                    description=excluded.description
                """,
                (
                    method["id"],
                    method["name"],
                    method.get("version", ""),
                    method.get("group", "MULTI_ISSUE"),
                    method.get("level", "MIDPOINT"),
                    method.get("geographic_focus", "Global"),
                    method.get("perspective", ""),
                    1 if method.get("supports_lt_toggle", True) else 0,
                    1 if method.get("supports_biogenic_toggle", False) else 0,
                    1 if method.get("has_normalization", False) else 0,
                    1 if method.get("has_weighting", False) else 0,
                    method.get("single_score_unit", "Pt"),
                    method.get("description", ""),
                ),
            )
            conn.execute("DELETE FROM impact_categories WHERE method_id = ?", (method["id"],))
            for cat in method.get("categories", []):
                conn.execute(
                    """
                    INSERT INTO impact_categories (
                        id, method_id, name, short_name, unit, damage_area,
                        normalization_factor, weighting_factor
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cat["id"],
                        method["id"],
                        cat["name"],
                        cat.get("short_name", cat["name"][:22]),
                        cat["unit"],
                        cat.get("damage_area", "Midpoint"),
                        cat.get("normalization_factor"),
                        cat.get("weighting_factor"),
                    ),
                )
                cf_rows = []
                for cf in cat.get("factors", []):
                    cf_rows.append(
                        (
                            cat["id"],
                            cf["flow_id"],
                            cf.get("location", "GLO"),
                            float(cf["value"]),
                            cf.get("unit", cat["unit"]),
                            1 if cf.get("is_long_term", False) else 0,
                        )
                    )
                if cf_rows:
                    conn.executemany(
                        """
                        INSERT INTO characterization_factors (
                            category_id, flow_id, location, value, unit, is_long_term
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        cf_rows,
                    )

    def list_lcia_methods(self, include_factors: bool = False) -> list[dict[str, Any]]:
        with self.registry_conn() as conn:
            m_rows = conn.execute(
                "SELECT * FROM lcia_methods ORDER BY method_group, name"
            ).fetchall()
            c_rows = conn.execute("SELECT * FROM impact_categories ORDER BY rowid").fetchall()
            cf_by_cat: dict[str, list[dict[str, Any]]] = {}
            if include_factors:
                for cf in conn.execute("SELECT * FROM characterization_factors").fetchall():
                    cf_by_cat.setdefault(cf["category_id"], []).append(
                        {
                            "flow_id": cf["flow_id"],
                            "location": cf["location"],
                            "value": cf["value"],
                            "unit": cf["unit"],
                            "is_long_term": bool(cf["is_long_term"]),
                        }
                    )
            else:
                counts = {
                    r["category_id"]: r["cnt"]
                    for r in conn.execute(
                        "SELECT category_id, COUNT(*) AS cnt FROM characterization_factors GROUP BY category_id"
                    ).fetchall()
                }
        cats_by_method: dict[str, list[dict[str, Any]]] = {}
        for c in c_rows:
            entry: dict[str, Any] = {
                "id": c["id"],
                "method_id": c["method_id"],
                "name": c["name"],
                "short_name": c["short_name"],
                "unit": c["unit"],
                "damage_area": c["damage_area"],
                "normalization_factor": c["normalization_factor"],
                "weighting_factor": c["weighting_factor"],
            }
            if include_factors:
                entry["factors"] = cf_by_cat.get(c["id"], [])
            else:
                entry["factor_count"] = counts.get(c["id"], 0)
            cats_by_method.setdefault(c["method_id"], []).append(entry)

        out = []
        for m in m_rows:
            out.append(
                {
                    "id": m["id"],
                    "name": m["name"],
                    "version": m["version"],
                    "group": m["method_group"],
                    "level": m["level"],
                    "geographic_focus": m["geographic_focus"],
                    "perspective": m["perspective"],
                    "supports_lt_toggle": bool(m["supports_lt_toggle"]),
                    "supports_biogenic_toggle": bool(m["supports_biogenic_toggle"]),
                    "has_normalization": bool(m["has_normalization"]),
                    "has_weighting": bool(m["has_weighting"]),
                    "single_score_unit": m["single_score_unit"],
                    "description": m["description"],
                    "categories": cats_by_method.get(m["id"], []),
                }
            )
        return out

    def get_lcia_method(self, method_id: str) -> Optional[dict[str, Any]]:
        methods = [m for m in self.list_lcia_methods(include_factors=True) if m["id"] == method_id]
        return methods[0] if methods else None

    # ------------------------------------------------------------------
    # Reference LCI Libraries (Immutable Background Layer)
    # ------------------------------------------------------------------
    def create_library(
        self,
        lib_id: str,
        name: str,
        version: str = "1.0",
        source_format: str = "VULCAN",
        description: str = "",
        is_readonly: bool = True,
    ) -> Path:
        db_path = self.libraries_dir / f"{lib_id}.sqlite"
        self._init_lci_db(db_path)
        now = datetime.now(timezone.utc).isoformat()
        with self.registry_conn() as conn:
            conn.execute(
                """
                INSERT INTO libraries (id, name, version, source_format, is_readonly, description, db_path, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, version=excluded.version,
                    source_format=excluded.source_format, description=excluded.description
                """,
                (lib_id, name, version, source_format, 1 if is_readonly else 0, description, str(db_path), now),
            )
        return db_path

    def list_libraries(self) -> list[dict[str, Any]]:
        with self.registry_conn() as conn:
            rows = conn.execute("SELECT * FROM libraries ORDER BY name").fetchall()
        result = []
        for r in rows:
            db_path = Path(r["db_path"])
            proc_count = 0
            if db_path.exists():
                with self.layer_conn(db_path) as lc:
                    proc_count = lc.execute("SELECT COUNT(*) FROM processes").fetchone()[0]
            result.append(
                {
                    "id": r["id"],
                    "name": r["name"],
                    "version": r["version"],
                    "source_format": r["source_format"],
                    "is_readonly": bool(r["is_readonly"]),
                    "description": r["description"],
                    "process_count": proc_count,
                    "created_at": r["created_at"],
                }
            )
        return result

    def get_library_path(self, lib_id: str) -> Optional[Path]:
        with self.registry_conn() as conn:
            row = conn.execute("SELECT db_path FROM libraries WHERE id = ?", (lib_id,)).fetchone()
        return Path(row["db_path"]) if row else None

    # ------------------------------------------------------------------
    # Foreground Projects
    # ------------------------------------------------------------------
    def create_project(
        self,
        project_id: Optional[str],
        name: str,
        description: str = "",
        linked_libraries: Optional[list[str]] = None,
        functional_unit: str = "",
        default_process_id: Optional[str] = None,
        default_method_id: Optional[str] = None,
        system_boundary: str = "CRADLE_TO_CRADLE",
    ) -> dict[str, Any]:
        pid = project_id or f"proj-{uuid.uuid4().hex[:8]}"
        db_path = self.projects_dir / f"{pid}.sqlite"
        self._init_lci_db(db_path)
        now = datetime.now(timezone.utc).isoformat()
        libs = linked_libraries or []
        with self.registry_conn() as conn:
            conn.execute(
                """
                INSERT INTO projects (
                    id, name, description, linked_libraries_json,
                    functional_unit, default_process_id, default_method_id, system_boundary, db_path, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, description=excluded.description,
                    linked_libraries_json=excluded.linked_libraries_json,
                    functional_unit=excluded.functional_unit,
                    default_process_id=excluded.default_process_id,
                    default_method_id=excluded.default_method_id,
                    system_boundary=excluded.system_boundary
                """,
                (
                    pid,
                    name,
                    description,
                    json.dumps(libs),
                    functional_unit,
                    default_process_id,
                    default_method_id,
                    system_boundary or "CRADLE_TO_CRADLE",
                    str(db_path),
                    now,
                ),
            )
        return self.get_project(pid)  # type: ignore[return-value]

    def list_projects(self) -> list[dict[str, Any]]:
        with self.registry_conn() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
        return [self._project_row(r) for r in rows]

    def get_project(self, project_id: str) -> Optional[dict[str, Any]]:
        with self.registry_conn() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return self._project_row(row) if row else None

    def get_project_path(self, project_id: str) -> Optional[Path]:
        with self.registry_conn() as conn:
            row = conn.execute("SELECT db_path FROM projects WHERE id = ?", (project_id,)).fetchone()
        return Path(row["db_path"]) if row else None

    def link_library_to_project(self, project_id: str, lib_id: str) -> dict[str, Any]:
        proj = self.get_project(project_id)
        if not proj:
            raise KeyError(f"Project '{project_id}' not found")
        libs = list(proj["linked_libraries"])
        if lib_id not in libs:
            libs.append(lib_id)
        with self.registry_conn() as conn:
            conn.execute(
                "UPDATE projects SET linked_libraries_json = ? WHERE id = ?",
                (json.dumps(libs), project_id),
            )
        return self.get_project(project_id)  # type: ignore[return-value]

    def update_project(
        self,
        project_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        functional_unit: Optional[str] = None,
        linked_libraries: Optional[list[str]] = None,
        default_process_id: Optional[str] = None,
        default_method_id: Optional[str] = None,
        system_boundary: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        proj = self.get_project(project_id)
        if not proj:
            return None
        new_name = name.strip() if name is not None and name.strip() else proj["name"]
        new_desc = description if description is not None else proj["description"]
        new_fu = functional_unit if functional_unit is not None else proj["functional_unit"]
        new_libs = linked_libraries if linked_libraries is not None else proj["linked_libraries"]
        new_def_proc = default_process_id if default_process_id is not None else proj["default_process_id"]
        new_def_method = default_method_id if default_method_id is not None else proj["default_method_id"]
        new_boundary = system_boundary if system_boundary is not None else proj["system_boundary"]
        with self.registry_conn() as conn:
            conn.execute(
                """
                UPDATE projects SET
                    name = ?, description = ?, functional_unit = ?,
                    linked_libraries_json = ?, default_process_id = ?, default_method_id = ?,
                    system_boundary = ?
                WHERE id = ?
                """,
                (
                    new_name,
                    new_desc,
                    new_fu,
                    json.dumps(new_libs),
                    new_def_proc,
                    new_def_method,
                    new_boundary,
                    project_id,
                ),
            )
        return self.get_project(project_id)

    def delete_project(self, project_id: str) -> bool:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            return False
        with self.registry_conn() as conn:
            cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        if cur.rowcount > 0:
            try:
                if proj_path.exists():
                    proj_path.unlink()
            except OSError:
                pass
            return True
        return False

    def _project_row(self, r: sqlite3.Row) -> dict[str, Any]:
        keys = set(r.keys())
        return {
            "id": r["id"],
            "name": r["name"],
            "description": r["description"],
            "linked_libraries": json.loads(r["linked_libraries_json"] or "[]"),
            "functional_unit": r["functional_unit"],
            "default_process_id": r["default_process_id"],
            "default_method_id": r["default_method_id"],
            "system_boundary": (r["system_boundary"] if "system_boundary" in keys and r["system_boundary"] else "CRADLE_TO_CRADLE"),
            "created_at": r["created_at"],
        }

    # ------------------------------------------------------------------
    # Processes, Exchanges, Parameters, Scenarios (Layered Read / Foreground Write)
    # ------------------------------------------------------------------
    def upsert_process(self, db_path: Path, proc: dict[str, Any], library_id: Optional[str] = None) -> None:
        with self.layer_conn(db_path) as conn:
            conn.execute(
                """
                INSERT INTO processes (
                    id, name, category, location, stage, library_id, is_system_process,
                    allocation_method, description, canvas_x, canvas_y, subsystem
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, category=excluded.category, location=excluded.location,
                    stage=excluded.stage, is_system_process=excluded.is_system_process,
                    allocation_method=excluded.allocation_method, description=excluded.description,
                    canvas_x=excluded.canvas_x, canvas_y=excluded.canvas_y, subsystem=excluded.subsystem
                """,
                (
                    proc["id"],
                    proc["name"],
                    proc.get("category", "General"),
                    proc.get("location", "GLO"),
                    proc.get("stage", "A1-A3"),
                    library_id if library_id is not None else proc.get("library_id"),
                    1 if proc.get("is_system_process") else 0,
                    proc.get("allocation_method", "NONE"),
                    proc.get("description", ""),
                    float(proc.get("canvas_x", 100.0)),
                    float(proc.get("canvas_y", 100.0)),
                    proc.get("subsystem", ""),
                ),
            )
            if "exchanges" in proc:
                conn.execute("DELETE FROM exchanges WHERE process_id = ?", (proc["id"],))
                for ex in proc["exchanges"]:
                    ex_id = ex.get("id") or f"ex-{uuid.uuid4().hex[:10]}"
                    conn.execute(
                        """
                        INSERT INTO exchanges (
                            id, process_id, flow_id, flow_type, direction, amount, formula,
                            unit, is_reference, is_avoided, default_provider_id,
                            allocation_factor, price_per_unit, mass_per_unit, energy_per_unit,
                            uncertainty_json, comment
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            ex_id,
                            proc["id"],
                            ex["flow_id"],
                            ex.get("flow_type", "PRODUCT"),
                            ex.get("direction", "INPUT"),
                            float(ex.get("amount", 0.0)),
                            ex.get("formula", ""),
                            ex.get("unit", "kg"),
                            1 if ex.get("is_reference") else 0,
                            1 if ex.get("is_avoided") else 0,
                            ex.get("default_provider_id"),
                            ex.get("allocation_factor"),
                            ex.get("price_per_unit"),
                            ex.get("mass_per_unit"),
                            ex.get("energy_per_unit"),
                            json.dumps(ex.get("uncertainty") or {}),
                            ex.get("comment", ""),
                        ),
                    )

    def bulk_upsert_processes(
        self,
        db_path: Path,
        processes: list[dict[str, Any]],
        library_id: Optional[str] = None,
        progress_cb: Optional[Any] = None,
    ) -> None:
        """High-throughput single-transaction batch insert for large LCI libraries (USLCI, ecoinvent, Agribalyse)."""
        if not processes:
            return
        total = len(processes)
        with self.layer_conn(db_path) as conn:
            conn.execute("PRAGMA synchronous = NORMAL;")
            for idx, proc in enumerate(processes):
                conn.execute(
                    """
                    INSERT INTO processes (
                        id, name, category, location, stage, library_id, is_system_process,
                        allocation_method, description, canvas_x, canvas_y, subsystem
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name, category=excluded.category, location=excluded.location,
                        stage=excluded.stage, is_system_process=excluded.is_system_process,
                        allocation_method=excluded.allocation_method, description=excluded.description,
                        canvas_x=excluded.canvas_x, canvas_y=excluded.canvas_y, subsystem=excluded.subsystem
                    """,
                    (
                        proc["id"],
                        proc["name"],
                        proc.get("category", "General"),
                        proc.get("location", "GLO"),
                        proc.get("stage", "A1-A3"),
                        library_id if library_id is not None else proc.get("library_id"),
                        1 if proc.get("is_system_process") else 0,
                        proc.get("allocation_method", "NONE"),
                        proc.get("description", ""),
                        float(proc.get("canvas_x", 100.0)),
                        float(proc.get("canvas_y", 100.0)),
                        proc.get("subsystem", ""),
                    ),
                )
                if "exchanges" in proc:
                    conn.execute("DELETE FROM exchanges WHERE process_id = ?", (proc["id"],))
                    ex_rows = [
                        (
                            ex.get("id") or f"ex-{uuid.uuid4().hex[:10]}",
                            proc["id"],
                            ex["flow_id"],
                            ex.get("flow_type", "PRODUCT"),
                            ex.get("direction", "INPUT"),
                            float(ex.get("amount", 0.0)),
                            ex.get("formula", ""),
                            ex.get("unit", "kg"),
                            1 if ex.get("is_reference") else 0,
                            1 if ex.get("is_avoided") else 0,
                            ex.get("default_provider_id"),
                            ex.get("allocation_factor"),
                            ex.get("price_per_unit"),
                            ex.get("mass_per_unit"),
                            ex.get("energy_per_unit"),
                            json.dumps(ex.get("uncertainty") or {}),
                            ex.get("comment", ""),
                        )
                        for ex in proc["exchanges"]
                    ]
                    if ex_rows:
                        conn.executemany(
                            """
                            INSERT INTO exchanges (
                                id, process_id, flow_id, flow_type, direction, amount, formula,
                                unit, is_reference, is_avoided, default_provider_id,
                                allocation_factor, price_per_unit, mass_per_unit, energy_per_unit,
                                uncertainty_json, comment
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            ex_rows,
                        )
                if progress_cb and (idx % max(1, total // 20) == 0 or idx == total - 1):
                    progress_cb(60.0 + ((idx + 1) / total) * 38.0, f"Persisting process {idx + 1}/{total}")

    def update_process_layout(self, project_id: str, process_id: str, x: float, y: float, subsystem: Optional[str] = None) -> bool:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            return False
        with self.layer_conn(proj_path) as conn:
            row = conn.execute("SELECT id FROM processes WHERE id = ?", (process_id,)).fetchone()
            if not row:
                return False
            if subsystem is not None:
                conn.execute(
                    "UPDATE processes SET canvas_x = ?, canvas_y = ?, subsystem = ? WHERE id = ?",
                    (x, y, subsystem, process_id),
                )
            else:
                conn.execute(
                    "UPDATE processes SET canvas_x = ?, canvas_y = ? WHERE id = ?",
                    (x, y, process_id),
                )
            return True

    def delete_foreground_process(self, project_id: str, process_id: str) -> bool:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            return False
        with self.layer_conn(proj_path) as conn:
            cur = conn.execute("DELETE FROM processes WHERE id = ?", (process_id,))
            return cur.rowcount > 0

    def _read_processes_from_db(self, db_path: Path, source_layer: str) -> dict[str, dict[str, Any]]:
        if not db_path.exists():
            return {}
        with self.layer_conn(db_path) as conn:
            p_rows = conn.execute("SELECT * FROM processes ORDER BY stage, category, name").fetchall()
            e_rows = conn.execute("SELECT * FROM exchanges ORDER BY is_reference DESC, direction, id").fetchall()
        ex_by_proc: dict[str, list[dict[str, Any]]] = {}
        for e in e_rows:
            ex_by_proc.setdefault(e["process_id"], []).append(
                {
                    "id": e["id"],
                    "process_id": e["process_id"],
                    "flow_id": e["flow_id"],
                    "flow_type": e["flow_type"],
                    "direction": e["direction"],
                    "amount": e["amount"],
                    "formula": e["formula"],
                    "unit": e["unit"],
                    "is_reference": bool(e["is_reference"]),
                    "is_avoided": bool(e["is_avoided"]),
                    "default_provider_id": e["default_provider_id"],
                    "allocation_factor": e["allocation_factor"],
                    "price_per_unit": e["price_per_unit"],
                    "mass_per_unit": e["mass_per_unit"],
                    "energy_per_unit": e["energy_per_unit"],
                    "uncertainty": json.loads(e["uncertainty_json"] or "{}"),
                    "comment": e["comment"],
                }
            )
        out: dict[str, dict[str, Any]] = {}
        for p in p_rows:
            out[p["id"]] = {
                "id": p["id"],
                "name": p["name"],
                "category": p["category"],
                "location": p["location"],
                "stage": p["stage"],
                "library_id": p["library_id"] if source_layer != "FOREGROUND" else None,
                "is_readonly": source_layer != "FOREGROUND",
                "is_system_process": bool(p["is_system_process"]),
                "allocation_method": p["allocation_method"],
                "description": p["description"],
                "canvas_x": p["canvas_x"],
                "canvas_y": p["canvas_y"],
                "subsystem": p["subsystem"],
                "exchanges": ex_by_proc.get(p["id"], []),
            }
        return out

    def load_composed_processes(self, project_id: str) -> dict[str, dict[str, Any]]:
        """Compose linked Reference Libraries (background) + Project Foreground (editable)."""
        proj = self.get_project(project_id)
        if not proj:
            raise KeyError(f"Project '{project_id}' not found")
        composed: dict[str, dict[str, Any]] = {}
        for lib_id in proj["linked_libraries"]:
            lib_path = self.get_library_path(lib_id)
            if lib_path:
                composed.update(self._read_processes_from_db(lib_path, lib_id))
        proj_path = self.get_project_path(project_id)
        if proj_path:
            composed.update(self._read_processes_from_db(proj_path, "FOREGROUND"))

        # Enrich exchange metadata (flow_name, provider_name, provider_location)
        flows_map = self.get_flows_map()
        for proc in composed.values():
            for ex in proc["exchanges"]:
                f = flows_map.get(ex["flow_id"])
                ex["flow_name"] = f["name"] if f else ex["flow_id"]
                ex["compartment"] = f["compartment"] if f else ""
                ex["sub_compartment"] = f["sub_compartment"] if f else ""
                ex["is_long_term"] = f["is_long_term"] if f else False
                prov_id = ex.get("default_provider_id")
                if prov_id and prov_id in composed:
                    ex["provider_name"] = composed[prov_id]["name"]
                    ex["provider_location"] = composed[prov_id]["location"]
                else:
                    ex["provider_name"] = None
                    ex["provider_location"] = None
        return composed

    # ------------------------------------------------------------------
    # Parameters & Scenarios
    # ------------------------------------------------------------------
    def upsert_global_parameter(self, param: dict[str, Any]) -> None:
        with self.registry_conn() as conn:
            conn.execute(
                """
                INSERT INTO global_parameters (id, name, value, formula, unit, min_value, max_value, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    value=excluded.value, formula=excluded.formula, unit=excluded.unit,
                    min_value=excluded.min_value, max_value=excluded.max_value, description=excluded.description
                """,
                (
                    param.get("id") or f"gp-{uuid.uuid4().hex[:8]}",
                    param["name"],
                    float(param["value"]),
                    param.get("formula", ""),
                    param.get("unit", ""),
                    param.get("min_value"),
                    param.get("max_value"),
                    param.get("description", ""),
                ),
            )

    def list_global_parameters(self) -> list[dict[str, Any]]:
        with self.registry_conn() as conn:
            rows = conn.execute("SELECT * FROM global_parameters ORDER BY name").fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "scope": "GLOBAL",
                "owner_id": None,
                "value": r["value"],
                "formula": r["formula"],
                "unit": r["unit"],
                "min_value": r["min_value"],
                "max_value": r["max_value"],
                "description": r["description"],
            }
            for r in rows
        ]

    def upsert_project_parameter(self, project_id: str, param: dict[str, Any]) -> None:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            raise KeyError(f"Project '{project_id}' not found")
        with self.layer_conn(proj_path) as conn:
            conn.execute(
                """
                INSERT INTO parameters (id, name, scope, owner_id, value, formula, unit, min_value, max_value, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, scope=excluded.scope, owner_id=excluded.owner_id,
                    value=excluded.value, formula=excluded.formula, unit=excluded.unit,
                    min_value=excluded.min_value, max_value=excluded.max_value, description=excluded.description
                """,
                (
                    param.get("id") or f"par-{uuid.uuid4().hex[:8]}",
                    param["name"],
                    param.get("scope", "PROJECT"),
                    param.get("owner_id") or project_id,
                    float(param["value"]),
                    param.get("formula", ""),
                    param.get("unit", ""),
                    param.get("min_value"),
                    param.get("max_value"),
                    param.get("description", ""),
                ),
            )

    def delete_project_parameter(self, project_id: str, param_id: str) -> bool:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            return False
        with self.layer_conn(proj_path) as conn:
            cur = conn.execute("DELETE FROM parameters WHERE id = ?", (param_id,))
            return cur.rowcount > 0

    def list_project_parameters(self, project_id: str) -> list[dict[str, Any]]:
        proj_path = self.get_project_path(project_id)
        if not proj_path or not proj_path.exists():
            return []
        with self.layer_conn(proj_path) as conn:
            rows = conn.execute("SELECT * FROM parameters ORDER BY scope, name").fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "scope": r["scope"],
                "owner_id": r["owner_id"],
                "value": r["value"],
                "formula": r["formula"],
                "unit": r["unit"],
                "min_value": r["min_value"],
                "max_value": r["max_value"],
                "description": r["description"],
            }
            for r in rows
        ]

    def upsert_scenario(self, project_id: str, scenario: dict[str, Any]) -> None:
        proj_path = self.get_project_path(project_id)
        if not proj_path:
            raise KeyError(f"Project '{project_id}' not found")
        with self.layer_conn(proj_path) as conn:
            conn.execute(
                """
                INSERT INTO scenarios (
                    id, name, target_process_id, functional_unit_amount,
                    functional_unit_unit, allocation_override, parameter_overrides_json, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, target_process_id=excluded.target_process_id,
                    functional_unit_amount=excluded.functional_unit_amount,
                    functional_unit_unit=excluded.functional_unit_unit,
                    allocation_override=excluded.allocation_override,
                    parameter_overrides_json=excluded.parameter_overrides_json,
                    description=excluded.description
                """,
                (
                    scenario.get("id") or f"scen-{uuid.uuid4().hex[:8]}",
                    scenario["name"],
                    scenario["target_process_id"],
                    float(scenario.get("functional_unit_amount", 1.0)),
                    scenario.get("functional_unit_unit", "item"),
                    scenario.get("allocation_override"),
                    json.dumps(scenario.get("parameter_overrides", {})),
                    scenario.get("description", ""),
                ),
            )

    def list_scenarios(self, project_id: str) -> list[dict[str, Any]]:
        proj_path = self.get_project_path(project_id)
        if not proj_path or not proj_path.exists():
            return []
        with self.layer_conn(proj_path) as conn:
            rows = conn.execute("SELECT * FROM scenarios ORDER BY rowid").fetchall()
        return [
            {
                "id": r["id"],
                "name": r["name"],
                "target_process_id": r["target_process_id"],
                "functional_unit_amount": r["functional_unit_amount"],
                "functional_unit_unit": r["functional_unit_unit"],
                "allocation_override": r["allocation_override"],
                "parameter_overrides": json.loads(r["parameter_overrides_json"] or "{}"),
                "description": r["description"],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Flow Mapping Workbench
    # ------------------------------------------------------------------
    def upsert_flow_mapping(self, mapping: dict[str, Any]) -> None:
        with self.registry_conn() as conn:
            conn.execute(
                """
                INSERT INTO flow_mappings (
                    id, source_system, source_flow_name, source_compartment,
                    target_flow_id, conversion_factor, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    target_flow_id=excluded.target_flow_id,
                    conversion_factor=excluded.conversion_factor,
                    status=excluded.status
                """,
                (
                    mapping["id"],
                    mapping["source_system"],
                    mapping["source_flow_name"],
                    mapping.get("source_compartment", ""),
                    mapping.get("target_flow_id"),
                    float(mapping.get("conversion_factor", 1.0)),
                    mapping.get("status", "UNMAPPED"),
                ),
            )

    def list_flow_mappings(self, status: Optional[str] = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM flow_mappings"
        params: list[Any] = []
        if status:
            sql += " WHERE status = ?"
            params.append(status)
        sql += " ORDER BY status DESC, source_system, source_flow_name"
        with self.registry_conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [
            {
                "id": r["id"],
                "source_system": r["source_system"],
                "source_flow_name": r["source_flow_name"],
                "source_compartment": r["source_compartment"],
                "target_flow_id": r["target_flow_id"],
                "conversion_factor": r["conversion_factor"],
                "status": r["status"],
            }
            for r in rows
        ]
