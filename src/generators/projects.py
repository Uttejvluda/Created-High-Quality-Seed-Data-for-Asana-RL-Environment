from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from utils.config import Config
from utils.dates import random_datetime_between
from generators.organizations import Organization
from generators.teams import Team
from generators.users import User


@dataclass
class Project:
    project_id: str
    team_id: str
    project_type: str
    workflow_type: str
    created_at: datetime


@dataclass
class Section:
    section_id: str
    project_id: str
    name: str


PROJECT_COUNTS = {
    "engineering": 25,
    "marketing": 20,
    "product": 15,
    "sales": 10,
    "operations": 10,
}


SECTION_TEMPLATES = {
    "sprint": ["Backlog", "To Do", "In Progress", "In Review", "Done"],
    "kanban": ["To Do", "In Progress", "Blocked", "Done"],
    "timeline": ["Planning", "Execution", "Review", "Complete"],
    "list": ["To Do", "In Progress", "Done"],
    "calendar": ["To Do", "In Progress", "Done"],
}


PROJECT_TYPES = [
    ("sprint", 0.30),
    ("kanban", 0.25),
    ("timeline", 0.20),
    ("list", 0.20),
    ("calendar", 0.05),
]


def _sample_project_type() -> str:
    roll = random.random()
    acc = 0.0
    for ptype, prob in PROJECT_TYPES:
        acc += prob
        if roll <= acc:
            return ptype
    return PROJECT_TYPES[-1][0]


def generate_projects_and_sections(
    conn: Connection,
    org: Organization,
    teams: list[Team],
    users: list[User],
    config: Config,
) -> tuple[list[Project], list[Section]]:
    projects: list[Project] = []
    sections: list[Section] = []

    # Map team_id -> list of users
    team_users: dict[str, list[str]] = {}
    for u in users:
        team_users.setdefault(u.team_id, []).append(u.user_id)

    for team in teams:
        desired = PROJECT_COUNTS.get(team.team_type, 10)
        for i in range(desired):
            project_id = uuid.uuid4().hex
            project_type = _sample_project_type()
            workflow_type = team.team_type

            created_at = random_datetime_between(
                datetime.combine(config.sim_start_date, datetime.min.time()),
                datetime.combine(config.sim_end_date - timedelta(days=14), datetime.max.time()),
            )

            # Owner is random user from team
            owner_candidates = team_users.get(team.team_id, [])
            if not owner_candidates:
                continue
            owner_id = random.choice(owner_candidates)

            has_due = random.random() < 0.2
            due_date = None
            if has_due:
                days = random.randint(30, 180)
                due_date = (created_at.date() + timedelta(days=days)).isoformat()

            name = f"{team.name} Project {i + 1}"
            description = f"Project for {team.name} team to manage work for half-year window."
            color = random.choice(
                [
                    "light-pink",
                    "dark-blue",
                    "light-green",
                    "dark-purple",
                    "light-orange",
                    "dark-red",
                ]
            )

            conn.execute(
                text(
                    """
                    INSERT INTO projects (
                        project_id, organization_id, team_id, name, description,
                        project_type, workflow_type, owner_id, created_at,
                        due_date, is_archived, color, privacy_setting
                    ) VALUES (
                        :project_id, :org_id, :team_id, :name, :description,
                        :ptype, :workflow, :owner_id, :created_at,
                        :due_date, 0, :color, 'team'
                    )
                    """
                ),
                {
                    "project_id": project_id,
                    "org_id": org.organization_id,
                    "team_id": team.team_id,
                    "name": name,
                    "description": description,
                    "ptype": project_type,
                    "workflow": workflow_type,
                    "owner_id": owner_id,
                    "created_at": created_at.isoformat(),
                    "due_date": due_date,
                    "color": color,
                },
            )

            proj = Project(
                project_id=project_id,
                team_id=team.team_id,
                project_type=project_type,
                workflow_type=workflow_type,
                created_at=created_at,
            )
            projects.append(proj)

            # Sections
            template = SECTION_TEMPLATES.get(project_type, SECTION_TEMPLATES["list"])
            for pos, name in enumerate(template):
                section_id = uuid.uuid4().hex
                conn.execute(
                    text(
                        """
                        INSERT INTO sections (
                            section_id, project_id, name, position, created_at
                        ) VALUES (:id, :project_id, :name, :position, :created_at)
                        """
                    ),
                    {
                        "id": section_id,
                        "project_id": project_id,
                        "name": name,
                        "position": pos,
                        "created_at": created_at.isoformat(),
                    },
                )
                sections.append(Section(section_id=section_id, project_id=project_id, name=name))

    return projects, sections


