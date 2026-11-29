"""Turn stints and pit stops into a plain-English race story."""

from __future__ import annotations

from .conditions import RED_FLAG, neutralised_at
from .models import Pit, Stint

STOP_NAMES = {0: "no-stop", 1: "one-stop", 2: "two-stop", 3: "three-stop"}


def tyre_word(compound: str) -> str:
    return compound.lower() if compound != "UNKNOWN" else "unknown"


def a_or_an(number: int) -> str:
    """'an' before numbers said with a vowel sound (8, 11, 18, 80-89), otherwise 'a'."""
    return "an" if number in (8, 11, 18) or 80 <= number <= 89 else "a"


def _pit_time(pit: Pit | None) -> str:
    return f" (about {pit.duration:.1f}s in the pit lane)" if pit and pit.duration is not None else ""


def _result_line(driver_name: str, result: dict | None) -> str | None:
    """A closing line for a driver who retired or was disqualified, from OpenF1 `session_result`."""
    if not result:
        return None
    if result.get("dsq"):
        return f"{driver_name} was disqualified after the race (DSQ)."
    if result.get("dnf"):
        laps = result.get("number_of_laps")
        after = f" after {laps} laps" if laps else ""
        return f"{driver_name} retired from the race{after} (DNF: did not finish)."
    return None


def explain_race(
    driver_name: str,
    stints: list[Stint],
    pits: list[Pit],
    race_control: list[dict] | None = None,
    result: dict | None = None,
) -> list[str]:
    """Return one sentence per race event for a single driver.

    `race_control` (OpenF1 messages) is used to spot tyre changes during a red flag, and
    `result` (the driver's OpenF1 `session_result` row) to say if they retired or didn't start."""
    if result and result.get("dns"):
        return [f"{driver_name} did not start the race (DNS), so there is no race to explain."]
    if not stints:
        raise ValueError(f"No stint data for {driver_name}")
    race_control = race_control or []
    stints = sorted(stints, key=lambda s: s.number)
    pit_by_lap = {p.lap: p for p in pits}

    events: list[tuple[int, str]] = []  # (lap, sentence), sorted by lap at the end
    matched: set[int] = set()  # laps of pit stops that go with a tyre change
    red_flag_changes = 0
    for prev, cur in zip(stints, stints[1:]):
        pit = pit_by_lap.get(prev.lap_end) or pit_by_lap.get(cur.lap_start)
        lap = pit.lap if pit else cur.lap_start
        tyres = f"{tyre_word(cur.compound)} tyres"
        if pit:
            matched.add(pit.lap)
        if neutralised_at(race_control, lap) == RED_FLAG:
            red_flag_changes += 1
            text = f"On lap {lap}, the race was stopped with a red flag and {driver_name} changed to {tyres} while waiting"
        elif pit or not pits:  # no pit data at all: assume a normal stop
            text = f"On lap {lap}, {driver_name} pitted and switched to {tyres}{_pit_time(pit)}"
        else:  # OpenF1 has pit stops for this driver, just not here, e.g. tyres changed on the grid
            text = f"On lap {lap}, {driver_name} changed to {tyres} (OpenF1 has no pit stop for this, which happens when tyres are changed on the grid)"
        lap_count = prev.laps
        if lap_count is not None:
            text += f", ending {a_or_an(lap_count)} {lap_count}-lap stint on {tyre_word(prev.compound)}s"
        events.append((lap, text + "."))

    # OpenF1's tyre data sometimes misses a stint, so a pit stop can have no tyre change to go with it.
    for pit in pits:
        if pit.lap not in matched:
            events.append((pit.lap, f"On lap {pit.lap}, {driver_name} made a pit stop{_pit_time(pit)}, "
                                    "but OpenF1 has no record of which tyres were fitted."))

    lines = [f"{driver_name} started the race on {tyre_word(stints[0].compound)} tyres."]
    lines += [text for _, text in sorted(events)]

    # Count visits to the pit lane when we have them (tyre changes on the grid or under a
    # red flag aren't pit stops); without pit data, count the tyre changes instead.
    if pits:
        stops = sum(1 for p in pits if neutralised_at(race_control, p.lap) != RED_FLAG)
    else:
        stops = len(stints) - 1 - red_flag_changes
    label = STOP_NAMES.get(stops, f"{stops}-stop")
    extra = ""
    if red_flag_changes:
        extra = f" (not counting the tyre change{'s' if red_flag_changes > 1 else ''} during the red flag)"
    lines.append(f"Overall that was a {label} strategy{extra}.")
    ending = _result_line(driver_name, result)
    return lines + ([ending] if ending else [])
