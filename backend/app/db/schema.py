"""Layered SQLite schema definitions for VU.LCA.N.

Architecture:
1. registry.db:
   - Canonical Flow Registry (elementary compartments, LT flags, CAS, synonyms)
   - LCIA Methods, Impact Categories, Regionalized Characterization Factors
   - Cross-database Flow Mappings workbench table
   - Global Parameters
   - Reference LCI Library & Foreground Project catalogs
2. libraries/<lib_id>.sqlite (Immutable shared Reference LCI Libraries):
   - processes, exchanges, parameters
3. projects/<project_id>.sqlite (Lightweight per-project Foreground DBs):
   - processes, exchanges, parameters, scenarios
"""

REGISTRY_SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS flows (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    flow_type TEXT NOT NULL,
    unit TEXT NOT NULL,
    compartment TEXT DEFAULT '',
    sub_compartment TEXT DEFAULT '',
    is_long_term INTEGER DEFAULT 0,
    cas_number TEXT DEFAULT '',
    synonyms_json TEXT DEFAULT '[]',
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS lcia_methods (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT DEFAULT '',
    method_group TEXT NOT NULL,
    level TEXT NOT NULL,
    geographic_focus TEXT DEFAULT 'Global',
    perspective TEXT DEFAULT '',
    supports_lt_toggle INTEGER DEFAULT 1,
    supports_biogenic_toggle INTEGER DEFAULT 0,
    has_normalization INTEGER DEFAULT 0,
    has_weighting INTEGER DEFAULT 0,
    single_score_unit TEXT DEFAULT 'Pt',
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS impact_categories (
    id TEXT PRIMARY KEY,
    method_id TEXT NOT NULL REFERENCES lcia_methods(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    short_name TEXT DEFAULT '',
    unit TEXT NOT NULL,
    damage_area TEXT DEFAULT 'Midpoint',
    normalization_factor REAL,
    weighting_factor REAL
);

CREATE TABLE IF NOT EXISTS characterization_factors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id TEXT NOT NULL REFERENCES impact_categories(id) ON DELETE CASCADE,
    flow_id TEXT NOT NULL,
    location TEXT DEFAULT 'GLO',
    value REAL NOT NULL,
    unit TEXT DEFAULT '',
    is_long_term INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_cf_cat_flow ON characterization_factors(category_id, flow_id);

CREATE TABLE IF NOT EXISTS flow_mappings (
    id TEXT PRIMARY KEY,
    source_system TEXT NOT NULL,
    source_flow_name TEXT NOT NULL,
    source_compartment TEXT DEFAULT '',
    target_flow_id TEXT,
    conversion_factor REAL DEFAULT 1.0,
    status TEXT DEFAULT 'UNMAPPED'
);

CREATE TABLE IF NOT EXISTS global_parameters (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    value REAL NOT NULL,
    formula TEXT DEFAULT '',
    unit TEXT DEFAULT '',
    min_value REAL,
    max_value REAL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS libraries (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT DEFAULT '1.0',
    source_format TEXT DEFAULT 'VULCAN',
    is_readonly INTEGER DEFAULT 1,
    description TEXT DEFAULT '',
    db_path TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    linked_libraries_json TEXT DEFAULT '[]',
    functional_unit TEXT DEFAULT '',
    default_process_id TEXT,
    default_method_id TEXT,
    system_boundary TEXT DEFAULT 'CRADLE_TO_CRADLE',
    db_path TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

LCI_LAYER_SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS processes (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT DEFAULT 'General',
    location TEXT DEFAULT 'GLO',
    stage TEXT DEFAULT 'A1-A3',
    library_id TEXT,
    is_system_process INTEGER DEFAULT 0,
    allocation_method TEXT DEFAULT 'NONE',
    description TEXT DEFAULT '',
    canvas_x REAL DEFAULT 100.0,
    canvas_y REAL DEFAULT 100.0,
    subsystem TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS exchanges (
    id TEXT PRIMARY KEY,
    process_id TEXT NOT NULL REFERENCES processes(id) ON DELETE CASCADE,
    flow_id TEXT NOT NULL,
    flow_type TEXT NOT NULL,
    direction TEXT NOT NULL,
    amount REAL NOT NULL,
    formula TEXT DEFAULT '',
    unit TEXT DEFAULT 'kg',
    is_reference INTEGER DEFAULT 0,
    is_avoided INTEGER DEFAULT 0,
    default_provider_id TEXT,
    allocation_factor REAL,
    price_per_unit REAL,
    mass_per_unit REAL,
    energy_per_unit REAL,
    uncertainty_json TEXT DEFAULT '{}',
    comment TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_exchanges_proc ON exchanges(process_id);

CREATE TABLE IF NOT EXISTS parameters (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    scope TEXT NOT NULL,
    owner_id TEXT,
    value REAL NOT NULL,
    formula TEXT DEFAULT '',
    unit TEXT DEFAULT '',
    min_value REAL,
    max_value REAL,
    description TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS scenarios (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    target_process_id TEXT NOT NULL,
    functional_unit_amount REAL DEFAULT 1.0,
    functional_unit_unit TEXT DEFAULT 'item',
    allocation_override TEXT,
    parameter_overrides_json TEXT DEFAULT '{}',
    description TEXT DEFAULT ''
);
"""
