"""Command-line entry point: `f1 explain`, `f1 why-pit`, `f1 glossary`."""

from __future__ import annotations

import argparse
import sys

from . import api
from .explain import explain_race
from .glossary import GLOSSARY, lookup
from .models import Pit, Stint
from .strategy import why_pit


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
    p_pit.add_argument("--gap-ahead", type=float, help="seconds to the car ahead")
    p_pit.add_argument("--gap-behind", type=float, help="seconds to the car behind")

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
    return name, stints, pits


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

        name, stints, pits = _load_driver_data(args)
        if args.command == "explain":
            lines = explain_race(name, stints, pits)
        else:
            lines = why_pit(stints, args.lap, args.gap_ahead, args.gap_behind)
        print("\n".join(lines))
        return 0
    except (api.OpenF1Error, ValueError, KeyError) as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
