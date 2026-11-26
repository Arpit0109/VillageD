import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.config import settings

logger = logging.getLogger("uvicorn")

Base = declarative_base()

def get_engine():
    db_url = settings.DATABASE_URL
    # Ensure psycopg2 driver is explicitly used when postgresql:// is provided with psycopg2 installed
    if db_url.startswith("postgresql://") and not db_url.startswith("postgresql+"):
        db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    try:
        # Test connecting to PostgreSQL
        eng = create_engine(db_url, pool_pre_ping=True)
        with eng.connect() as conn:
            pass
        logger.info(f"Connected to Primary PostgreSQL Database: {db_url}")
        return eng
    except Exception as e:
        logger.warning(f"PostgreSQL connection failed ({e}). Falling back to SQLite database at {settings.SQLITE_FALLBACK_URL}.")
        eng = create_engine(
            settings.SQLITE_FALLBACK_URL, 
            connect_args={"check_same_thread": False}
        )
        return eng

engine = get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
