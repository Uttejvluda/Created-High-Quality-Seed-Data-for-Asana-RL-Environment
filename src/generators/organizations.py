from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.engine import Connection

from utils.config import Config


@dataclass
class Organization:
    organization_id: str
    name: str
    domain: str


COMPANY_NAMES = [
    "Stripe",
    "Datadog",
    "Snowflake",
    "Amplitude",
    "Segment",
    "Atlassian",
    "Notion",
    "Linear",
    "Intercom",
    "Okta",
]


def generate_organization(conn: Connection, config: Config) -> Organization:
    organization_id = uuid.uuid4().hex
    name = COMPANY_NAMES[0]
    domain = name.lower().replace(" ", "") + ".com"
    settings = {
        "default_view": "list",
        "color_coding_enabled": True,
        "time_tracking_enabled": True,
        "week_start": "monday",
    }

    conn.execute(
        text(
            """
            INSERT INTO organizations (
                organization_id, name, domain, created_at, is_organization, settings
            ) VALUES (:id, :name, :domain, :created_at, 1, :settings)
            """
        ),
        {
            "id": organization_id,
            "name": name,
            "domain": domain,
            "created_at": config.sim_start_date.isoformat(),
            "settings": json.dumps(settings),
        },
    )

    return Organization(organization_id=organization_id, name=name, domain=domain)


