"""Work out the gaps to the cars ahead and behind at the start of a lap,
from OpenF1 `intervals` (timestamped gaps) and `laps` (lap start times)."""

from __future__ import annotations

from datetime import datetime

# Ignore readings older than this before the lap started (e.g. from a car that retired).
FRESH_S = 60


def _seconds(value) -> float | None:
    """OpenF1 gaps are numbers, None, or text like '+1 LAP' for lapped cars."""
    if isinstance(value, (int, float)):
        return float(value)
    return None


def lap_start_time(laps: list[dict], driver_number: int, lap: int) -> datetime:
    """Return when `driver_number` started `lap`."""
    for item in laps:
        if item.get("driver_number") == driver_number and item.get("lap_number") == lap and item.get("date_start"):
            return datetime.fromisoformat(item["date_start"])
    raise ValueError(f"No start time for lap {lap}")


def latest_readings(intervals: list[dict], when: datetime) -> dict[int, dict]:
    """Each driver's most recent interval reading in the FRESH_S seconds up to `when`."""
    latest: dict[int, tuple[datetime, dict]] = {}
    for item in intervals:
        number = item.get("driver_number")
        if number is None or not item.get("date"):
            continue  # incomplete row: skip it rather than fail the whole command
        at = datetime.fromisoformat(item["date"])
        age = (when - at).total_seconds()
        if 0 <= age <= FRESH_S:
            if number not in latest or at > latest[number][0]:
                latest[number] = (at, item)
    return {number: item for number, (_, item) in latest.items()}


def gaps_at_lap(
    intervals: list[dict], laps: list[dict], driver_number: int, lap: int
) -> tuple[float | None, float | None]:
    """Return (gap to car ahead, gap to car behind) in seconds when `lap` began.

    None means there was no car close enough to measure (leader, last car, or lapped)."""
    readings = latest_readings(intervals, lap_start_time(laps, driver_number, lap))
    mine = readings.get(driver_number)
    if mine is None:
        raise ValueError(f"No gap data before lap {lap}")

    my_gap = _seconds(mine.get("gap_to_leader"))
    gap_ahead = None if my_gap == 0 else _seconds(mine.get("interval"))  # the leader has no car ahead

    # The car behind is the one with the next-largest gap to the leader;
    # its `interval` is its gap to the car ahead of it, which is us.
    gap_behind = None
    if my_gap is not None:
        behind = [
            r for n, r in readings.items()
            if n != driver_number and (_seconds(r.get("gap_to_leader")) or 0) > my_gap
        ]
        if behind:
            closest = min(behind, key=lambda r: r["gap_to_leader"])
            gap_behind = _seconds(closest.get("interval"))
    return gap_ahead, gap_behind
