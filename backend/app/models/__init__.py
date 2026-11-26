"""
Normalized Database Models for Nagpur Village Decision Support System.
Contains all core tables and optimization selection junction tables.
"""

from backend.app.models.village import Village
from backend.app.models.village_demographics import VillageDemographics
from backend.app.models.village_amenities import VillageAmenities
from backend.app.models.village_sector import VillageSector
from backend.app.models.complaint import CitizenComplaint
from backend.app.models.project import Project
from backend.app.models.budget import DistrictBudget
from backend.app.models.priority_prediction import PriorityPrediction
from backend.app.models.explanation import Explanation
from backend.app.models.hotspot_cluster import HotspotCluster
from backend.app.models.optimization_result import OptimizationResult, OptimizationSelectedProject
from backend.app.models.scenario_result import ScenarioResult, ScenarioSelectedProject
from backend.app.models.user import User
from backend.app.models.report import GeneratedReport

__all__ = [
    "Village",
    "VillageDemographics",
    "VillageAmenities",
    "VillageSector",
    "CitizenComplaint",
    "Project",
    "DistrictBudget",
    "PriorityPrediction",
    "Explanation",
    "HotspotCluster",
    "OptimizationResult",
    "OptimizationSelectedProject",
    "ScenarioResult",
    "ScenarioSelectedProject",
    "User",
    "GeneratedReport",
]
