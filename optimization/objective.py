"""
Google OR-Tools Budget Optimization Engine
Nagpur District Rural Development Decision-Support System

Module: optimization/objective.py
Description:
Formulates transparent, multi-attribute objective weights and benefit scoring
for candidate village development projects.

Objective Formulation:
The optimization goal is to maximize total estimated social welfare benefit
while adhering strictly to financial, technical, and eligibility constraints.

Benefit Calculation:
Benefit_j = [
    w_priority * Priority_j +
    w_impact * Impact_j +
    w_beneficiaries * NormalizedBeneficiaries_j
] * SectorWeight_sector(j)

Default Weights:
- Priority Score Weight (w_priority): 0.35 (Targets villages with severe deficits)
- Estimated Impact Weight (w_impact): 0.35 (Measures sector-specific technological gain)
- Beneficiaries Reach Weight (w_beneficiaries): 0.30 (Log-scaled population reach)
"""

import math
from typing import Dict, Any, Optional

DEFAULT_OBJECTIVE_WEIGHTS = {
    "priority_weight": 0.35,
    "impact_weight": 0.35,
    "beneficiaries_weight": 0.30,
}

DEFAULT_SECTOR_WEIGHTS = {
    "Water": 0.25,
    "Roads": 0.20,
    "Sanitation": 0.18,
    "Healthcare": 0.17,
    "Education": 0.10,
    "Electricity": 0.10,
}


def normalize_beneficiaries(beneficiaries: int, max_scale: int = 10000) -> float:
    """
    Log-scales population reach to avoid massive villages completely starving smaller hamlets
    while still rewarding broad citizen impact. Returns a normalized score in [0, 100].
    """
    if beneficiaries <= 0:
        return 0.0
    log_val = math.log10(max(1, beneficiaries))
    log_max = math.log10(max_scale)
    return min(100.0, (log_val / log_max) * 100.0)


def compute_project_benefit(
    project: Dict[str, Any],
    sector_weights: Optional[Dict[str, float]] = None,
    objective_weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    Computes transparent multi-criteria benefit score for a single candidate project.

    Parameters:
        project: Dictionary containing:
            - priority_score (0-100)
            - expected_impact (0-100)
            - estimated_beneficiaries (int)
            - sector (str)
            - estimated_cost (float, ₹ Lakhs)
        sector_weights: Optional officer sector preferences (summing to ~1.0)
        objective_weights: Weights for priority, impact, and beneficiaries

    Returns:
        float: Calculated development benefit score
    """
    s_weights = sector_weights or DEFAULT_SECTOR_WEIGHTS
    o_weights = objective_weights or DEFAULT_OBJECTIVE_WEIGHTS

    w_p = o_weights.get("priority_weight", 0.35)
    w_i = o_weights.get("impact_weight", 0.35)
    w_b = o_weights.get("beneficiaries_weight", 0.30)

    # 1. Attributes
    priority = float(project.get("priority_score", 50.0))
    impact = float(project.get("expected_impact", 50.0))
    beneficiaries = int(project.get("estimated_beneficiaries", 500))
    sector = project.get("sector", "Water")

    # 2. Normalized components
    norm_bene = normalize_beneficiaries(beneficiaries)
    composite_base = (w_p * priority) + (w_i * impact) + (w_b * norm_bene)

    # 3. Sector multiplier (case-insensitive)
    sector_mult = 1.0
    for s_name, s_w in s_weights.items():
        if s_name.lower() == sector.lower():
            sector_mult = s_w * 6.0  # Normalized so average sector weight 1/6 has factor 1.0
            break

    total_benefit = round(composite_base * sector_mult, 3)
    return total_benefit


def compute_benefit_cost_ratio(benefit: float, cost: float) -> float:
    """Calculates Benefit-to-Cost Ratio (BCR = Benefit / Cost_in_Lakhs)."""
    if cost <= 0:
        return 0.0
    return round(benefit / cost, 3)
