"""Explain *why* a driver pitted on a given lap."""

from __future__ import annotations

from .models import Stint

# Rough typical life in laps per compound. These are teaching heuristics,
# not real team models - real life varies by track, temperature and fuel.
TYPICAL_LIFE = {"SOFT": 18, "MEDIUM": 28, "HARD": 38, "INTERMEDIATE": 30, "WET": 30}
WORN_FRACTION = 0.75
UNDERCUT_GAP_S = 2.5
DEFEND_GAP_S = 2.0


def find_pit_transition(stints: list[Stint], lap: int) -> tuple[Stint, Stint]:
    """Return (stint before, stint after) for the stop within 1 lap of `lap`."""
    ordered = sorted(stints, key=lambda s: s.number)
    for prev, cur in zip(ordered, ordered[1:]):
        if prev.lap_end is not None and abs(prev.lap_end - lap) <= 1:
            return prev, cur
    raise ValueError(f"No pit stop found near lap {lap}")


def why_pit(
    driver_name: str,
    stints: list[Stint],
    lap: int,
    gap_ahead: float | None = None,
    gap_behind: float | None = None,
) -> list[str]:
    """Return plain-English reasons for the pit stop near `lap`."""
    prev, cur = find_pit_transition(stints, lap)
    tyre_age = prev.tyre_age_at_start + (prev.laps or 0)
    life = TYPICAL_LIFE.get(prev.compound)

    reasons = [
        f"{driver_name} came in from {prev.compound.lower()} tyres that were {tyre_age} laps old "
        f"and fitted fresh {cur.compound.lower()}s."
    ]

    if life and tyre_age >= WORN_FRACTION * life:
        reasons.append(
            f"Tyre wear: {prev.compound.lower()}s usually last about {life} laps, "
            f"so at {tyre_age} laps the grip was fading and lap times would have started to drop."
        )
    elif life:
        reasons.append(
            f"The tyres were not close to worn out ({tyre_age} of roughly {life} laps), "
            "so this stop was a strategic choice, not forced by wear."
        )

    if gap_ahead is not None and gap_ahead <= UNDERCUT_GAP_S:
        reasons.append(
            f"Undercut: the car ahead was only {gap_ahead:.1f}s away. Stopping first lets fresh tyres "
            "set quicker laps, so the driver can jump ahead when the rival makes their own stop."
        )
    if gap_behind is not None and gap_behind <= DEFEND_GAP_S:
        reasons.append(
            f"Defence: the car behind was {gap_behind:.1f}s back. Pitting covers the risk "
            "of being undercut."
        )

    if prev.compound != cur.compound:
        reasons.append(
            f"Changing compound ({prev.compound.lower()} to {cur.compound.lower()}) "
            "also sets up the rest of the race, since each compound trades speed for durability."
        )
    return reasons
