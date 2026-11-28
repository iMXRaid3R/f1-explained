"""Turn stints and pit stops into a plain-English race story."""

from __future__ import annotations

from .models import Pit, Stint

STOP_NAMES = {0: "no-stop", 1: "one-stop", 2: "two-stop", 3: "three-stop"}


def tyre_word(compound: str) -> str:
    return compound.lower() if compound != "UNKNOWN" else "unknown"


def explain_race(driver_name: str, stints: list[Stint], pits: list[Pit]) -> list[str]:
    """Return one sentence per race event for a single driver."""
    if not stints:
        raise ValueError(f"No stint data for {driver_name}")
    stints = sorted(stints, key=lambda s: s.number)
    pit_by_lap = {p.lap: p for p in pits}

    lines = [f"{driver_name} started the race on {tyre_word(stints[0].compound)} tyres."]
    for prev, cur in zip(stints, stints[1:]):
        pit = pit_by_lap.get(prev.lap_end) or pit_by_lap.get(cur.lap_start)
        lap = pit.lap if pit else cur.lap_start
        text = f"On lap {lap}, {driver_name} pitted and switched to {tyre_word(cur.compound)} tyres"
        if pit and pit.duration is not None:
            text += f" (about {pit.duration:.1f}s in the pit lane)"
        lap_count = prev.laps
        if lap_count is not None:
            text += f", ending a {lap_count}-lap stint on {tyre_word(prev.compound)}s"
        lines.append(text + ".")

    stops = len(stints) - 1
    label = STOP_NAMES.get(stops, f"{stops}-stop")
    lines.append(f"Overall that was a {label} strategy.")
    return lines
