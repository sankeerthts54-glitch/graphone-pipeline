"""Tests for date parser module."""

import pytest
from datetime import datetime, timezone, timedelta
from src.utils.date_parser import parse_date, is_within_hours, normalize_to_iso


def test_iso_8601_format():
    dt = parse_date("2026-08-27T19:02:09Z")
    assert dt is not None
    assert dt.year == 2026
    assert dt.month == 8
    assert dt.day == 27


def test_relative_dates():
    dt = parse_date("2 hours ago")
    assert dt is not None
    now = datetime.now(timezone.utc)
    diff = now - dt
    assert 1.9 * 3600 <= diff.total_seconds() <= 2.1 * 3600

    dt2 = parse_date("yesterday")
    assert dt2 is not None
    diff2 = now - dt2
    assert 23 * 3600 <= diff2.total_seconds() <= 25 * 3600

    dt3 = parse_date("just now")
    assert dt3 is not None
    diff3 = now - dt3
    assert diff3.total_seconds() < 5

    dt4 = parse_date("5 minutes ago")
    assert dt4 is not None


def test_various_date_formats():
    dt1 = parse_date("Aug 27, 2026")
    assert dt1 is not None
    assert dt1.month == 8

    dt2 = parse_date("27/08/2026")
    assert dt2 is not None

    dt3 = parse_date("2026-08-27")
    assert dt3 is not None
    assert dt3.year == 2026


def test_is_within_hours_with_datetime():
    """Test is_within_hours with a datetime object."""
    now = datetime.now(timezone.utc)
    one_hour_ago = now - timedelta(hours=1)
    assert is_within_hours(one_hour_ago, 24) is True

    twenty_five_hours_ago = now - timedelta(hours=25)
    assert is_within_hours(twenty_five_hours_ago, 24) is False


def test_is_within_hours_with_string():
    """Test is_within_hours with a date string (real use case in scrapers)."""
    now = datetime.now(timezone.utc)
    one_hour_ago_str = (now - timedelta(hours=1)).isoformat()
    assert is_within_hours(one_hour_ago_str, 24) is True

    old_str = (now - timedelta(hours=25)).isoformat()
    assert is_within_hours(old_str, 24) is False


def test_is_within_hours_with_none():
    """None should return False, not crash."""
    assert is_within_hours(None, 24) is False


def test_normalize_to_iso():
    result = normalize_to_iso("Aug 27, 2026")
    assert result != ""
    assert "2026" in result

    # Empty input returns empty string, not None
    assert normalize_to_iso("") == ""
    assert normalize_to_iso("not a date at all xyz") == ""


def test_now_keyword():
    dt = parse_date("now")
    assert dt is not None
    diff = (datetime.now(timezone.utc) - dt).total_seconds()
    assert diff < 5


def test_edge_cases():
    assert parse_date("") is None
    assert parse_date(None) is None
    assert parse_date("garbage_string_xyz") is None
