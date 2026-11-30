"""Penalties, warnings and deleted lap times for one driver, from OpenF1 `race_control` messages.

OpenF1 leaves `driver_number` empty on most of these messages, so the car number is read from
the text, e.g. 'FIA STEWARDS: 10 SECOND TIME PENALTY FOR CAR 81 (PIA) - CAUSING A COLLISION'."""

from __future__ import annotations

import re

# "<kind> PENALTY FOR CAR <number> (<code>) - <reason>", sometimes with a time like (17:01:01) at the end.
PENALTY = re.compile(r"(?P<kind>\d+ SECOND TIME|DRIVE THROUGH|STOP AND GO|STOP/GO) PENALTY FOR CAR (?P<car>\d+)[^-]*(?:- (?P<why>[^(]+))?")
WARNING = re.compile(r"BLACK AND WHITE FLAG FOR CAR (?P<car>\d+)[^-]*(?:- (?P<why>[^(]+))?")
DELETED = re.compile(r"CAR (?P<car>\d+) \(\w+\) TIME [\d:.]+ DELETED")
CAR = re.compile(r"(\d+) \([A-Z]{3}\)")  # '63 (RUS)' inside 'INCIDENT INVOLVING CARS 6 (HAD) AND 63 (RUS)'


def _kind_words(kind: str) -> str:
    """'10 SECOND TIME' -> '10-second time penalty', 'DRIVE THROUGH' -> 'drive-through penalty'."""
    words = kind.lower().replace(" second", "-second").replace("drive through", "drive-through")
    words = words.replace("stop and go", "stop-and-go").replace("stop/go", "stop-and-go")
    return f"{words} penalty"


def _reason(match: re.Match) -> str:
    why = (match.group("why") or "").strip().lower()
    return f" for {why}" if why else ""


def penalty_events(messages: list[dict], driver_number: int, driver_name: str) -> list[tuple[int, str]]:
    """(lap, sentence) for each penalty or black-and-white flag this driver got."""
    events = []
    for m in messages:
        text, lap = str(m.get("message") or ""), m.get("lap_number")
        if lap is None or "SERVED" in text:  # 'PENALTY SERVED - ...' repeats a penalty already given
            continue
        if (match := PENALTY.search(text)) and int(match.group("car")) == driver_number:
            events.append((lap, f"On lap {lap}, {driver_name} got a {_kind_words(match.group('kind'))}{_reason(match)}."))
        elif (match := WARNING.search(text)) and int(match.group("car")) == driver_number:
            events.append((lap, f"On lap {lap}, {driver_name} was shown the black-and-white flag, "
                                f"a last warning before a penalty{_reason(match)}."))
    return events


def time_penalties(messages: list[dict], driver_number: int) -> list[tuple[int, int]]:
    """(lap given, seconds) for each time penalty this driver got, e.g. (17, 10)."""
    found = []
    for m in messages:
        text, lap = str(m.get("message") or ""), m.get("lap_number")
        match = PENALTY.search(text)
        if lap is None or "SERVED" in text or not match or int(match.group("car")) != driver_number:
            continue
        if match.group("kind").endswith("SECOND TIME"):
            found.append((lap, int(match.group("kind").split()[0])))
    return found


def deleted_lap_times(messages: list[dict], driver_number: int) -> int:
    """How many of this driver's lap times were deleted for track limits."""
    return sum(
        1 for m in messages
        if (match := DELETED.search(str(m.get("message") or ""))) and int(match.group("car")) == driver_number
    )


def incident_before(messages: list[dict], driver_number: int, lap: int, within: int = 10) -> tuple[int, list[int]] | None:
    """The latest on-track incident involving this driver in the `within` laps up to `lap`:
    (lap noted, the other cars' numbers). None if there wasn't one."""
    found = None
    for m in messages:
        text, noted = str(m.get("message") or ""), m.get("lap_number")
        if noted is None or not lap - within <= noted <= lap or "INCIDENT INVOLVING" not in text or "PIT LANE" in text:
            continue
        cars = [int(n) for n in CAR.findall(text)]
        if driver_number in cars and (found is None or noted >= found[0]):
            found = (noted, [n for n in cars if n != driver_number])
    return found
