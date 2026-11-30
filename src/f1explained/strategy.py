"""Explain *why* a driver pitted on a given lap."""

from __future__ import annotations

from dataclasses import dataclass

from .conditions import RED_FLAG
from .models import Pit, Stint
from .pace import FADE_S, format_time

# Rough typical life in laps per compound. These are teaching heuristics,
# not real team models - real life varies by track, temperature and fuel.
TYPICAL_LIFE = {"SOFT": 18, "MEDIUM": 28, "HARD": 38, "INTERMEDIATE": 30, "WET": 30}
WORN_FRACTION = 0.75
UNDERCUT_GAP_S = 2.5
DEFEND_GAP_S = 2.0
# A stop this many seconds longer than the race's usual stationary time means extra work was done.
LONG_STOP_EXTRA_S = 4.0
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


def usual_stop(all_stationary: list[float]) -> float | None:
    """The race's usual stationary time: the middle value (median) of every stop's."""
    times = sorted(all_stationary)
    return times[len(times) // 2] if times else None


def is_long_stop(stationary: float | None, all_stationary: list[float]) -> bool:
    """True if this stop was at least LONG_STOP_EXTRA_S longer than the race's usual stop."""
    usual = usual_stop(all_stationary)
    return stationary is not None and usual is not None and stationary >= usual + LONG_STOP_EXTRA_S


def served_penalty(pit: Pit, driver_pits: list[Pit], penalties: list[tuple[int, int]], all_stationary: list[float]) -> tuple[int, int] | None:
    """(lap given, seconds) if a time penalty was served at this stop, otherwise None.

    A time penalty is served at the driver's next stop: the crew must wait that many seconds
    before working on the car. So it counts if it was given before this stop, no earlier stop
    came in between, and the car was stationary for about the penalty plus a usual stop."""
    usual = usual_stop(all_stationary) or 0
    for given, seconds in penalties:
        earlier = [p for p in driver_pits if given <= p.lap < pit.lap]
        if given <= pit.lap and not earlier and pit.stationary and pit.stationary >= seconds + usual / 2:
            return given, seconds
    return None


def penalty_stop_reason(given: int, seconds: int, stationary: float) -> str:
    return (f"Penalty served: the {seconds}-second time penalty from lap {given} was served at this stop. "
            f"The crew has to wait {seconds} seconds before touching the car, so it was stationary for {stationary:.1f}s.")


def damage_reason(stationary: float | None, all_stationary: list[float], incident: str | None = None) -> str | None:
    """A sentence if this stop was much longer than usual (repairs, not strategy), otherwise None.

    `all_stationary` is every stop's stationary time in the race. `incident` is e.g.
    'an incident with George Russell noted on lap 17'."""
    if not is_long_stop(stationary, all_stationary):
        return None
    usual = usual_stop(all_stationary)
    text = (f"Long stop: the car was stationary for {stationary:.1f}s, when most stops in this race took "
            f"about {usual:.1f}s. That usually means extra work, such as fitting a new front wing after "
            "damage, or a problem with a wheel.")
    if incident:
        text += f" It came after {incident}, so damage is the likely reason."
    return text


@dataclass(frozen=True)
class StopContext:
    """What else was going on at a stop. Every field is optional: why_pit explains what it can."""

    gap_ahead: float | None = None  # seconds to the car ahead; None if unknown or a rival sentence covers it
    gap_behind: float | None = None  # seconds to the car behind, likewise
    neutral: str | None = None  # RED_FLAG, SAFETY_CAR or VSC if one was out (see conditions.py)
    long_stop: str | None = None  # a damage_reason() or penalty_stop_reason() sentence
    rivals: tuple[str, ...] = ()  # sentences about the cars the driver was racing (see battles.py)
    fade: tuple[float, float] | None = None  # (early, late) average lap times of the stint (see pace.py)
    raining: bool | None = None  # did OpenF1's weather station record rain at the stop? None if unknown


def fade_reason(compound: str, early: float, late: float) -> str:
    """How much the driver's lap times on this set of tyres had dropped off, in plain English."""
    tyres = f"{compound.lower()}s"
    slower = late - early
    if slower >= FADE_S:
        return (f"Tyre wear: lap times on these {tyres} had dropped off by {slower:.1f}s a lap (from about "
                f"{format_time(early)} early in the stint to {format_time(late)} just before the stop), "
                "so fresh tyres were worth the time lost in the pits.")
    if slower < 0:
        trend = f"even {-slower:.1f}s a lap quicker than early in the stint, as the fuel burned off"
    else:
        trend = f"only {slower:.1f}s a lap slower than early in the stint"
    return f"Lap times on these {tyres} were still holding up ({trend}), so this stop was a strategic choice, not forced by wear."


def rain_evidence(raining: bool | None, to_wet_tyres: bool) -> str:
    """A note on what OpenF1's weather station recorded, to add to a weather_reason() sentence."""
    if raining is None:
        return ""
    if to_wet_tyres:
        return (" OpenF1's weather station was recording rain at the time." if raining else
                " OpenF1's weather station wasn't recording rain right then, so the track was probably still wet from earlier.")
    return (" OpenF1's weather station was still recording some rain, so this was a brave call." if raining else
            " OpenF1's weather station showed the rain had stopped.")


def why_pit(driver_name: str, stints: list[Stint], lap: int, context: StopContext | None = None) -> list[str]:
    """Return plain-English reasons for the pit stop near `lap`, using whatever `context` is known."""
    context = context or StopContext()
    gap_ahead, gap_behind, neutral = context.gap_ahead, context.gap_behind, context.neutral
    long_stop, rivals, fade = context.long_stop, context.rivals, context.fade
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
        return reasons + [weather + rain_evidence(context.raining, cur.compound in WET_TYRES)]
    if long_stop:  # repairs or a penalty, not strategy, so wear and rivals don't explain it
        return reasons + [long_stop]

    if fade:  # real lap times beat the typical-life guess below
        reasons.append(fade_reason(prev.compound, *fade))
    elif life and tyre_age >= WORN_FRACTION * life:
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

    reasons += rivals

    if prev.compound != cur.compound:
        reasons.append(
            f"Changing compound ({prev.compound.lower()} to {cur.compound.lower()}) "
            "also sets up the rest of the race, since each compound trades speed for durability."
        )
    return reasons
