"""Robust date normalization module."""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Union

from dateutil.parser import parse as dateutil_parse
from dateutil.parser import ParserError

# Regex patterns for relative dates
RELATIVE_PATTERNS = [
    (r"just now", lambda match: timedelta(seconds=0)),
    (r"yesterday", lambda match: timedelta(days=1)),
    (r"today", lambda match: timedelta(days=0)),
    (r"an hour ago", lambda match: timedelta(hours=1)),
    (r"a minute ago", lambda match: timedelta(minutes=1)),
    (r"(\d+)\s*second[s]?\s*ago", lambda match: timedelta(seconds=int(match.group(1)))),
    (r"(\d+)\s*minute[s]?\s*ago", lambda match: timedelta(minutes=int(match.group(1)))),
    (r"(\d+)\s*hour[s]?\s*ago", lambda match: timedelta(hours=int(match.group(1)))),
    (r"(\d+)\s*day[s]?\s*ago", lambda match: timedelta(days=int(match.group(1)))),
    (r"(\d+)\s*week[s]?\s*ago", lambda match: timedelta(weeks=int(match.group(1)))),
    (r"(\d+)\s*month[s]?\s*ago", lambda match: timedelta(days=int(match.group(1)) * 30)),
    (r"(\d+)\s*year[s]?\s*ago", lambda match: timedelta(days=int(match.group(1)) * 365)),
]


def parse_date(date_string: str) -> Optional[datetime]:
    """Parse a date string into a timezone-aware datetime object.

    Handles ISO-8601, RFC-2822, relative dates ('2 hours ago', 'yesterday'),
    and many other common date formats via dateutil.

    Args:
        date_string: The string representation of the date.

    Returns:
        Optional[datetime]: The parsed datetime (timezone-aware, UTC) or None.
    """
    if not date_string:
        return None

    date_string = str(date_string).strip()

    # Handle "now" as a special keyword
    if date_string.lower() == "now":
        return datetime.now(timezone.utc)

    lower = date_string.lower()

    # Try relative dates first
    now = datetime.now(timezone.utc)
    for pattern, td_func in RELATIVE_PATTERNS:
        match = re.search(pattern, lower)
        if match:
            try:
                td = td_func(match)
                return now - td
            except Exception:
                continue

    # Fallback to dateutil parser
    try:
        dt = dateutil_parse(date_string)
        # Ensure timezone awareness
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ParserError, ValueError, TypeError, OverflowError):
        return None


def is_within_hours(date: Union[str, datetime, None], hours: int) -> bool:
    """Check if a date is within the last N hours.

    Accepts both datetime objects and date strings. Strings are parsed
    automatically via parse_date().

    Args:
        date: The datetime or date string to check.
        hours: Number of hours for the freshness window.

    Returns:
        bool: True if the date is within the given hours from now.
    """
    if date is None:
        return False

    # Parse string to datetime if needed
    if isinstance(date, str):
        date = parse_date(date)
        if date is None:
            return False

    now = datetime.now(timezone.utc)

    # Ensure date is timezone aware for comparison
    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)

    time_diff = now - date
    return timedelta(0) <= time_diff <= timedelta(hours=hours)


def normalize_to_iso(date_string: str) -> str:
    """Parse a date string and return it in ISO-8601 format.

    Returns empty string instead of None for safe use in models.

    Args:
        date_string: The date string to parse.

    Returns:
        str: The ISO-8601 string or empty string if unparseable.
    """
    if not date_string:
        return ""
    dt = parse_date(date_string)
    if dt:
        return dt.isoformat()
    return ""
