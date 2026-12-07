"""Reporting periods keyed by the ISO week of their Friday (stable archive names)."""
from datetime import date, timedelta

FIRST_SATURDAY = date(2026, 11, 28)
WEEK = timedelta(days=7)


def containing_monday(day):
    """ISO key of the reporting period containing this input file date."""
    anchor = day + timedelta(days=2) if day >= FIRST_SATURDAY else day
    return anchor - timedelta(days=anchor.weekday())


def window(monday):
    start = monday - timedelta(days=2) if monday >= FIRST_SATURDAY else monday
    year, week, _ = monday.isocalendar()
    return start, start + timedelta(days=6), f"{year}-W{week:02d}"


def resolve(value, today):
    if value in ("last-week", "previous-week"):
        # Before the first Saturday release, use the most recently closed legacy week.
        if today < FIRST_SATURDAY + WEEK:
            key = today - timedelta(days=today.weekday()) - WEEK
        else:
            key = containing_monday(today) - WEEK
    elif value == "this-week":
        key = containing_monday(today)
    elif "-W" in value.upper():
        year, week = value.upper().split("-W")
        key = date.fromisocalendar(int(year), int(week), 1)
    else:
        key = containing_monday(date.fromisoformat(value))
    return window(key)
