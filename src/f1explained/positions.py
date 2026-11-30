"""Where a driver was in the running order (grid slot, places gained or lost, best position),
from OpenF1 `position` and `laps` for that one driver.

OpenF1 sends a `position` row each time a driver's place changes, starting with the grid order
shortly before the race begins. `laps` gives the time each lap started, so a reading can be
turned into "after lap N"."""

from __future__ import annotations

from datetime import datetime


def ordinal(n: int) -> str:
    """1 -> '1st', 2 -> '2nd', 11 -> '11th', 22 -> '22nd'."""
    if 10 <= n % 100 <= 20:  # 11th, 12th, 13th are exceptions to the last-digit rule
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def places(before: int, after: int) -> str:
    """'up 5 places', 'down 1 place' or 'no change', going from `before` to `after`."""
    moved = before - after  # a smaller number is a better position
    if moved == 0:
        return "no change"
    count = abs(moved)
    return f"{'up' if moved > 0 else 'down'} {count} place{'' if count == 1 else 's'}"


def _readings(positions: list[dict]) -> list[tuple[datetime, int]]:
    """(time, position) pairs in time order, skipping incomplete rows."""
    rows = [(datetime.fromisoformat(p["date"]), int(p["position"])) for p in positions if p.get("date") and p.get("position")]
    return sorted(rows)


def _lap_starts(laps: list[dict]) -> dict[int, datetime]:
    return {lap["lap_number"]: datetime.fromisoformat(lap["date_start"]) for lap in laps if lap.get("lap_number") and lap.get("date_start")}


def grid_position(positions: list[dict]) -> int | None:
    """The first position OpenF1 recorded, which is the starting grid order."""
    readings = _readings(positions)
    return readings[0][1] if readings else None


def position_at(positions: list[dict], when: datetime) -> int | None:
    """The driver's position at `when`: their latest reading at or before then."""
    earlier = [pos for at, pos in _readings(positions) if at <= when]
    return earlier[-1] if earlier else None


def position_after_lap(positions: list[dict], laps: list[dict], lap: int) -> int | None:
    """Position as lap `lap` + 1 began, i.e. at the end of lap `lap`. None if that lap isn't in `laps`."""
    start = _lap_starts(laps).get(lap + 1)
    return position_at(positions, start) if start else None


def best_position(positions: list[dict], laps: list[dict]) -> tuple[int, int] | None:
    """(best position, lap it was first reached) during the race, or None without the data."""
    starts = sorted(_lap_starts(laps).items(), key=lambda item: item[1])
    if not starts:
        return None
    best = None
    for at, pos in _readings(positions):
        if at < starts[0][1]:
            continue  # the grid order, before lap 1 started
        lap = max(number for number, start in starts if start <= at)
        if best is None or pos < best[0]:
            best = (pos, lap)
    return best
