"""Command-line entry point: `f1 explain`, `f1 why-pit`, `f1 glossary`."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

from . import api
from .explain import explain_race
from .glossary import GLOSSARY, lookup
from .gaps import gaps_at_lap
from .models import Pit, Stint
from .strategy import find_pit_transition, why_pit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="f1", description="Understand F1 races in plain English.")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_race_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--year", type=int, required=True)
        p.add_argument("--race", required=True, help="country, circuit or location, e.g. Monza")
        p.add_argument("--driver", required=True, help="3-letter code (VER) or car number")
        p.add_argument("--session", default="Race", help="session name (default: Race)")
        p.add_argument("--data-dir", help="read JSON files from this folder instead of the network")

    p_explain = sub.add_parser("explain", help="tell the story of a driver's race")
    add_race_args(p_explain)

    p_pit = sub.add_parser("why-pit", help="explain why a driver pitted on a lap")
    add_race_args(p_pit)
    p_pit.add_argument("--lap", type=int, required=True)
    p_pit.add_argument("--gap-ahead", type=float, help="seconds to the car ahead (default: from OpenF1)")
    p_pit.add_argument("--gap-behind", type=float, help="seconds to the car behind (default: from OpenF1)")

    p_gloss = sub.add_parser("glossary", help="define an F1 term")
    p_gloss.add_argument("term", nargs="?", help="omit to list all terms")
    return parser


@dataclass
class _DriverRace:
    """Everything the `explain` and `why-pit` commands need about one driver in one session."""

    fetch: api.Fetch  # kept so why-pit can fetch extra data (laps, intervals) from the same source
    session_key: int
    driver_number: int
    name: str
    stints: list[Stint]
    pits: list[Pit]


def _load_driver_race(args: argparse.Namespace) -> _DriverRace:
    fetch = api.file_fetch(args.data_dir) if args.data_dir else api.http_fetch
    session = api.find_session(args.year, args.race, args.session, fetch=fetch)
    key = session["session_key"]
    driver = api.find_driver(fetch("drivers", session_key=key), args.driver)
    number = driver["driver_number"]
    return _DriverRace(
        fetch=fetch,
        session_key=key,
        driver_number=number,
        name=driver.get("full_name") or driver.get("name_acronym") or str(number),
        stints=[Stint.from_api(s) for s in fetch("stints", session_key=key, driver_number=number)],
        pits=[Pit.from_api(p) for p in fetch("pit", session_key=key, driver_number=number)],
    )


def _gaps(args: argparse.Namespace, race: _DriverRace) -> tuple[float | None, float | None]:
    """Gaps from the flags, filling any that are missing from OpenF1 `intervals`."""
    gap_ahead, gap_behind = args.gap_ahead, args.gap_behind
    if gap_ahead is not None and gap_behind is not None:
        return gap_ahead, gap_behind
    # Measure at the start of the in-lap of the matched stop, not the typed lap (which may be off by one).
    stop_lap = find_pit_transition(race.stints, args.lap)[0].lap_end
    try:
        laps = race.fetch("laps", session_key=race.session_key, driver_number=race.driver_number)
        intervals = race.fetch("intervals", session_key=race.session_key)
        auto_ahead, auto_behind = gaps_at_lap(intervals, laps, race.driver_number, stop_lap)
    except (api.OpenF1Error, ValueError) as exc:
        print(f"note: no gap data, so undercut/defence can't be judged ({exc})", file=sys.stderr)
        return gap_ahead, gap_behind
    return (
        gap_ahead if gap_ahead is not None else auto_ahead,
        gap_behind if gap_behind is not None else auto_behind,
    )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "glossary":
            if args.term:
                term, definition = lookup(args.term)
                print(f"{term}: {definition}")
            else:
                for term in sorted(GLOSSARY):
                    print(term)
            return 0

        race = _load_driver_race(args)
        if args.command == "explain":
            lines = explain_race(race.name, race.stints, race.pits)
        else:
            gap_ahead, gap_behind = _gaps(args, race)
            lines = why_pit(race.name, race.stints, args.lap, gap_ahead, gap_behind)
        print("\n".join(lines))
        return 0
    except (api.OpenF1Error, ValueError, KeyError) as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
