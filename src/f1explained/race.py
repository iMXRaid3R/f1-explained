"""Load one driver's race data, shared by the command-line commands and the menu."""

from __future__ import annotations

from dataclasses import dataclass

from .api import Fetch, OpenF1Error
from .battles import describe, pit_battles
from .conditions import RED_FLAG, neutralised_at
from .explain import StoryData, explain_race
from .gaps import gaps_at_lap
from .models import Pit, Stint
from .penalties import incident_before, time_penalties
from .strategy import StopContext, damage_reason, find_pit_transition, penalty_stop_reason, served_penalty, why_pit


@dataclass
class DriverRace:
    """Everything the `explain` and `why-pit` features need about one driver in one session."""

    fetch: Fetch  # kept so why-pit can fetch extra data (laps, intervals) from the same source
    session_key: int
    driver_number: int
    name: str
    stints: list[Stint]
    pits: list[Pit]
    race_control: list[dict]  # the whole session's OpenF1 race_control messages (flags, safety cars)
    result: dict | None  # this driver's OpenF1 session_result row (finished, DNF, DNS or DSQ)
    positions: list[dict]  # this driver's OpenF1 position rows (one each time their place changed)
    laps: list[dict]  # this driver's OpenF1 laps rows (when each lap started)
    all_pits: list[Pit]  # every driver's pit stops, to see who they were racing
    all_positions: list[dict]  # every driver's position rows
    names: dict[int, str]  # car number -> driver name, for the rivals


def driver_name(driver: dict) -> str:
    """'Lando Norris' from first/last name. OpenF1's full_name is 'Lando NORRIS' (surname in capitals)."""
    first, last = driver.get("first_name"), driver.get("last_name")
    if first and last:
        return f"{first} {last}"
    return driver.get("full_name") or driver.get("name_acronym") or str(driver.get("driver_number"))


def _optional(fetch: Fetch, endpoint: str, **params) -> list[dict]:
    """Fetch extra data the story can do without (flags, results, positions): [] if it isn't available,
    e.g. a folder of data saved before these files were added."""
    try:
        return fetch(endpoint, **params)
    except OpenF1Error:
        return []


def load_driver_race(fetch: Fetch, session: dict, driver: dict, drivers: list[dict] | None = None) -> DriverRace:
    """Fetch one driver's race. `drivers` (the session's driver list, if already fetched) names the rivals.

    Pits and positions are fetched for the whole field (still one request each), so why-pit can
    see who the driver was racing."""
    key = session["session_key"]
    number = driver["driver_number"]
    results = _optional(fetch, "session_result", session_key=key, driver_number=number)
    all_pits = [Pit.from_api(p) for p in fetch("pit", session_key=key)]
    all_positions = _optional(fetch, "position", session_key=key)
    drivers = drivers if drivers is not None else [driver]
    return DriverRace(
        fetch=fetch,
        session_key=key,
        driver_number=number,
        name=driver_name(driver),
        stints=[Stint.from_api(s) for s in fetch("stints", session_key=key, driver_number=number)],
        pits=[p for p in all_pits if p.driver_number == number],
        race_control=_optional(fetch, "race_control", session_key=key),
        result=results[0] if results else None,
        positions=[p for p in all_positions if p.get("driver_number") == number],
        laps=_optional(fetch, "laps", session_key=key, driver_number=number),
        all_pits=all_pits,
        all_positions=all_positions,
        names={d["driver_number"]: driver_name(d) for d in drivers if d.get("driver_number") is not None},
    )


def race_story(race: DriverRace) -> list[str]:
    """The `f1 explain` story for this driver."""
    data = StoryData(race.race_control, race.result, race.positions, race.laps, race.all_pits)
    return explain_race(race.name, race.stints, race.pits, data)


def _name(race: DriverRace, number: int) -> str:
    return race.names.get(number, f"car {number}")


def _long_stop(race: DriverRace, stop_lap: int) -> str | None:
    """Why this stop took much longer than usual, if it did: a penalty served, or likely damage."""
    pit = next((p for p in race.pits if p.lap in (stop_lap, stop_lap + 1)), None)
    if pit is None:
        return None
    all_stationary = [p.stationary for p in race.all_pits if p.stationary]
    penalty = served_penalty(pit, race.pits, time_penalties(race.race_control, race.driver_number), all_stationary)
    if penalty:
        return penalty_stop_reason(*penalty, pit.stationary)
    incident = incident_before(race.race_control, race.driver_number, pit.lap)
    incident_text = None
    if incident:
        noted, others = incident
        with_whom = f" with {' and '.join(_name(race, n) for n in others)}" if others else ""
        incident_text = f"an incident{with_whom} noted on lap {noted}"
    return damage_reason(pit.stationary, all_stationary, incident_text)


def stop_reasons(race: DriverRace, lap: int, gap_ahead: float | None, gap_behind: float | None) -> list[str]:
    """The `f1 why-pit` reasons for the stop near `lap`: tyres, any red flag or safety car,
    signs of damage, and the cars the driver was racing."""
    stop_lap = find_pit_transition(race.stints, lap)[0].lap_end
    neutral = neutralised_at(race.race_control, stop_lap)
    long_stop = None if neutral == RED_FLAG else _long_stop(race, stop_lap)
    rivals = []
    if neutral is None and long_stop is None:  # under a red flag or safety car everyone pits anyway
        for battle in pit_battles(race.driver_number, stop_lap, race.all_pits, race.all_positions, race.laps):
            rivals.append(describe(battle, stop_lap, race.name, _name(race, battle.rival)))
            if battle.rival_was == "ahead":
                gap_ahead = None  # the rival sentence covers the car ahead
            else:
                gap_behind = None
    context = StopContext(gap_ahead, gap_behind, neutral, long_stop, tuple(rivals))
    return why_pit(race.name, race.stints, lap, context)


def stop_laps(race: DriverRace) -> list[int]:
    """The lap of each pit stop (the last lap of every stint except the final one)."""
    ordered = sorted(race.stints, key=lambda s: s.number)
    return [s.lap_end for s in ordered[:-1] if s.lap_end is not None]


def auto_gaps(race: DriverRace, stop_lap: int) -> tuple[float | None, float | None]:
    """Gaps to the cars ahead and behind as `stop_lap` began, from OpenF1 `laps` + `intervals`.

    Raises OpenF1Error or ValueError if that data isn't available."""
    intervals = race.fetch("intervals", session_key=race.session_key)
    return gaps_at_lap(intervals, race.laps, race.driver_number, stop_lap)  # laps were loaded with the race
