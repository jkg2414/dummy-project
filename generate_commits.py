#!/usr/bin/env python3
"""Generate backdated git commits to populate GitHub contribution graph."""

import calendar
import random
import subprocess
from datetime import datetime, timedelta

random.seed(42)

START_DATE = datetime(2017, 8, 1)
PHASE2_START = datetime(2025, 5, 1)
END_DATE = datetime(2026, 2, 17)

SUMMER_MONTHS = {6, 7, 8}  # June, July, August

# Commit count weights for color variation
# 1 = light green, 2-3 = medium, 4-5 = dark
PHASE1_WEIGHTS = {1: 35, 2: 30, 3: 20, 4: 10, 5: 5}
PHASE2_WEIGHTS = {1: 10, 2: 15, 3: 25, 4: 25, 5: 15, 6: 5, 7: 3, 8: 2}


def weighted_choice(weights: dict) -> int:
    items = list(weights.keys())
    w = list(weights.values())
    return random.choices(items, weights=w, k=1)[0]


def make_commit(date: datetime, index: int, commit_num: int):
    """Create a single backdated commit."""
    hour = random.randint(9, 23)
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    dt = date.replace(hour=hour, minute=minute, second=second)
    date_str = dt.strftime("%Y-%m-%dT%H:%M:%S")

    with open("contributions.txt", "a") as f:
        f.write(f"Contribution {index} on {date_str}\n")

    for attempt in range(3):
        try:
            subprocess.run(["git", "add", "contributions.txt"], check=True,
                           capture_output=True)
            subprocess.run(
                ["git", "commit", "-m", f"Update contributions [{commit_num}]"],
                check=True, capture_output=True,
                env={
                    **__import__("os").environ,
                    "GIT_AUTHOR_DATE": date_str,
                    "GIT_COMMITTER_DATE": date_str,
                },
            )
            break
        except subprocess.CalledProcessError:
            import time
            time.sleep(0.1)
            # Remove stale lock if present
            import os
            lock = os.path.join(".git", "index.lock")
            if os.path.exists(lock):
                os.remove(lock)


def get_days_in_month(year: int, month: int):
    """Return all days in a given month as datetime objects."""
    num_days = calendar.monthrange(year, month)[1]
    return [datetime(year, month, d) for d in range(1, num_days + 1)]


def get_phase1_days():
    """Aug 2017 - April 2025: 5 days/month, 90% weekends, sparser in summer."""
    days = []
    current_year = START_DATE.year
    current_month = START_DATE.month

    while datetime(current_year, current_month, 1) < PHASE2_START:
        month_days = get_days_in_month(current_year, current_month)
        # Clip to valid range
        month_days = [d for d in month_days if START_DATE <= d < PHASE2_START]
        if not month_days:
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
            continue

        # ~30% chance of skipping the entire month (more empty months)
        if random.random() < 0.30:
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
            continue

        weekends = [d for d in month_days if d.weekday() >= 5]
        weekdays = [d for d in month_days if d.weekday() < 5]

        # Summer months: 2 days instead of 5
        target = 2 if current_month in SUMMER_MONTHS else 5
        # 90% weekend, 10% weekday
        n_weekend = round(target * 0.9)
        n_weekday = target - n_weekend

        chosen = []
        if weekends:
            chosen += random.sample(weekends, min(n_weekend, len(weekends)))
        if weekdays and n_weekday > 0:
            chosen += random.sample(weekdays, min(n_weekday, len(weekdays)))

        days.extend(sorted(chosen))

        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1

    return days


def get_phase2_days():
    """May 2025 - Feb 17 2026: 20 days/month randomly distributed."""
    days = []
    current_year = PHASE2_START.year
    current_month = PHASE2_START.month

    while datetime(current_year, current_month, 1) <= END_DATE:
        month_days = get_days_in_month(current_year, current_month)
        # Clip to valid range
        month_days = [d for d in month_days if PHASE2_START <= d <= END_DATE]
        if not month_days:
            current_month += 1
            if current_month > 12:
                current_month = 1
                current_year += 1
            continue

        target = min(10, len(month_days))
        chosen = random.sample(month_days, target)
        days.extend(sorted(chosen))

        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1

    return days


def main():
    phase1 = get_phase1_days()
    phase2 = get_phase2_days()

    print(f"Phase 1 active days: {len(phase1)}")
    print(f"Phase 2 active days: {len(phase2)}")

    commit_num = 0
    idx = 0

    all_days = [(d, 1) for d in phase1] + [(d, 2) for d in phase2]
    all_days.sort(key=lambda x: x[0])

    for day, phase in all_days:
        weights = PHASE1_WEIGHTS if phase == 1 else PHASE2_WEIGHTS
        n = weighted_choice(weights)
        for _ in range(n):
            idx += 1
            commit_num += 1
            make_commit(day, idx, commit_num)

        if commit_num % 100 == 0 or commit_num < 5:
            print(f"  {commit_num} commits done... (current date: {day.date()})")

    print(f"\nDone! Total commits created: {commit_num}")


if __name__ == "__main__":
    main()
