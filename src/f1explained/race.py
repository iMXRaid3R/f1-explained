"""Load one driver's race data, shared by the command-line commands and the menu."""

from __future__ import annotations

from dataclasses import dataclass

from .api import Fetch
from .gaps import gaps_at_lap
from .models import Pit, Stint


@dataclass
class DriverRace:
    """Everything the `explain` and `why-pit` features need about one driver in one session."""

    fetch: Fetch  # kept so why-pit can fetch extra data (laps, intervals) from the same source
    session_key: int
    driver_number: int
    name: str
    stints: list[Stint]
    pits: list[Pit]


def driver_name(driver: dict) -> str:
    """'Lando Norris' from first/last name. OpenF1's full_name is 'Lando NORRIS' (surname in capitals)."""
    first, last = driver.get("first_name"), driver.get("last_name")
    if first and last:
        return f"{first} {last}"
    return driver.get("full_name") or driver.get("name_acronym") or str(driver.get("driver_number"))


def load_driver_race(fetch: Fetch, session: dict, driver: dict) -> DriverRace:
    key = session["session_key"]
    number = driver["driver_number"]
    return DriverRace(
        fetch=fetch,
        session_key=key,
        driver_number=number,
        name=driver_name(driver),
        stints=[Stint.from_api(s) for s in fetch("stints", session_key=key, driver_number=number)],
        pits=[Pit.from_api(p) for p in fetch("pit", session_key=key, driver_number=number)],
    )


def stop_laps(race: DriverRace) -> list[int]:
    """The lap of each pit stop (the last lap of every stint except the final one)."""
    ordered = sorted(race.stints, key=lambda s: s.number)
    return [s.lap_end for s in ordered[:-1] if s.lap_end is not None]


def auto_gaps(race: DriverRace, stop_lap: int) -> tuple[float | None, float | None]:
    """Gaps to the cars ahead and behind as `stop_lap` began, from OpenF1 `laps` + `intervals`.

    Raises OpenF1Error or ValueError if that data isn't available."""
    laps = race.fetch("laps", session_key=race.session_key, driver_number=race.driver_number)
    intervals = race.fetch("intervals", session_key=race.session_key)
    return gaps_at_lap(intervals, laps, race.driver_number, stop_lap)
