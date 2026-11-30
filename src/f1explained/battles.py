"""Who a driver was racing around a pit stop, and whether the stop was an undercut, an overcut
or a cover, from every driver's OpenF1 `pit` and `position` rows.

A rival is the car directly ahead or behind just before the first of the two stops, if it
also stopped within WINDOW laps. Comparing their places after both stops shows who won it."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Pit
from .positions import position_after_lap

WINDOW = 4  # a rival's stop this many laps either side of ours counts as the same battle


@dataclass(frozen=True)
class Battle:
    rival: int  # the rival's car number
    rival_stop: int  # the lap the rival pitted
    rival_was: str  # "ahead" or "behind", just before the first of the two stops
    ahead_after: bool | None  # were we ahead once both had stopped? None if unknown


def _nearest_stop(pits: list[Pit], driver_number: int, lap: int) -> int | None:
    laps = [p.lap for p in pits if p.driver_number == driver_number and abs(p.lap - lap) <= WINDOW]
    return min(laps, key=lambda n: abs(n - lap)) if laps else None


def pit_battles(driver_number: int, stop_lap: int, all_pits: list[Pit], all_positions: list[dict], laps: list[dict]) -> list[Battle]:
    """The cars this driver was racing around their stop on `stop_lap` (ahead first).

    `all_pits` and `all_positions` cover every driver; `laps` are this driver's laps, used as the clock."""

    def place(number: int, lap: int) -> int | None:
        return position_after_lap([p for p in all_positions if p.get("driver_number") == number], laps, lap)

    battles = []
    for rival in sorted({p.driver_number for p in all_pits} - {driver_number}):
        rival_stop = _nearest_stop(all_pits, rival, stop_lap)
        if rival_stop is None:
            continue
        before = min(stop_lap, rival_stop) - 1  # end of the lap before either of them stopped
        if before < 1:
            continue  # a stop on lap 1 has no racing order before it, only the grid
        mine, theirs = place(driver_number, before), place(rival, before)
        if mine is None or theirs is None or abs(mine - theirs) != 1:
            continue  # not side by side in the order, so not a direct battle
        after = max(stop_lap, rival_stop) + 1  # end of the later out-lap
        mine_after, theirs_after = place(driver_number, after), place(rival, after)
        ahead_after = None if mine_after is None or theirs_after is None else mine_after < theirs_after
        battles.append(Battle(rival, rival_stop, "ahead" if theirs < mine else "behind", ahead_after))
    # Keep one rival per side: the one whose stop was closest to ours.
    closest: dict[str, Battle] = {}
    for b in sorted(battles, key=lambda b: abs(b.rival_stop - stop_lap)):
        closest.setdefault(b.rival_was, b)
    return [closest[side] for side in ("ahead", "behind") if side in closest]


def _laps(n: int) -> str:
    return f"{n} lap{'' if n == 1 else 's'}"


def describe(battle: Battle, stop_lap: int, name: str, rival_name: str) -> str:
    """One plain-English sentence for a battle, from `name`'s point of view."""
    s, ahead = battle.rival_stop, battle.ahead_after
    if battle.rival_was == "ahead":
        if stop_lap < s:
            text = (f"Undercut on {rival_name}, the car just ahead: {name} pitted first and "
                    f"{rival_name} came in {_laps(s - stop_lap)} later.")
            result = {True: f" It worked: {name} came out ahead.", False: f" It didn't work: {rival_name} stayed ahead."}
        elif s < stop_lap:
            text = (f"Overcut on {rival_name}, the car just ahead: {rival_name} pitted on lap {s} and "
                    f"{name} stayed out {_laps(stop_lap - s)} longer.")
            result = {True: f" It worked: {name} came out ahead.", False: f" {rival_name} stayed ahead."}
        else:
            text = f"{name} and {rival_name}, the car just ahead, pitted on the same lap."
            result = {True: f" {name} came out ahead.", False: f" {rival_name} stayed ahead."}
    else:
        if s < stop_lap <= s + 2:
            when = "the next lap" if stop_lap == s + 1 else f"{_laps(stop_lap - s)} later"
            text = (f"Cover: {rival_name}, the car just behind, pitted on lap {s}, so {name} came in "
                    f"{when} to stop {rival_name} getting ahead with fresher tyres (an undercut).")
            result = {True: f" It worked: {name} stayed ahead.", False: f" Too late: {rival_name} got ahead."}
        elif s < stop_lap:
            text = (f"{rival_name}, the car just behind, tried an undercut by pitting first on lap {s}; "
                    f"{name} waited {_laps(stop_lap - s)} more.")
            result = {True: f" {name} still came out ahead.", False: f" The undercut worked: {rival_name} got ahead."}
        elif stop_lap < s:
            text = (f"{name} pitted before {rival_name}, the car just behind, who stayed out "
                    f"{_laps(s - stop_lap)} longer (an overcut attempt).")
            result = {True: f" {name} stayed ahead.", False: f" It worked for {rival_name}, who got ahead."}
        else:
            text = f"{name} and {rival_name}, the car just behind, pitted on the same lap."
            result = {True: f" {name} stayed ahead.", False: f" {rival_name} came out ahead."}
    return text + (result[ahead] if ahead is not None else "")
