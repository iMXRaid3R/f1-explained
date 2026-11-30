"""Load one driver's race data, shared by the command-line commands and the menu."""

from __future__ import annotations

from dataclasses import dataclass

from .api import Fetch, OpenF1Error
from .conditions import neutralised_at
from .explain import explain_race
from .gaps import gaps_at_lap
from .models import Pit, Stint
from .strategy import find_pit_transition, why_pit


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


def load_driver_race(fetch: Fetch, session: dict, driver: dict) -> DriverRace:
    key = session["session_key"]
    number = driver["driver_number"]
    results = _optional(fetch, "session_result", session_key=key, driver_number=number)
    return DriverRace(
        fetch=fetch,
        session_key=key,
        driver_number=number,
        name=driver_name(driver),
        stints=[Stint.from_api(s) for s in fetch("stints", session_key=key, driver_number=number)],
        pits=[Pit.from_api(p) for p in fetch("pit", session_key=key, driver_number=number)],
        race_control=_optional(fetch, "race_control", session_key=key),
        result=results[0] if results else None,
        positions=_optional(fetch, "position", session_key=key, driver_number=number),
        laps=_optional(fetch, "laps", session_key=key, driver_number=number),
    )


def race_story(race: DriverRace) -> list[str]:
    """The `f1 explain` story for this driver."""
    return explain_race(race.name, race.stints, race.pits, race.race_control, race.result, race.positions, race.laps)


def stop_reasons(race: DriverRace, lap: int, gap_ahead: float | None, gap_behind: float | None) -> list[str]:
    """The `f1 why-pit` reasons for the stop near `lap`, including any red flag or safety car."""
    stop_lap = find_pit_transition(race.stints, lap)[0].lap_end
    neutral = neutralised_at(race.race_control, stop_lap)
    return why_pit(race.name, race.stints, lap, gap_ahead, gap_behind, neutral)


def stop_laps(race: DriverRace) -> list[int]:
    """The lap of each pit stop (the last lap of every stint except the final one)."""
    ordered = sorted(race.stints, key=lambda s: s.number)
    return [s.lap_end for s in ordered[:-1] if s.lap_end is not None]


def auto_gaps(race: DriverRace, stop_lap: int) -> tuple[float | None, float | None]:
    """Gaps to the cars ahead and behind as `stop_lap` began, from OpenF1 `laps` + `intervals`.

    Raises OpenF1Error or ValueError if that data isn't available."""
    intervals = race.fetch("intervals", session_key=race.session_key)
    return gaps_at_lap(intervals, race.laps, race.driver_number, stop_lap)  # laps were loaded with the race
