import pytest

from f1explained.gaps import gaps_at_lap


@pytest.fixture
def intervals(fetch):
    return fetch("intervals", session_key=1001)


@pytest.fixture
def laps(fetch):
    return fetch("laps", session_key=1001)


def test_gap_to_car_ahead_uses_latest_reading_before_lap(intervals, laps):
    # Readings of 1.9s then 1.6s before lap 14 started; the 2.4s one comes after.
    assert gaps_at_lap(intervals, laps, 4, 14) == (1.6, None)


def test_leader_has_gap_behind_only(intervals, laps):
    assert gaps_at_lap(intervals, laps, 4, 35) == (None, 1.2)


def test_lapped_car_gap_is_none():
    laps = [{"driver_number": 4, "lap_number": 10, "date_start": "2024-09-01T13:00:00+00:00"}]
    intervals = [{"date": "2024-09-01T12:59:55+00:00", "driver_number": 4, "gap_to_leader": "+1 LAP", "interval": "+1 LAP"}]
    assert gaps_at_lap(intervals, laps, 4, 10) == (None, None)


def test_stale_readings_are_ignored():
    laps = [{"driver_number": 4, "lap_number": 10, "date_start": "2024-09-01T13:00:00+00:00"}]
    intervals = [{"date": "2024-09-01T12:50:00+00:00", "driver_number": 4, "gap_to_leader": 1.0, "interval": 1.0}]
    with pytest.raises(ValueError, match="No gap data"):
        gaps_at_lap(intervals, laps, 4, 10)


def test_incomplete_interval_rows_are_skipped(intervals, laps):
    broken = [{"driver_number": 4, "gap_to_leader": 9.9}, {"date": "2024-09-01T13:23:55+00:00", "interval": 9.9}]
    assert gaps_at_lap(intervals + broken, laps, 4, 14) == (1.6, None)


def test_missing_lap_start_raises(intervals, laps):
    with pytest.raises(ValueError, match="No start time for lap 99"):
        gaps_at_lap(intervals, laps, 4, 99)
