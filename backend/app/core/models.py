"""Core Pydantic domain models for VU.LCA.N."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class FlowType(str, Enum):
    PRODUCT = "PRODUCT"
    WASTE = "WASTE"
    ELEMENTARY = "ELEMENTARY"


class Direction(str, Enum):
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"


class AllocationMethod(str, Enum):
    NONE = "NONE"
    PHYSICAL_MASS = "PHYSICAL_MASS"
    PHYSICAL_ENERGY = "PHYSICAL_ENERGY"
    ECONOMIC = "ECONOMIC"
    CAUSAL = "CAUSAL"
    SUBSTITUTION = "SUBSTITUTION"


class UncertaintyType(str, Enum):
    NONE = "NONE"
    LOGNORMAL = "LOGNORMAL"
    NORMAL = "NORMAL"
    TRIANGULAR = "TRIANGULAR"
    UNIFORM = "UNIFORM"


class ParameterScope(str, Enum):
    GLOBAL = "GLOBAL"
    PROJECT = "PROJECT"
    PROCESS = "PROCESS"


class LifecycleStage(str, Enum):
    A1_A3 = "A1-A3"
    A4_A5 = "A4-A5"
    B1_B7 = "B1-B7"
    C1_C4 = "C1-C4"
    D = "D"
    UNASSIGNED = "UNASSIGNED"


class SystemBoundary(str, Enum):
    CRADLE_TO_CRADLE = "CRADLE_TO_CRADLE"
    CRADLE_TO_GRAVE = "CRADLE_TO_GRAVE"
    CRADLE_TO_SITE = "CRADLE_TO_SITE"
    CRADLE_TO_GATE = "CRADLE_TO_GATE"
    GATE_TO_GATE = "GATE_TO_GATE"


SYSTEM_BOUNDARY_LABELS: dict[str, str] = {
    SystemBoundary.CRADLE_TO_CRADLE.value: "Cradle-to-Cradle (A1–D, Full + Credits)",
    SystemBoundary.CRADLE_TO_GRAVE.value: "Cradle-to-Grave (A1–C4, Excl. Module D)",
    SystemBoundary.CRADLE_TO_SITE.value: "Cradle-to-Site / Delivery (A1–A5)",
    SystemBoundary.CRADLE_TO_GATE.value: "Cradle-to-Gate (A1–A3, Production Only)",
    SystemBoundary.GATE_TO_GATE.value: "Gate-to-Gate (Foreground Operations Only)",
}


class MethodGroup(str, Enum):
    MULTI_ISSUE = "MULTI_ISSUE"
    SINGLE_ISSUE = "SINGLE_ISSUE"
    REGIONAL_SECTOR_MONETARY = "REGIONAL_SECTOR_MONETARY"
    CUSTOM = "CUSTOM"


class MethodLevel(str, Enum):
    MIDPOINT = "MIDPOINT"
    ENDPOINT = "ENDPOINT"
    COMBINED = "COMBINED"
    MONETARY = "MONETARY"
    SINGLE_SCORE = "SINGLE_SCORE"


class PedigreeScores(BaseModel):
    reliability: int = Field(default=2, ge=1, le=5)
    completeness: int = Field(default=2, ge=1, le=5)
    temporal: int = Field(default=2, ge=1, le=5)
    geographical: int = Field(default=2, ge=1, le=5)
    technological: int = Field(default=2, ge=1, le=5)


class UncertaintySpec(BaseModel):
    type: UncertaintyType = UncertaintyType.NONE
    param1: Optional[float] = None  # mean / mode / min
    param2: Optional[float] = None  # gsd / sd / max
    param3: Optional[float] = None  # max for triangular
    pedigree: Optional[PedigreeScores] = None


class Flow(BaseModel):
    id: str
    name: str
    flow_type: FlowType
    unit: str
    compartment: str = ""
    sub_compartment: str = ""
    is_long_term: bool = False
    cas_number: str = ""
    synonyms: list[str] = Field(default_factory=list)
    description: str = ""


class Exchange(BaseModel):
    id: str
    process_id: str
    flow_id: str
    flow_name: Optional[str] = None
    flow_type: FlowType = FlowType.PRODUCT
    direction: Direction = Direction.INPUT
    amount: float = 0.0
    formula: str = ""
    unit: str = "kg"
    is_reference: bool = False
    is_avoided: bool = False
    default_provider_id: Optional[str] = None
    provider_name: Optional[str] = None
    provider_location: Optional[str] = None
    allocation_factor: Optional[float] = None
    price_per_unit: Optional[float] = None
    mass_per_unit: Optional[float] = None
    energy_per_unit: Optional[float] = None
    uncertainty: UncertaintySpec = Field(default_factory=UncertaintySpec)
    comment: str = ""


class Process(BaseModel):
    id: str
    name: str
    category: str = "General"
    location: str = "GLO"
    stage: LifecycleStage = LifecycleStage.A1_A3
    library_id: Optional[str] = None
    is_system_process: bool = False
    allocation_method: AllocationMethod = AllocationMethod.NONE
    description: str = ""
    canvas_x: float = 100.0
    canvas_y: float = 100.0
    subsystem: str = ""
    exchanges: list[Exchange] = Field(default_factory=list)


class Parameter(BaseModel):
    id: str
    name: str
    scope: ParameterScope = ParameterScope.PROJECT
    owner_id: Optional[str] = None  # project_id or process_id
    value: float = 0.0
    formula: str = ""
    unit: str = ""
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    description: str = ""


class ScenarioVariant(BaseModel):
    id: str
    name: str
    target_process_id: str
    functional_unit_amount: float = 1.0
    functional_unit_unit: str = "item"
    allocation_override: Optional[AllocationMethod] = None
    parameter_overrides: dict[str, float] = Field(default_factory=dict)
    description: str = ""


class CharacterizationFactor(BaseModel):
    flow_id: str
    flow_name: Optional[str] = None
    location: str = "GLO"
    value: float
    unit: str = ""
    is_long_term: bool = False


class ImpactCategory(BaseModel):
    id: str
    method_id: str
    name: str
    short_name: str = ""
    unit: str
    damage_area: str = ""  # Midpoint / Human Health / Ecosystems / Resources / Monetary
    normalization_factor: Optional[float] = None  # Reference impact per person-year (divide characterized by NF)
    weighting_factor: Optional[float] = None      # Weighting multiplier for Single Score
    factors: list[CharacterizationFactor] = Field(default_factory=list)


class LCIAMethod(BaseModel):
    id: str
    name: str
    version: str = ""
    group: MethodGroup = MethodGroup.MULTI_ISSUE
    level: MethodLevel = MethodLevel.MIDPOINT
    geographic_focus: str = "Global"
    perspective: str = ""  # H / I / E / ""
    supports_lt_toggle: bool = True
    supports_biogenic_toggle: bool = False
    has_normalization: bool = False
    has_weighting: bool = False
    single_score_unit: str = "Pt"
    description: str = ""
    categories: list[ImpactCategory] = Field(default_factory=list)


class FlowMappingEntry(BaseModel):
    id: str
    source_system: str
    source_flow_name: str
    source_compartment: str = ""
    target_flow_id: Optional[str] = None
    conversion_factor: float = 1.0
    status: Literal["MAPPED", "UNMAPPED", "AUTO"] = "UNMAPPED"


class ProjectInfo(BaseModel):
    id: str
    name: str
    description: str = ""
    linked_libraries: list[str] = Field(default_factory=list)
    functional_unit: str = ""
    default_process_id: Optional[str] = None
    default_method_id: Optional[str] = None
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE
    created_at: str = ""


class CalculationRequest(BaseModel):
    project_id: str
    target_process_id: str
    amount: float = 1.0
    method_id: str
    allocation_method: Optional[AllocationMethod] = None
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE
    include_long_term: bool = True
    include_biogenic: bool = True
    parameter_overrides: dict[str, float] = Field(default_factory=dict)
    cutoff_percent: float = 1.0
    max_spa_paths: int = 20
    selected_category_id: Optional[str] = None


class ComparisonRequest(BaseModel):
    project_id: str
    method_id: str
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE
    include_long_term: bool = True
    include_biogenic: bool = True
    variants: list[ScenarioVariant]


class SensitivityRequest(BaseModel):
    project_id: str
    target_process_id: str
    amount: float = 1.0
    method_id: str
    category_id: Optional[str] = None
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE
    include_long_term: bool = True
    include_biogenic: bool = True
    parameter_names: list[str] = Field(default_factory=list)
    perturbation_pct: float = 20.0
    sweep_steps: int = 9


class MonteCarloRequest(BaseModel):
    project_id: str
    target_process_id: str
    compare_process_id: Optional[str] = None
    amount: float = 1.0
    compare_amount: float = 1.0
    method_id: str
    system_boundary: SystemBoundary = SystemBoundary.CRADLE_TO_CRADLE
    iterations: int = Field(default=300, ge=20, le=5000)
    seed: int = 42
    include_long_term: bool = True
    include_biogenic: bool = True
    parameter_overrides: dict[str, float] = Field(default_factory=dict)
    compare_parameter_overrides: dict[str, float] = Field(default_factory=dict)
