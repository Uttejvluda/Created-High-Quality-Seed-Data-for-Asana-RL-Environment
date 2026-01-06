import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dateutil.parser import isoparse
from dotenv import load_dotenv


@dataclass
class Config:
    sim_start_date: date
    sim_end_date: date
    total_users: int
    use_llm: bool
    openai_api_key: str | None


def _parse_date(value: str, default: date) -> date:
    try:
        return isoparse(value).date()
    except Exception:
        return default


def load_config() -> Config:
    """Load configuration from environment (.env or ProjectTest.env)."""
    # Load default .env if present
    load_dotenv()
    # Also support the user's ProjectTest.env file explicitly
    project_test_env = Path("ProjectTest.env")
    if project_test_env.exists():
        load_dotenv(dotenv_path=project_test_env, override=True)

    # Defaults: 6-month window ending "today"
    today = date.today()
    default_start = date(today.year, max(1, today.month - 6), today.day)

    sim_start = _parse_date(os.getenv("SIM_START_DATE", default_start.isoformat()), default_start)
    sim_end = _parse_date(os.getenv("SIM_END_DATE", today.isoformat()), today)

    total_users = int(os.getenv("TOTAL_USERS", "7500"))
    use_llm = os.getenv("USE_LLM", "false").lower() == "true"
    api_key = os.getenv("OPENAI_API_KEY") if use_llm else None

    return Config(
        sim_start_date=sim_start,
        sim_end_date=sim_end,
        total_users=total_users,
        use_llm=use_llm,
        openai_api_key=api_key,
    )




