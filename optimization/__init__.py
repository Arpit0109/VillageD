"""
Google OR-Tools Budget Optimization Package
Nagpur District Rural Development Decision-Support System
"""

from optimization.objective import (
    compute_project_benefit,
    compute_benefit_cost_ratio,
    DEFAULT_SECTOR_WEIGHTS,
    DEFAULT_OBJECTIVE_WEIGHTS,
)

from optimization.budget_optimizer import (
    ORToolsBudgetOptimizer,
    ortools_budget_optimizer,
    STANDARD_PROJECT_CATALOGUE,
)

# Backward compatibility
BudgetOptimizer = ORToolsBudgetOptimizer

__all__ = [
    "BudgetOptimizer",
    "ORToolsBudgetOptimizer",
    "ortools_budget_optimizer",
    "compute_project_benefit",
    "compute_benefit_cost_ratio",
    "DEFAULT_SECTOR_WEIGHTS",
    "DEFAULT_OBJECTIVE_WEIGHTS",
    "STANDARD_PROJECT_CATALOGUE",
]