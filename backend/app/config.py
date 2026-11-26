import os
from typing import Optional

try:
    from pydantic_settings import BaseSettings
    class BaseConfig(BaseSettings):
        pass
except ImportError:
    from pydantic import BaseModel
    class BaseConfig(BaseModel):
        pass

class Settings(BaseConfig):
    PROJECT_NAME: str = "Explainable AI-Based Village Development Planning & Budget Optimization Simulator"
    PROJECT_SCOPE: str = "Rural Villages of Nagpur District, Maharashtra, India"
    API_V1_PREFIX: str = "/api"
    
    # Database configuration (PostgreSQL with SQLite fallback)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:postgres@localhost:5432/nagpur_village_db"
    )
    SQLITE_FALLBACK_URL: str = "sqlite:///./nagpur_villages.db"
    
    # District Constraints
    TARGET_DISTRICT: str = "Nagpur"
    TARGET_STATE: str = "Maharashtra"
    RURAL_ONLY: bool = True
    
    # ML Model Paths
    MODELS_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ml_models")
    XGBOOST_MODEL_PATH: str = os.path.join(MODELS_DIR, "xgboost_priority.joblib")
    DISTILBERT_MODEL_DIR: str = os.path.join(MODELS_DIR, "distilbert_complaints")
    SHAP_EXPLAINER_PATH: str = os.path.join(MODELS_DIR, "shap_explainer.joblib")

settings = Settings()
