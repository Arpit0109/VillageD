"""Project benefit and benefit/cost scoring used by the OR-Tools solver."""
import math
from typing import Any, Mapping, Optional

DEFAULT_SECTOR_WEIGHTS = {
    "Water": 0.25, "Roads": 0.20, "Sanitation": 0.18,
    "Healthcare": 0.17, "Education": 0.10, "Electricity": 0.10,
}
# Proposed defaults; the original objective module was not supplied.
DEFAULT_OBJECTIVE_WEIGHTS = {"priority": 0.40, "impact": 0.35, "beneficiaries": 0.25}
BENEFICIARY_REFERENCE = 1000.0


def _number(value: Any, default: float = 0.0) -> float:
    try:
        n = float(value)
        return n if math.isfinite(n) else default
    except (ValueError, TypeError, OverflowError):
        return default


def normalize_sector(value: Any) -> str:
    key = str(value or "Other").strip().lower()
    return {"health": "healthcare", "power": "electricity"}.get(key, key)


def _score(value: Any) -> float:
    return max(0.0, min(100.0, _number(value)))


def compute_project_benefit(
    project: Mapping[str, Any],
    sector_weights: Optional[Mapping[str, float]] = None,
    objective_weights: Optional[Mapping[str, float]] = None,
) -> float:
    sectors = DEFAULT_SECTOR_WEIGHTS if sector_weights is None else sector_weights
    objectives = DEFAULT_OBJECTIVE_WEIGHTS if objective_weights is None else objective_weights
    sector_map = {normalize_sector(k): max(0.0, _number(v)) for k, v in sectors.items()}
    priority = project.get("priority_score")
    if priority is None:
        priority = _number(project.get("priority"), 3.0) * 20.0
    impact = project.get("expected_impact")
    if impact is None:
        impact = 75.0
    beneficiaries = max(0.0, _number(project.get("estimated_beneficiaries")))
    score = (
        _score(priority) * max(0.0, _number(objectives.get("priority")))
        + _score(impact) * max(0.0, _number(objectives.get("impact")))
        + _score(beneficiaries / BENEFICIARY_REFERENCE * 100.0)
          * max(0.0, _number(objectives.get("beneficiaries")))
    )
    return score * sector_map.get(normalize_sector(project.get("sector")), 0.10)


def compute_benefit_cost_ratio(benefit: float, cost: float) -> float:
    cost = _number(cost)
    return round(_number(benefit) / cost, 3) if cost > 0 else 0.0
