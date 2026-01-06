from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta


def random_datetime_between(start: datetime, end: datetime) -> datetime:
    delta = end - start
    seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=seconds)


def random_workday_datetime(start_date: date, end_date: date) -> datetime:
    """Sample a datetime between two dates with workday and weekday skew."""
    # Choose a day with Mon–Wed bias
    while True:
        day = random_date_between(start_date, end_date)
        if day.weekday() < 5:
            # Weight: Mon–Wed more likely by re-roll on Thu/Fri sometimes
            if day.weekday() >= 3 and random.random() < 0.3:
                continue
        break
    # Work hours 9–18
    hour = random.randint(9, 18)
    minute = random.randint(0, 59)
    return datetime.combine(day, time(hour=hour, minute=minute))


def random_date_between(start: date, end: date) -> date:
    delta = (end - start).days
    if delta <= 0:
        return start
    offset = random.randint(0, delta)
    return start + timedelta(days=offset)


def random_due_date(created_at: datetime, sim_end: date) -> date | None:
    """Generate due date with realistic distribution, possibly overdue."""
    roll = random.random()
    created_date = created_at.date()

    if roll < 0.10:
        # No due date
        return None
    elif roll < 0.35:
        # Within 1 week
        days = random.randint(1, 7)
    elif roll < 0.75:
        # Within 1 month
        days = random.randint(8, 30)
    elif roll < 0.95:
        # 1–3 months
        days = random.randint(31, 90)
    else:
        # Overdue (before sim_end)
        days = random.randint(-14, 0)

    due = created_date + timedelta(days=days)
    # Avoid weekends ~85% of the time
    if due.weekday() >= 5 and random.random() < 0.85:
        # move to next Monday
        shift = (7 - due.weekday()) % 7
        if shift == 0:
            shift = 1
        due += timedelta(days=shift)
    if due > sim_end:
        due = sim_end
    return due


def lognormal_days(mean_days: float = 7.0, sigma: float = 0.75) -> int:
    """Sample a positive number of days from a log-normal-like distribution."""
    # approximate with stdlib's lognormvariate; convert to days scale
    value = random.lognormvariate(mu=mean_days ** 0.5, sigma=sigma)
    return max(1, int(round(value)))


