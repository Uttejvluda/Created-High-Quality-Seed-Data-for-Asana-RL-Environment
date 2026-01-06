import logging
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from utils.config import load_config
from utils.db import execute_schema
from generators.organizations import generate_organization
from generators.teams import generate_teams
from generators.users import generate_users_and_memberships
from generators.projects import generate_projects_and_sections
from generators.tasks import generate_tasks_and_related


BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "schema.sql"
OUTPUT_DIR = BASE_DIR / "output"
DB_PATH = OUTPUT_DIR / "asana_simulation.sqlite"


def get_engine() -> Engine:
    OUTPUT_DIR.mkdir(exist_ok=True)
    db_url = f"sqlite:///{DB_PATH}"
    engine = create_engine(db_url)
    return engine


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logger = logging.getLogger("asana_sim")

    config = load_config()
    logger.info(
        "Simulation window: %s to %s, total_users=%s, use_llm=%s",
        config.sim_start_date,
        config.sim_end_date,
        config.total_users,
        config.use_llm,
    )

    engine = get_engine()

    # Reset and apply schema
    if DB_PATH.exists():
        logger.info("Removing existing DB at %s", DB_PATH)
        DB_PATH.unlink()
    engine = get_engine()
    execute_schema(engine, SCHEMA_PATH)

    with engine.begin() as conn:
        logger.info("Generating organization")
        org = generate_organization(conn, config)
        logger.info("Generating teams")
        teams = generate_teams(conn, org, config)
        logger.info("Generating users and memberships")
        users, memberships = generate_users_and_memberships(conn, org, teams, config)
        logger.info("Generating projects and sections")
        projects, sections = generate_projects_and_sections(conn, org, teams, users, config)
        logger.info("Generating tasks, subtasks, comments, attachments, and tags")
        stats = generate_tasks_and_related(conn, org, teams, users, projects, sections, config)
        logger.info(
            "Generated %s tasks, %s subtasks, %s comments, %s attachments",
            stats.tasks,
            stats.subtasks,
            stats.comments,
            stats.attachments,
        )

    # Simple summary
    with engine.connect() as conn:
        tables = [
            "organizations",
            "teams",
            "users",
            "team_memberships",
            "projects",
            "sections",
            "tasks",
            "subtasks",
            "comments",
            "custom_fields",
            "custom_field_values",
            "tags",
            "task_tags",
            "attachments",
        ]
        print("Generation complete. Row counts:")
        for t in tables:
            count = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar_one()
            print(f"- {t}: {count}")
        print(f"SQLite DB written to: {DB_PATH}")


if __name__ == "__main__":
    main()



