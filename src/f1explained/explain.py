"""Turn stints, pit stops, positions and race control messages into a plain-English race story."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from .conditions import RED_FLAG, lap_ranges, neutralised_at, rain_laps
from .models import Pit, Stint
from .penalties import deleted_lap_times, penalty_events, time_penalties
from .pace import fastest_lap, format_time
from .positions import best_position, grid_position, lap_at, ordinal, overtakes_by, places, position_after_lap
from .strategy import is_long_stop, served_penalty, usual_stop

STOP_NAMES = {0: "no-stop", 1: "one-stop", 2: "two-stop", 3: "three-stop"}


def tyre_word(compound: str) -> str:
    return compound.lower() if compound != "UNKNOWN" else "unknown"


def a_or_an(number: int) -> str:
    """'an' before numbers said with a vowel sound (8, 11, 18, 80-89), otherwise 'a'."""
    return "an" if number in (8, 11, 18) or 80 <= number <= 89 else "a"


def _pit_time(pit: Pit | None) -> str:
    return f" (about {pit.duration:.1f}s in the pit lane)" if pit and pit.duration is not None else ""


def _result_line(driver_name: str, result: dict | None, grid: int | None) -> str | None:
    """How the race ended for this driver, from OpenF1 `session_result`: their finishing place
    compared with the grid, or that they retired (DNF) or were disqualified (DSQ)."""
    if not result:
        return None
    if result.get("dsq"):
        return f"{driver_name} was disqualified after the race (DSQ)."
    if result.get("dnf"):
        laps = result.get("number_of_laps")
        after = f" after {laps} laps" if laps else ""
        return f"{driver_name} retired from the race{after} (DNF: did not finish)."
    finish = result.get("position")
    if not finish:
        return None
    if grid is None:
        return f"{driver_name} finished {ordinal(finish)}."
    if grid == finish:
        return f"{driver_name} finished {ordinal(finish)}, the same place as on the grid."
    return f"{driver_name} finished {ordinal(finish)}, {places(grid, finish)} from {ordinal(grid)} on the grid."


def _stop_positions(positions: list[dict], laps: list[dict], lap: int) -> str:
    """' (3rd before the stop, 6th after)': position as the stop lap began and after the out-lap."""
    before = position_after_lap(positions, laps, lap - 1)
    after = position_after_lap(positions, laps, lap + 1)
    if before is None or after is None:
        return ""
    if before == after:
        return f" (still {ordinal(after)} after the stop)"
    return f" ({ordinal(before)} before the stop, {ordinal(after)} after)"


def _match_pits(stints: list[Stint], pits: list[Pit]) -> dict[int, Pit]:
    """Which pit stop goes with each tyre change (index i = change from stints[i] to stints[i+1]).

    A stop is usually on the last lap of the old stint, otherwise on the first lap of the new
    one. Each stop is used once, so two quick tyre changes can't both claim the same stop."""
    by_lap = {p.lap: p for p in pits}
    changes = list(zip(stints, stints[1:]))
    matches: dict[int, Pit] = {}

    def claim(i: int, lap: int | None) -> None:
        pit = by_lap.get(lap)
        if i not in matches and pit and pit not in matches.values():
            matches[i] = pit

    for i, (prev, cur) in enumerate(changes):  # first try the last lap of the old stint
        claim(i, prev.lap_end)
    for i, (prev, cur) in enumerate(changes):  # then the first lap of the new one
        claim(i, cur.lap_start)
    return matches


def _position_lines(driver_name: str, positions: list[dict], laps: list[dict], grid: int | None, result: dict | None) -> list[str]:
    """Where the driver ran best, if that says more than the grid slot and the finish do."""
    best = best_position(positions, laps)
    if best is None or grid is None:
        return []
    pos, lap = best
    finish = (result or {}).get("position") or 99  # no finishing place (DNF): any best place is news
    if pos == 1 and grid != 1:
        return [f"{driver_name} took the lead on lap {lap}."]
    if pos < min(grid, finish):
        return [f"{driver_name} ran as high as {ordinal(pos)} (lap {lap})."]
    return []


@dataclass(frozen=True)
class StoryData:
    """Optional OpenF1 data that adds to the story when it's there. Every field can be left empty."""

    race_control: list[dict] = field(default_factory=list)  # red flags, penalties, deleted lap times
    result: dict | None = None  # this driver's session_result row: finishing place, DNF/DNS/DSQ
    positions: list[dict] = field(default_factory=list)  # this driver's position rows: grid, places gained
    laps: list[dict] = field(default_factory=list)  # this driver's laps rows: the lap clock
    all_pits: list[Pit] = field(default_factory=list)  # every driver's stops, to spot an unusually long one
    all_laps: list[dict] = field(default_factory=list)  # every driver's laps, for the race's fastest lap
    overtakes: list[dict] = field(default_factory=list)  # OpenF1 overtakes: who passed whom, and when
    weather: list[dict] = field(default_factory=list)  # OpenF1 weather readings (rainfall)
    championship: dict | None = None  # this driver's championship_drivers row: points and place before and after
    names: dict[int, str] = field(default_factory=dict)  # car number -> driver name, for rivals


def _overtake_line(driver_name: str, number: int, data: StoryData) -> str | None:
    """How many times the driver passed and was passed on track, and their biggest pass."""
    made, suffered = overtakes_by(data.overtakes, number, data.all_pits)
    if not made and not suffered:
        return None
    text = f"On track, {driver_name} made {len(made)} overtake{'' if len(made) == 1 else 's'} and was passed {len(suffered)} time{'' if len(suffered) == 1 else 's'}."
    best = min((o for o in made if o.get("position")), key=lambda o: o["position"], default=None)
    if best:
        rival = data.names.get(best.get("overtaken_driver_number"), "another car")
        when = lap_at(data.laps, datetime.fromisoformat(best["date"])) if best.get("date") else None
        prize = "the lead" if best["position"] == 1 else ordinal(best["position"])
        text += f" The biggest was passing {rival} for {prize}" + (f" on lap {when}." if when else ".")
    return text


def _fastest_lap_line(driver_name: str, number: int, data: StoryData) -> str | None:
    mine = fastest_lap(data.laps)
    if mine is None:
        return None
    _, lap, seconds = mine
    best = fastest_lap(data.all_laps)
    if best is None or best[0] == number:
        if best:
            return f"{driver_name} set the fastest lap of the race: {format_time(seconds)} on lap {lap}."
        return f"{driver_name}'s fastest lap was {format_time(seconds)} on lap {lap}."
    rival = data.names.get(best[0], "another driver")
    return (f"{driver_name}'s fastest lap was {format_time(seconds)} on lap {lap}, {seconds - best[2]:.1f}s off "
            f"the fastest of the race ({rival}, {format_time(best[2])}).")


def _championship_line(driver_name: str, row: dict | None) -> str | None:
    """Points scored and any change of place in the drivers' championship."""
    if not row or row.get("points_current") is None or row.get("points_start") is None:
        return None
    scored = row["points_current"] - row["points_start"]
    points = f"scored {scored:g} point{'' if scored == 1 else 's'}" if scored else "scored no points"
    total = f"{row['points_current']:g} in total"
    start, now = row.get("position_start"), row.get("position_current")
    if not start or not now:
        place = ""
    elif start == now:
        place = f" and stayed {ordinal(now)}"
    else:
        place = f" and moved {'up' if now < start else 'down'} from {ordinal(start)} to {ordinal(now)}"
    return f"In the championship, {driver_name} {points} ({total}){place}."


def explain_race(driver_name: str, stints: list[Stint], pits: list[Pit], data: StoryData | None = None) -> list[str]:
    """Return one sentence per race event for a single driver, using whatever `data` is known."""
    data = data or StoryData()
    race_control, result, positions, laps, all_pits = data.race_control, data.result, data.positions, data.laps, data.all_pits
    if result and result.get("dns"):
        return [f"{driver_name} did not start the race (DNS), so there is no race to explain."]
    if not stints:
        raise ValueError(f"No stint data for {driver_name}")
    stints = sorted(stints, key=lambda s: s.number)
    number = stints[0].driver_number
    grid = grid_position(positions)
    pit_for_change = _match_pits(stints, pits)
    all_stationary = [p.stationary for p in (all_pits or pits) if p.stationary]

    events: list[tuple[int, str]] = []  # (lap, sentence), sorted by lap at the end
    matched: set[int] = set()  # laps of pit stops that go with a tyre change
    red_flag_changes = 0
    for i, (prev, cur) in enumerate(zip(stints, stints[1:])):
        pit = pit_for_change.get(i)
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
        if pit and neutralised_at(race_control, lap) != RED_FLAG:
            text += _stop_positions(positions, laps, lap)
            penalty = served_penalty(pit, pits, time_penalties(race_control, number), all_stationary)
            if penalty:
                text += f". This stop included serving the {penalty[1]}-second time penalty from lap {penalty[0]}"
            elif is_long_stop(pit.stationary, all_stationary):
                text += (f". That was a long stop: {pit.stationary:.1f}s stationary when most took about "
                         f"{usual_stop(all_stationary):.1f}s, which suggests repairs, such as a new front wing")
        events.append((lap, text + "."))

    # OpenF1's tyre data sometimes misses a stint, so a pit stop can have no tyre change to go with it.
    for pit in pits:
        if pit.lap not in matched:
            events.append((pit.lap, f"On lap {pit.lap}, {driver_name} made a pit stop{_pit_time(pit)}, "
                                    "but OpenF1 has no record of which tyres were fitted"
                                    f"{_stop_positions(positions, laps, pit.lap)}."))
    events += penalty_events(race_control, number, driver_name)

    tyres = f"{tyre_word(stints[0].compound)} tyres"
    if grid:
        lines = [f"{driver_name} started {ordinal(grid)} on the grid, on {tyres}."]
    else:
        lines = [f"{driver_name} started the race on {tyres}."]
    after_lap_1 = position_after_lap(positions, laps, 1)
    if grid and after_lap_1:
        change = "no change" if after_lap_1 == grid else places(grid, after_lap_1)
        lines.append(f"After lap 1, {driver_name} was {ordinal(after_lap_1)} ({change}).")
    rainy = rain_laps(data.weather, laps)
    if rainy:
        lines.append(f"OpenF1's weather station recorded rain on {lap_ranges(rainy)}.")
    lines += [text for _, text in sorted(events, key=lambda event: event[0])]  # by lap; same-lap order kept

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

    lines += _position_lines(driver_name, positions, laps, grid, result)
    lines += [line for line in (_overtake_line(driver_name, number, data), _fastest_lap_line(driver_name, number, data)) if line]
    deleted = deleted_lap_times(race_control, number)
    if deleted:
        lines.append(f"{driver_name} had {deleted} lap time{'' if deleted == 1 else 's'} deleted for going "
                     "outside the track limits (all four wheels over the white lines).")
    ending = [_result_line(driver_name, result, grid), _championship_line(driver_name, data.championship)]
    return lines + [line for line in ending if line]
