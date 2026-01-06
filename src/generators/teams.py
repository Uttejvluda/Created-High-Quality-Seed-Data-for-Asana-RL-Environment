from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.engine import Connection

from utils.config import Config
from generators.organizations import Organization


@dataclass
class Team:
    team_id: str
    name: str
    team_type: str


TEAM_DEFS = [
    ("Engineering", "engineering"),
    ("Product", "product"),
    ("Marketing", "marketing"),
    ("Sales", "sales"),
    ("Operations", "operations"),
]


def generate_teams(conn: Connection, org: Organization, config: Config) -> list[Team]:
    teams: list[Team] = []
    for name, team_type in TEAM_DEFS:
        team_id = uuid.uuid4().hex
        conn.execute(
            text(
                """
                INSERT INTO teams (
                    team_id, organization_id, name, description, team_type, created_at
                ) VALUES (:id, :org_id, :name, :description, :team_type, :created_at)
                """
            ),
            {
                "id": team_id,
                "org_id": org.organization_id,
                "name": name,
                "description": f"{name} team responsible for core {team_type} work.",
                "team_type": team_type,
                "created_at": config.sim_start_date.isoformat(),
            },
        )
        teams.append(Team(team_id=team_id, name=name, team_type=team_type))
    return teams


