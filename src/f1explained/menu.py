"""Interactive menu (`f1` with no command): pick a year, race and driver from numbered
lists instead of having to know race names, driver codes and lap numbers. Typing b goes
back a step (driver -> race -> season -> start), so you can explore another driver or race.

`ask` and `say` default to input() and print(), and tests pass in fakes, so the whole
menu can be tested with scripted answers. That makes this the one module besides cli.py
that talks to the user, and only through those two functions."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Callable

from .api import LIVE_MARGIN_MIN, Fetch, OpenF1Error, meeting_names
from .glossary import GLOSSARY, lookup
from .race import DriverRace, auto_gaps, driver_name, load_driver_race, race_story, stop_laps, stop_reasons

Ask = Callable[[str], str]
Say = Callable[[str], None]

FIRST_YEAR = 2023  # OpenF1 has data from the 2023 season onwards

# Returned instead of a choice when the user wants to go back a step, or to another race.
BACK = "back"
ANOTHER_RACE = "another race"


def choose(ask: Ask, say: Say, title: str, options: list[str], back: bool = False) -> int | str | None:
    """Show a numbered list and return the index picked, None if the user types q, or
    BACK if they type b (only offered when `back` is True)."""
    say(title)
    for n, label in enumerate(options, start=1):
        say(f"{n:>3}. {label}")
    keys = "b to go back, q to quit" if back else "q to quit"
    while True:
        answer = ask(f"Pick 1-{len(options)} ({keys}): ").strip().lower()
        if answer == "q":
            return None
        if back and answer == "b":
            return BACK
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        say(f"Please type a number from 1 to {len(options)}, or {keys.replace(', ', ' or ')}.")


def _when(value: str | None) -> datetime | None:
    """Parse an OpenF1 date like '2024-09-01T13:00:00+00:00'; None if missing or unreadable."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def race_status(session: dict, now: datetime) -> str | None:
    """'cancelled', 'upcoming', 'live' or None (finished), using OpenF1's idea of live: from
    LIVE_MARGIN_MIN minutes before the start until LIVE_MARGIN_MIN minutes after the end."""
    if session.get("is_cancelled"):
        return "cancelled"
    start, end = _when(session.get("date_start")), _when(session.get("date_end"))
    if start is None:
        return None
    margin = timedelta(minutes=LIVE_MARGIN_MIN)
    if now < start - margin:
        return "upcoming"
    if now < (end or start) + margin:  # no end time: assume at least the margin after the start
        return "live"
    return None


# Shown after a race in the list, and explained if the user picks it anyway.
TAGS = {"cancelled": "[cancelled]", "upcoming": "[upcoming, no data yet]", "live": "[live now, data after the race]", "no data": "[no data]"}


def race_label(session: dict, status: str | None = None, meeting: dict | None = None) -> str:
    """'2024-09-01  Italian Grand Prix (Monza)', or the country instead of the Grand Prix name
    if the `meeting` isn't known."""
    when = (session.get("date_start") or "")[:10]
    title = (meeting or {}).get("meeting_name") or session.get("country_name")
    place = f"{title} ({session.get('circuit_short_name')})"
    label = f"{when}  {place}" if when else place
    return f"{label}  {TAGS[status]}" if status else label


def driver_label(driver: dict) -> str:
    return f"{driver_name(driver)} ({driver.get('name_acronym')}, {driver.get('team_name')})"


def ask_year(ask: Ask, say: Say, this_year: int) -> int | str | None:
    """The season typed, None to quit, or BACK to return to the first question."""
    while True:
        answer = ask(f"Which season? {FIRST_YEAR}-{this_year} [Enter for {this_year}, b to go back, q to quit]: ").strip().lower()
        if answer == "q":
            return None
        if answer == "b":
            return BACK
        if answer == "":
            return this_year
        if answer.isdigit() and FIRST_YEAR <= int(answer) <= this_year:
            return int(answer)
        say(f"Please type a year from {FIRST_YEAR} to {this_year}.")


def pick_season(fetch: Fetch, ask: Ask, say: Say, now: datetime) -> tuple[int, list[dict]] | str | None:
    """Ask for a season with races in it. Returns (year, its races by date), None to quit, or BACK."""
    while True:
        year = ask_year(ask, say, now.year)
        if year is None or year == BACK:
            return year
        races = sorted(fetch("sessions", year=year, session_name="Race"), key=lambda s: s.get("date_start") or "")
        if races:
            return year, races
        say(f"No races found for {year}. Try another season.")


def pick_session(fetch: Fetch, ask: Ask, say: Say, now: datetime, year: int, races: list[dict], no_data: set[int]) -> tuple[dict, list[dict]] | str | None:
    """Ask for a race that has data. Returns (session, its drivers), None to quit, or BACK.

    Upcoming/live comes from the race dates. "No data" is only known once someone picks the
    race (checking every race up front would mean one extra request per race), so `no_data`
    remembers those for as long as this season's list is in use."""
    meetings = meeting_names(year, fetch)  # Grand Prix names for the list; one request, remembered
    while True:
        statuses = [race_status(s, now) or ("no data" if s["session_key"] in no_data else None) for s in races]
        labels = [race_label(s, st, meetings.get(s.get("meeting_key"))) for s, st in zip(races, statuses)]
        picked = choose(ask, say, f"\nRaces in {year}:", labels, back=True)
        if picked is None or picked == BACK:
            return picked
        session, status = races[picked], statuses[picked]
        if status == "cancelled":
            say("That race was cancelled, so there's nothing to explain. Pick another race.")
            continue
        if status == "upcoming":
            say(f"That race hasn't happened yet (it starts {session['date_start'][:10]}), "
                "so there's no data to explain. Pick another race.")
            continue
        if status == "live":
            say(f"That race is live right now (OpenF1 counts {LIVE_MARGIN_MIN} minutes before and after a "
                "session as live). Free users get its data once that's over. Pick another race.")
            continue
        drivers = sorted(fetch("drivers", session_key=session["session_key"]), key=driver_label)
        if drivers:
            return session, drivers
        no_data.add(session["session_key"])
        say("OpenF1 has no data for that race, so there's nothing to explain. Pick another race.")


def explain_stop(race: DriverRace, ask: Ask, say: Say) -> None:
    laps = stop_laps(race)
    if not laps:
        say(f"{race.name} didn't make a pit stop in this race.")
        return
    lap = laps[0]
    if len(laps) > 1:
        picked = choose(ask, say, "\nWhich stop?", [f"Lap {n}" for n in laps], back=True)
        if picked is None or picked == BACK:
            return
        lap = laps[picked]
    try:
        gap_ahead, gap_behind = auto_gaps(race, lap)
    except (OpenF1Error, ValueError):
        say("(No gap data for this race, so undercut/defence can't be judged.)")
        gap_ahead = gap_behind = None
    for line in stop_reasons(race, lap, gap_ahead, gap_behind):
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


def ask_about(race: DriverRace, ask: Ask, say: Say) -> str | None:
    """Answer questions about one driver's race until the user moves on.

    Returns BACK for another driver in this race, ANOTHER_RACE, or None to quit."""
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
            "Pick another driver from this race",
            "Pick another race",
        ], back=True)
        if action is None or action == BACK:
            return action
        if action == 3:
            return BACK
        if action == 4:
            return ANOTHER_RACE
        say("")
        try:
            if action == 0:
                for line in race_story(race):
                    say(line)
            elif action == 1:
                explain_stop(race, ask, say)
            else:
                explain_term(ask, say)
        except ValueError as exc:  # e.g. no stint data for this driver
            say(f"Sorry, can't explain that: {exc}")


def explore(fetch: Fetch, ask: Ask, say: Say, now: datetime) -> str | None:
    """Season -> race -> driver -> questions. Each loop is one step; BACK from a step goes
    to the loop around it. Returns BACK to go to the first question, or None to quit."""
    while True:  # season
        season = pick_season(fetch, ask, say, now)
        if season is None or season == BACK:
            return season
        year, races = season
        no_data: set[int] = set()
        while True:  # race
            picked = pick_session(fetch, ask, say, now, year, races, no_data)
            if picked is None:
                return None
            if picked == BACK:
                break  # back to the season question
            session, drivers = picked
            while True:  # driver
                choice = choose(ask, say, "\nDrivers:", [driver_label(d) for d in drivers], back=True)
                if choice is None:
                    return None
                if choice == BACK:
                    break  # back to the race list
                race = load_driver_race(fetch, session, drivers[choice], drivers)
                next_step = ask_about(race, ask, say)
                if next_step is None:
                    return None
                if next_step == ANOTHER_RACE:
                    break  # the race list again
                # BACK: the driver list again


def remember(fetch: Fetch) -> Fetch:
    """Wrap `fetch` so the same request is only made once. Moving between drivers in one
    race then reuses the race-wide data (pit stops, positions, race control) instead of
    asking OpenF1 again, which helps stay under its 30-requests-a-minute limit."""
    answers: dict[tuple, list] = {}

    def remembering_fetch(endpoint: str, **params) -> list:
        key = (endpoint, tuple(sorted(params.items())))
        if key not in answers:
            answers[key] = fetch(endpoint, **params)  # errors aren't stored, so a retry asks again
        return answers[key]

    return remembering_fetch


def run_menu(fetch: Fetch, ask: Ask | None = None, say: Say | None = None, now: datetime | None = None) -> int:
    """Run the menu until the user quits. Returns the exit code.

    `now` decides which races count as upcoming or live; tests pass a fixed time."""
    # Look up input/print when called (not as default values), so tests can swap them out.
    ask = ask or input
    say = say or print
    fetch = remember(fetch)
    say("F1 explained: pick a race and a driver, and get their race in plain English.")
    while True:
        # Terms come first too, so you can look one up without picking a race and driver.
        start = choose(ask, say, "\nWhat would you like to do?", ["Explore a race", "Explain an F1 term"])
        if start is None:
            return 0
        if start == 1:
            say("")
            explain_term(ask, say)
            continue
        if explore(fetch, ask, say, now or datetime.now(timezone.utc)) is None:
            return 0
        # BACK from the season question: show the first question again
