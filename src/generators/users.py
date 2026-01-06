from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from utils.config import Config
from utils.dates import random_date_between
from scrapers.names import sample_name, generate_email
from generators.organizations import Organization
from generators.teams import Team


@dataclass
class User:
    user_id: str
    team_id: str
    department: str


@dataclass
class Membership:
    membership_id: str
    team_id: str
    user_id: str


TEAM_DISTRIBUTION = {
    "engineering": 0.35,
    "sales": 0.25,
    "marketing": 0.15,
    "operations": 0.15,
    "product": 0.10,
}


JOB_TITLES = {
    "engineering": [
        "Software Engineer",
        "Senior Software Engineer",
        "Staff Software Engineer",
        "Engineering Manager",
        "Site Reliability Engineer",
    ],
    "product": [
        "Product Manager",
        "Senior Product Manager",
        "Director of Product",
    ],
    "marketing": [
        "Marketing Manager",
        "Content Marketing Manager",
        "Growth Marketer",
    ],
    "sales": [
        "Account Executive",
        "Sales Development Representative",
        "Sales Manager",
    ],
    "operations": [
        "Operations Analyst",
        "Finance Analyst",
        "People Operations Specialist",
    ],
}


def _users_per_team(total_users: int, teams: list[Team]) -> dict[str, int]:
    counts: dict[str, int] = {}
    remaining = total_users
    for i, team in enumerate(teams):
        share = TEAM_DISTRIBUTION.get(team.team_type, 0.1)
        if i == len(teams) - 1:
            count = remaining
        else:
            count = max(1, int(total_users * share))
            remaining -= count
        counts[team.team_id] = count
    return counts


def generate_users_and_memberships(
    conn: Connection,
    org: Organization,
    teams: list[Team],
    config: Config,
) -> tuple[list[User], list[Membership]]:
    users: list[User] = []
    memberships: list[Membership] = []

    per_team = _users_per_team(config.total_users, teams)
    used_emails: set[str] = set()

    for team in teams:
        team_users = []
        n_users = per_team[team.team_id]
        for _ in range(n_users):
            name_sample = sample_name()
            # Ensure email uniqueness across the whole org
            base_email = generate_email(name_sample.first_name, name_sample.last_name, org.domain)
            email = base_email
            suffix = 1
            while email in used_emails:
                local, domain = email.split("@", 1)
                # strip previous numeric suffix if present
                if "_" in local:
                    local = local.split("_", 1)[0]
                email = f"{local}_{suffix}@{domain}"
                suffix += 1
            used_emails.add(email)

            user_id = uuid.uuid4().hex

            join_date = random_date_between(config.sim_start_date, config.sim_end_date - timedelta(days=30))
            role_roll = random.random()
            if role_roll < 0.05:
                role = "admin"
            elif role_roll < 0.07:
                role = "guest"
            else:
                role = "member"

            is_active = 0 if random.random() < 0.02 else 1
            job_titles = JOB_TITLES.get(team.team_type, ["Individual Contributor"])
            job_title = random.choice(job_titles)

            conn.execute(
                text(
                    """
                    INSERT INTO users (
                        user_id, organization_id, email, name, role, job_title,
                        department, created_at, is_active, photo_url
                    ) VALUES (
                        :user_id, :org_id, :email, :name, :role, :job_title,
                        :department, :created_at, :is_active, :photo_url
                    )
                    """
                ),
                {
                    "user_id": user_id,
                    "org_id": org.organization_id,
                    "email": email,
                    "name": f"{name_sample.first_name} {name_sample.last_name}",
                    "role": role,
                    "job_title": job_title,
                    "department": team.name,
                    "created_at": datetime.combine(join_date, datetime.min.time()).isoformat(),
                    "is_active": is_active,
                    "photo_url": f"https://i.pravatar.cc/150?u={email}",
                },
            )

            users.append(User(user_id=user_id, team_id=team.team_id, department=team.name))
            team_users.append(user_id)

        # Memberships and team leads
        for user_id in team_users:
            membership_id = uuid.uuid4().hex
            conn.execute(
                text(
                    """
                    INSERT INTO team_memberships (
                        membership_id, team_id, user_id, joined_at, is_team_lead
                    ) VALUES (:id, :team_id, :user_id, :joined_at, :is_lead)
                    """
                ),
                {
                    "id": membership_id,
                    "team_id": team.team_id,
                    "user_id": user_id,
                    "joined_at": config.sim_start_date.isoformat(),
                    "is_lead": 0,
                },
            )
            memberships.append(Membership(membership_id=membership_id, team_id=team.team_id, user_id=user_id))

        # Mark a small fraction as team leads
        n_leads = max(1, int(len(team_users) * 0.05))
        lead_ids = random.sample(team_users, k=n_leads)
        for uid in lead_ids:
            conn.execute(
                text(
                    """
                    UPDATE team_memberships
                    SET is_team_lead = 1
                    WHERE team_id = :team_id AND user_id = :user_id
                    """
                ),
                {"team_id": team.team_id, "user_id": uid},
            )

    return users, memberships


