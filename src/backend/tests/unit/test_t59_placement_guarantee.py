"""T59: Unit tests for Placement guarantee countdown and alert boundaries."""

from datetime import date

import pytest

from app.services.recruitment import GUARANTEE_EXPIRING_DAYS, compute_guarantee_alert


@pytest.mark.parametrize(
    ("status", "guarantee_until", "expected_days", "expected_alert"),
    [
        ("active", None, None, None),
        ("active", date(2026, 12, 13), 0, "expiring"),
        ("active", date(2026, 12, 27), GUARANTEE_EXPIRING_DAYS, "expiring"),
        ("active", date(2026, 12, 28), GUARANTEE_EXPIRING_DAYS + 1, None),
        ("active", date(2026, 12, 12), -1, "expired"),
        ("active", date(2026, 12, 1), -12, "expired"),
        ("completed", date(2026, 12, 12), -1, None),
        ("completed", date(2026, 12, 15), 2, None),
        ("left_in_guarantee", date(2026, 12, 15), 2, None),
        ("left_in_guarantee", date(2026, 12, 1), -12, None),
    ],
)
def test_compute_guarantee_alert_boundaries(status, guarantee_until, expected_days, expected_alert):
    today = date(2026, 12, 13)
    days_left, alert = compute_guarantee_alert(status, guarantee_until, today)
    assert days_left == expected_days
    assert alert == expected_alert
