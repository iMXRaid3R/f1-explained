"""Where a driver was in the running order (grid slot, places gained or lost, best position),
from OpenF1 `position` and `laps` for that one driver.

OpenF1 sends a `position` row each time a driver's place changes, starting with the grid order
shortly before the race begins. `laps` gives the time each lap started, so a reading can be
turned into "after lap N"."""

from __future__ import annotations

from datetime import datetime, timedelta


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
    """(best position at the end of a lap, first lap it happened), or None without the data.

    Only end-of-lap positions count: mid-lap readings can be briefly jumbled, e.g. while
    other cars are in the pit lane."""
    best = None
    for lap in sorted(_lap_starts(laps)):
        pos = position_after_lap(positions, laps, lap)
        if pos is not None and (best is None or pos < best[0]):
            best = (pos, lap)
    return best


def lap_at(laps: list[dict], when: datetime) -> int | None:
    """Which of this driver's laps was under way at `when` (the latest lap started by then)."""
    started = [number for number, start in _lap_starts(laps).items() if start <= when]
    return max(started) if started else None


PIT_MARGIN_S = 10  # seconds either side of a pit-lane visit when place swaps are left out
MAX_PIT_LANE_S = 60  # a red-flag "stop" can last 20+ minutes; only its first minute counts as a visit


def _in_pit_lane(pits: list, driver_number: int, when: datetime) -> bool:
    """Was this driver in or around the pit lane at `when`? A pit stop is taken to cover its
    pit-lane time either side of OpenF1's recorded time (which can be nearer the exit than
    the entry), plus PIT_MARGIN_S, so a car rejoining isn't counted as passing or being passed."""
    for pit in pits:
        if pit.driver_number != driver_number or not pit.date:
            continue
        spread = timedelta(seconds=min(pit.duration or 30, MAX_PIT_LANE_S) + PIT_MARGIN_S)
        if abs(when - datetime.fromisoformat(pit.date)) <= spread:
            return True
    return False


def overtakes_by(overtakes: list[dict], driver_number: int, pits: list | None = None) -> tuple[list[dict], list[dict]]:
    """(passes this driver made, times this driver was passed) on track, in time order.

    OpenF1 `overtakes` also counts places swapped while a car is in the pit lane, so with
    every driver's `pits` those are left out."""
    pits = pits or []

    def on_track(o: dict) -> bool:
        if not o.get("date"):
            return True
        when = datetime.fromisoformat(o["date"])
        cars = (o.get("overtaking_driver_number"), o.get("overtaken_driver_number"))
        return not any(_in_pit_lane(pits, car, when) for car in cars)

    ordered = sorted((o for o in overtakes if on_track(o)), key=lambda o: o.get("date") or "")
    made = [o for o in ordered if o.get("overtaking_driver_number") == driver_number]
    suffered = [o for o in ordered if o.get("overtaken_driver_number") == driver_number]
    return made, suffered
