"""Explain *why* a driver pitted on a given lap."""

from __future__ import annotations

from .conditions import RED_FLAG
from .models import Stint

# Rough typical life in laps per compound. These are teaching heuristics,
# not real team models - real life varies by track, temperature and fuel.
TYPICAL_LIFE = {"SOFT": 18, "MEDIUM": 28, "HARD": 38, "INTERMEDIATE": 30, "WET": 30}
WORN_FRACTION = 0.75
UNDERCUT_GAP_S = 2.5
DEFEND_GAP_S = 2.0
WET_TYRES = {"INTERMEDIATE", "WET"}


def find_pit_transition(stints: list[Stint], lap: int) -> tuple[Stint, Stint]:
    """Return (stint before, stint after) for the stop within 1 lap of `lap`."""
    ordered = sorted(stints, key=lambda s: s.number)
    for prev, cur in zip(ordered, ordered[1:]):
        if prev.lap_end is not None and abs(prev.lap_end - lap) <= 1:
            return prev, cur
    raise ValueError(f"No pit stop found near lap {lap}")


def weather_reason(old: str, new: str) -> str | None:
    """Why a driver changed between dry and wet-weather tyres, or None if the weather didn't decide it."""
    if old == new or "UNKNOWN" in (old, new) or not {old, new} & WET_TYRES:
        return None
    if new == "WET":
        return "Heavy rain: full wet tyres clear the most water, so drivers fit them when the track is very wet."
    if new == "INTERMEDIATE" and old == "WET":
        return "The rain was easing: intermediates are quicker than full wets once there is less water on the track."
    if new == "INTERMEDIATE":
        return "Rain: dry (slick) tyres have no grooves to clear water, so on a wet track drivers switch to intermediates."
    return "The track was drying: dry (slick) tyres are much faster than wet-weather tyres once the surface is dry enough."


def why_pit(
    driver_name: str,
    stints: list[Stint],
    lap: int,
    gap_ahead: float | None = None,
    gap_behind: float | None = None,
    neutral: str | None = None,
) -> list[str]:
    """Return plain-English reasons for the pit stop near `lap`.

    `neutral` is RED_FLAG, SAFETY_CAR or VSC if one was out at the time (see conditions.py)."""
    prev, cur = find_pit_transition(stints, lap)
    tyre_age = prev.tyre_age_at_start + (prev.laps or 0)
    life = TYPICAL_LIFE.get(prev.compound)

    reasons = [
        f"{driver_name} came in from {prev.compound.lower()} tyres that were {tyre_age} lap{'' if tyre_age == 1 else 's'} old "
        f"and fitted fresh {cur.compound.lower()}s."
    ]
    weather = weather_reason(prev.compound, cur.compound)

    if neutral == RED_FLAG:
        reasons.append(
            "Red flag: the race was stopped and the cars waited in the pit lane. The rules let teams "
            "change tyres then without losing any time, so almost every driver takes fresh ones."
        )
        return reasons + ([weather] if weather else [])
    if neutral:  # safety car or virtual safety car
        reasons.append(
            f"Cheap stop: the {neutral} was out, so the whole field was going slowly and "
            "a pit stop cost much less time than usual."
        )
    if weather:  # rain or a drying track decides the tyres, not wear or rivals
        return reasons + [weather]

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

    # Under a safety car the cars are bunched up behind it, so gaps don't mean much.
    if neutral is None and gap_ahead is not None and gap_ahead <= UNDERCUT_GAP_S:
        reasons.append(
            f"Undercut: the car ahead was only {gap_ahead:.1f}s away. Stopping first lets fresh tyres "
            "set quicker laps, so the driver can jump ahead when the rival makes their own stop."
        )
    if neutral is None and gap_behind is not None and gap_behind <= DEFEND_GAP_S:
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
