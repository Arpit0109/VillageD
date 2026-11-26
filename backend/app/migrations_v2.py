"""
Database migration script:
1. Adds missing columns to `projects` table (priority, expected_impact, duration_months, is_eligible, dependencies)
2. Adds missing columns to `optimization_results` (remaining_budget, rejected_projects_json, execution_time_ms)
3. Creates `optimization_selected_projects` table
4. Creates `scenario_selected_projects` table
5. Backfills existing projects with sensible defaults
"""

from sqlalchemy import inspect, text
from backend.app.database import engine, Base
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("migration")

def run_migration():
    insp = inspect(engine)
    existing_tables = insp.get_table_names()
    logger.info(f"Existing tables: {existing_tables}")

    with engine.begin() as conn:
        # 1. Update projects table
        if "projects" in existing_tables:
            proj_cols = [c["name"] for c in insp.get_columns("projects")]
            logger.info(f"Existing columns in projects: {proj_cols}")

            if "priority" not in proj_cols:
                logger.info("Adding 'priority' column to projects...")
                conn.execute(text("ALTER TABLE projects ADD COLUMN priority INTEGER DEFAULT 3;"))
            
            if "expected_impact" not in proj_cols:
                logger.info("Adding 'expected_impact' column to projects...")
                conn.execute(text("ALTER TABLE projects ADD COLUMN expected_impact FLOAT DEFAULT 75.0;"))
                
            if "duration_months" not in proj_cols:
                logger.info("Adding 'duration_months' column to projects...")
                conn.execute(text("ALTER TABLE projects ADD COLUMN duration_months INTEGER DEFAULT 6;"))

            if "is_eligible" not in proj_cols:
                logger.info("Adding 'is_eligible' column to projects...")
                conn.execute(text("ALTER TABLE projects ADD COLUMN is_eligible BOOLEAN DEFAULT 1;"))

            if "dependencies" not in proj_cols:
                logger.info("Adding 'dependencies' column to projects...")
                conn.execute(text("ALTER TABLE projects ADD COLUMN dependencies TEXT DEFAULT '[]';"))

            # Backfill existing projects with valid priority (1-5) and expected_impact
            conn.execute(text("""
                UPDATE projects 
                SET priority = CASE 
                    WHEN priority_score >= 80 THEN 5
                    WHEN priority_score >= 60 THEN 4
                    WHEN priority_score >= 40 THEN 3
                    WHEN priority_score >= 20 THEN 2
                    ELSE 1
                END
                WHERE priority IS NULL OR priority = 0;
            """))

            conn.execute(text("""
                UPDATE projects 
                SET expected_impact = priority_score 
                WHERE expected_impact IS NULL OR expected_impact = 0;
            """))

            conn.execute(text("""
                UPDATE projects 
                SET is_eligible = 1 
                WHERE is_eligible IS NULL;
            """))

            conn.execute(text("""
                UPDATE projects 
                SET dependencies = '[]' 
                WHERE dependencies IS NULL;
            """))

        # 2. Update optimization_results table
        if "optimization_results" in existing_tables:
            opt_cols = [c["name"] for c in insp.get_columns("optimization_results")]
            logger.info(f"Existing columns in optimization_results: {opt_cols}")

            if "remaining_budget" not in opt_cols:
                logger.info("Adding 'remaining_budget' to optimization_results...")
                conn.execute(text("ALTER TABLE optimization_results ADD COLUMN remaining_budget FLOAT DEFAULT 0.0;"))

            if "rejected_projects_json" not in opt_cols:
                logger.info("Adding 'rejected_projects_json' to optimization_results...")
                conn.execute(text("ALTER TABLE optimization_results ADD COLUMN rejected_projects_json TEXT DEFAULT '[]';"))

            if "execution_time_ms" not in opt_cols:
                logger.info("Adding 'execution_time_ms' to optimization_results...")
                conn.execute(text("ALTER TABLE optimization_results ADD COLUMN execution_time_ms FLOAT DEFAULT 0.0;"))

        # 3. Create optimization_selected_projects table if not exists
        if "optimization_selected_projects" not in existing_tables:
            logger.info("Creating 'optimization_selected_projects' table...")
            conn.execute(text("""
                CREATE TABLE optimization_selected_projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    optimization_result_id INTEGER NOT NULL,
                    project_id INTEGER NOT NULL,
                    allocated_cost FLOAT NOT NULL,
                    benefit_score FLOAT NOT NULL,
                    selection_rank INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (optimization_result_id) REFERENCES optimization_results(id) ON DELETE CASCADE,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
            """))

        # 4. Create scenario_selected_projects table if not exists
        if "scenario_selected_projects" not in existing_tables:
            logger.info("Creating 'scenario_selected_projects' table...")
            conn.execute(text("""
                CREATE TABLE scenario_selected_projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scenario_result_id INTEGER NOT NULL,
                    project_id INTEGER NOT NULL,
                    allocated_cost FLOAT NOT NULL,
                    benefit_score FLOAT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (scenario_result_id) REFERENCES scenario_results(id) ON DELETE CASCADE,
                    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
            """))

        # 5. Update scenario_results columns
        if "scenario_results" in existing_tables:
            scen_cols = [c["name"] for c in insp.get_columns("scenario_results")]
            logger.info(f"Existing columns in scenario_results: {scen_cols}")

            for col, ctype, default in [
                ("total_cost", "FLOAT", "0.0"),
                ("remaining_budget", "FLOAT", "0.0"),
                ("estimated_beneficiaries", "INTEGER", "0"),
                ("objective_value", "FLOAT", "0.0"),
                ("selected_projects_count", "INTEGER", "0"),
                ("status", "VARCHAR(30)", "'OPTIMAL'")
            ]:
                if col not in scen_cols:
                    logger.info(f"Adding '{col}' column to scenario_results...")
                    conn.execute(text(f"ALTER TABLE scenario_results ADD COLUMN {col} {ctype} DEFAULT {default};"))

    logger.info("Migration completed successfully!")

if __name__ == "__main__":
    run_migration()
