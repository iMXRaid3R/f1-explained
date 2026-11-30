"""Lap-time pace from OpenF1 `laps`: how much a driver's laps slowed over a stint (real tyre
wear, instead of a guess from typical tyre life) and the fastest lap of the race."""

from __future__ import annotations

SAMPLE = 3  # laps averaged at each end of a stint
SLOW_FRACTION = 1.07  # laps over 7% slower than the stint's usual lap are skipped (safety car, traffic)
FADE_S = 0.5  # slowing down by this many seconds a lap over a stint counts as real tyre wear


def format_time(seconds: float) -> str:
    """83.4567 -> '1:23.457'."""
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:06.3f}"


def clean_laps(laps: list[dict], first: int, last: int) -> list[tuple[int, float]]:
    """(lap, seconds) for laps `first`..`last` that show the car's real pace: no lap 1 (standing
    start), no out-lap from the pits, nothing missing, and nothing far slower than usual."""
    times = [
        (lap["lap_number"], float(lap["lap_duration"]))
        for lap in laps
        if first <= lap.get("lap_number", 0) <= last and lap["lap_number"] > 1
        and lap.get("lap_duration") and not lap.get("is_pit_out_lap")
    ]
    if not times:
        return []
    usual = sorted(t for _, t in times)[len(times) // 2]  # the middle (median) lap time
    return sorted((n, t) for n, t in times if t <= usual * SLOW_FRACTION)


def stint_fade(laps: list[dict], first: int, last: int) -> tuple[float, float] | None:
    """(average of the first SAMPLE clean laps, average of the last SAMPLE) for a stint from
    lap `first` to `last`, or None if it's too short to tell. The last lap of a stint is the
    in-lap into the pits, which is slow for other reasons, so it's left out."""
    times = [t for _, t in clean_laps(laps, first, last - 1)]
    if len(times) < 2 * SAMPLE:
        return None
    return sum(times[:SAMPLE]) / SAMPLE, sum(times[-SAMPLE:]) / SAMPLE


def fastest_lap(laps: list[dict]) -> tuple[int, int, float] | None:
    """(driver number, lap, seconds) of the fastest lap in `laps`, or None without lap times."""
    timed = [(float(lap["lap_duration"]), lap["lap_number"], lap["driver_number"]) for lap in laps if lap.get("lap_duration")]
    if not timed:
        return None
    seconds, lap, driver = min(timed)
    return driver, lap, seconds
