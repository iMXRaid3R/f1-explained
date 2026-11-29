"""Interactive menu (`f1` with no command): pick a year, race and driver from numbered
lists instead of having to know race names, driver codes and lap numbers.

`ask` and `say` default to input() and print(), and tests pass in fakes, so the whole
menu can be tested with scripted answers. That makes this the one module besides cli.py
that talks to the user, and only through those two functions."""

from __future__ import annotations

from datetime import date
from typing import Callable

from .api import Fetch, OpenF1Error
from .explain import explain_race
from .glossary import GLOSSARY, lookup
from .race import DriverRace, auto_gaps, load_driver_race, stop_laps
from .strategy import why_pit

Ask = Callable[[str], str]
Say = Callable[[str], None]

FIRST_YEAR = 2023  # OpenF1 has data from the 2023 season onwards


def choose(ask: Ask, say: Say, title: str, options: list[str]) -> int | None:
    """Show a numbered list and return the index picked, or None if the user types q."""
    say(title)
    for n, label in enumerate(options, start=1):
        say(f"{n:>3}. {label}")
    while True:
        answer = ask(f"Pick 1-{len(options)} (q to quit): ").strip().lower()
        if answer == "q":
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        say(f"Please type a number from 1 to {len(options)}, or q to quit.")


def race_label(session: dict) -> str:
    when = (session.get("date_start") or "")[:10]
    place = f"{session.get('country_name')} ({session.get('circuit_short_name')})"
    return f"{when}  {place}" if when else place


def driver_label(driver: dict) -> str:
    name = driver.get("full_name") or driver.get("name_acronym")
    return f"{name} ({driver.get('name_acronym')}, {driver.get('team_name')})"


def ask_year(ask: Ask, say: Say, this_year: int) -> int | None:
    while True:
        answer = ask(f"Which season? {FIRST_YEAR}-{this_year} [Enter for {this_year}, q to quit]: ").strip().lower()
        if answer == "q":
            return None
        if answer == "":
            return this_year
        if answer.isdigit() and FIRST_YEAR <= int(answer) <= this_year:
            return int(answer)
        say(f"Please type a year from {FIRST_YEAR} to {this_year}.")


def pick_race(fetch: Fetch, ask: Ask, say: Say, this_year: int) -> tuple[dict, dict] | None:
    """Ask for a season, race and driver. Returns (session, driver), or None to quit."""
    while True:
        year = ask_year(ask, say, this_year)
        if year is None:
            return None
        races = sorted(fetch("sessions", year=year, session_name="Race"), key=lambda s: s.get("date_start") or "")
        if races:
            break
        say(f"No races found for {year}. Try another season.")

    while True:
        picked = choose(ask, say, f"\nRaces in {year}:", [race_label(s) for s in races])
        if picked is None:
            return None
        session = races[picked]
        drivers = sorted(fetch("drivers", session_key=session["session_key"]), key=driver_label)
        if drivers:
            break
        say("No driver data for that race yet. Pick another one.")

    picked = choose(ask, say, "\nDrivers:", [driver_label(d) for d in drivers])
    return None if picked is None else (session, drivers[picked])


def explain_stop(race: DriverRace, ask: Ask, say: Say) -> None:
    laps = stop_laps(race)
    if not laps:
        say(f"{race.name} didn't make a pit stop in this race.")
        return
    lap = laps[0]
    if len(laps) > 1:
        picked = choose(ask, say, "\nWhich stop?", [f"Lap {n}" for n in laps])
        if picked is None:
            return
        lap = laps[picked]
    try:
        gap_ahead, gap_behind = auto_gaps(race, lap)
    except (OpenF1Error, ValueError):
        say("(No gap data for this race, so undercut/defence can't be judged.)")
        gap_ahead = gap_behind = None
    for line in why_pit(race.name, race.stints, lap, gap_ahead, gap_behind):
        say(line)


def explain_term(ask: Ask, say: Say) -> None:
    term = ask("Which term? (Enter to list them all): ").strip()
    if not term:
        say(", ".join(sorted(GLOSSARY)))
        return
    try:
        canonical, definition = lookup(term)
        say(f"{canonical}: {definition}")
    except KeyError as exc:
        say(exc.args[0])


def run_menu(fetch: Fetch, ask: Ask | None = None, say: Say | None = None, this_year: int | None = None) -> int:
    """Run the menu until the user quits. Returns the exit code."""
    # Look up input/print when called (not as default values), so tests can swap them out.
    ask = ask or input
    say = say or print
    say("F1 explained: pick a race and a driver, and get their race in plain English.")
    picked = pick_race(fetch, ask, say, this_year or date.today().year)
    if picked is None:
        return 0
    race = load_driver_race(fetch, *picked)

    while True:
        stops = stop_laps(race)
        if not stops:
            stop_text = "no stops"
        elif len(stops) == 1:
            stop_text = f"stop on lap {stops[0]}"
        else:
            stop_text = f"stops on laps {', '.join(map(str, stops))}"
        action = choose(ask, say, f"\nWhat would you like to know about {race.name}?", [
            "Tell me the story of their race",
            f"Why did they pit? ({stop_text})",
            "Explain an F1 term",
        ])
        if action is None:
            return 0
        say("")
        try:
            if action == 0:
                for line in explain_race(race.name, race.stints, race.pits):
                    say(line)
            elif action == 1:
                explain_stop(race, ask, say)
            else:
                explain_term(ask, say)
        except ValueError as exc:  # e.g. no stint data for this driver
            say(f"Sorry, can't explain that: {exc}")
