"""Command-line entry point: `f1 explain`, `f1 why-pit`, `f1 glossary`."""

from __future__ import annotations

import argparse
import sys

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


def _load_driver_data(args: argparse.Namespace):
    fetch = api.file_fetch(args.data_dir) if args.data_dir else api.http_fetch
    session = api.find_session(args.year, args.race, args.session, fetch=fetch)
    key = session["session_key"]
    driver = api.find_driver(fetch("drivers", session_key=key), args.driver)
    number = driver["driver_number"]
    stints = [Stint.from_api(s) for s in fetch("stints", session_key=key, driver_number=number)]
    pits = [Pit.from_api(p) for p in fetch("pit", session_key=key, driver_number=number)]
    name = driver.get("full_name") or driver.get("name_acronym") or str(number)
    return fetch, key, number, name, stints, pits


def _gaps(args: argparse.Namespace, fetch, key: int, number: int, stints: list[Stint]):
    """Gaps from the flags, filling any that are missing from OpenF1 `intervals`."""
    gap_ahead, gap_behind = args.gap_ahead, args.gap_behind
    if gap_ahead is not None and gap_behind is not None:
        return gap_ahead, gap_behind
    # Measure at the start of the in-lap of the matched stop, not the typed lap (which may be off by one).
    stop_lap = find_pit_transition(stints, args.lap)[0].lap_end
    try:
        laps = fetch("laps", session_key=key, driver_number=number)
        auto_ahead, auto_behind = gaps_at_lap(fetch("intervals", session_key=key), laps, number, stop_lap)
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

        fetch, key, number, name, stints, pits = _load_driver_data(args)
        if args.command == "explain":
            lines = explain_race(name, stints, pits)
        else:
            gap_ahead, gap_behind = _gaps(args, fetch, key, number, stints)
            lines = why_pit(name, stints, args.lap, gap_ahead, gap_behind)
        print("\n".join(lines))
        return 0
    except (api.OpenF1Error, ValueError, KeyError) as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
