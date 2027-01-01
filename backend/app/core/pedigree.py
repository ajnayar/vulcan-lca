"""Ecoinvent v3 / ISO 14044 Pedigree Matrix uncertainty & DQI aggregation."""

from __future__ import annotations

import math
from typing import Optional

from app.core.models import PedigreeScores

# Ecoinvent v3 additional lognormal variance (sigma_i^2 = (ln(GSD_i))^2) for scores 1..5
# Source: Weidema et al. (2013), Overview and methodology, ecoinvent report No. 1(v3)
PEDIGREE_VARIANCE_TABLE: dict[str, tuple[float, float, float, float, float]] = {
    "reliability": (0.0, 0.0006, 0.002, 0.008, 0.04),
    "completeness": (0.0, 0.0001, 0.0006, 0.002, 0.008),
    "temporal": (0.0, 0.0002, 0.002, 0.008, 0.04),
    "geographical": (0.0, 2.5e-5, 0.0001, 0.0006, 0.002),
    "technological": (0.0, 0.0006, 0.008, 0.04, 0.12),
}

# Basic uncertainty variance sigma_b^2 by flow/exchange archetype (ecoinvent default = 0.0006 -> GSD ~1.05)
DEFAULT_BASE_VARIANCE = 0.0006


def pedigree_additional_variance(scores: PedigreeScores) -> float:
    """Return sum of additional lognormal variances from the 5 pedigree scores (1-5)."""
    return (
        PEDIGREE_VARIANCE_TABLE["reliability"][scores.reliability - 1]
        + PEDIGREE_VARIANCE_TABLE["completeness"][scores.completeness - 1]
        + PEDIGREE_VARIANCE_TABLE["temporal"][scores.temporal - 1]
        + PEDIGREE_VARIANCE_TABLE["geographical"][scores.geographical - 1]
        + PEDIGREE_VARIANCE_TABLE["technological"][scores.technological - 1]
    )


def combined_gsd(base_gsd: Optional[float], scores: Optional[PedigreeScores]) -> float:
    """Compute combined Geometric Standard Deviation (GSD = exp(sigma)) from base GSD + pedigree."""
    if base_gsd and base_gsd > 1.0:
        base_var = (math.log(base_gsd)) ** 2
    else:
        base_var = DEFAULT_BASE_VARIANCE if scores else 0.0
    add_var = pedigree_additional_variance(scores) if scores else 0.0
    total_var = base_var + add_var
    if total_var <= 0.0:
        return 1.0
    return math.exp(math.sqrt(total_var))


def dqi_composite_score(scores: PedigreeScores) -> float:
    """Return mean DQI score (1.0 = highest quality, 5.0 = lowest quality)."""
    return (
        scores.reliability
        + scores.completeness
        + scores.temporal
        + scores.geographical
        + scores.technological
    ) / 5.0


def dqi_rating_label(composite: float) -> str:
    """Map composite DQI (1.0-5.0) to ISO/ILCD qualitative rating."""
    if composite <= 1.6:
        return "Very Good"
    if composite <= 2.4:
        return "Good"
    if composite <= 3.2:
        return "Fair"
    if composite <= 4.0:
        return "Poor"
    return "Very Poor"
