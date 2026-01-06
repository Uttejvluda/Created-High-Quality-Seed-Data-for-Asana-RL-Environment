from __future__ import annotations

import random
from dataclasses import dataclass

from faker import Faker


fake = Faker()


@dataclass
class NameSample:
    first_name: str
    last_name: str


def sample_name() -> NameSample:
    """Simplified: use Faker to approximate census-based name distribution."""
    # Faker internally uses realistic name distributions; this keeps it lightweight.
    full = fake.name()
    parts = full.split()
    if len(parts) >= 2:
        first, last = parts[0], parts[-1]
    else:
        first, last = full, fake.last_name()
    return NameSample(first_name=first, last_name=last)


def generate_email(first_name: str, last_name: str, domain: str) -> str:
    first = first_name.lower().replace(" ", "")
    last = last_name.lower().replace(" ", "")
    pattern_roll = random.random()

    if pattern_roll < 0.7:
        local = f"{first}.{last}"
    elif pattern_roll < 0.9:
        local = f"{first[0]}{last}"
    else:
        local = f"{first}{last[0]}"

    return f"{local}@{domain}"


