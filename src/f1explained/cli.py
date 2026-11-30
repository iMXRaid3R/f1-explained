"""Command-line entry point: `f1 explain`, `f1 why-pit`, `f1 glossary`."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone

from . import api
from .glossary import GLOSSARY, lookup
from .menu import race_status, run_menu
from .race import DriverRace, auto_gaps, load_driver_race, race_story, stop_reasons
from .strategy import find_pit_transition


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="f1",
        description="Understand F1 races in plain English. Run `f1` with no command for a menu.",
    )
    sub = parser.add_subparsers(dest="command")  # no command -> interactive menu

    p_menu = sub.add_parser("menu", help="pick a race and driver from numbered lists (same as plain `f1`)")
    p_menu.add_argument("--data-dir", help="read JSON files from this folder instead of the network")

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


def _fetcher(args: argparse.Namespace) -> api.Fetch:
    data_dir = getattr(args, "data_dir", None)  # plain `f1` has no --data-dir option
    return api.file_fetch(data_dir) if data_dir else api.http_fetch


def _load_driver_race(args: argparse.Namespace) -> DriverRace:
    fetch = _fetcher(args)
    session = api.find_session(args.year, args.race, args.session, fetch=fetch)
    status = race_status(session, datetime.now(timezone.utc))
    if status == "cancelled":
        raise api.OpenF1Error("That race was cancelled, so there's nothing to explain.")
    if status == "upcoming":
        raise api.OpenF1Error(f"That race hasn't happened yet (it starts {session['date_start'][:10]}), so there's no data yet.")
    drivers = fetch("drivers", session_key=session["session_key"])
    return load_driver_race(fetch, session, api.find_driver(drivers, args.driver), drivers)


def _gaps(args: argparse.Namespace, race: DriverRace) -> tuple[float | None, float | None]:
    """Gaps from the flags, filling any that are missing from OpenF1 `intervals`."""
    gap_ahead, gap_behind = args.gap_ahead, args.gap_behind
    if gap_ahead is not None and gap_behind is not None:
        return gap_ahead, gap_behind
    # Measure at the start of the in-lap of the matched stop, not the typed lap (which may be off by one).
    stop_lap = find_pit_transition(race.stints, args.lap)[0].lap_end
    try:
        auto_ahead, auto_behind = auto_gaps(race, stop_lap)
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
        if args.command in (None, "menu"):
            return run_menu(_fetcher(args))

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
            lines = race_story(race)
        else:
            gap_ahead, gap_behind = _gaps(args, race)
            lines = stop_reasons(race, args.lap, gap_ahead, gap_behind)
        print("\n".join(lines))
        return 0
    except (api.OpenF1Error, ValueError, KeyError) as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):  # Ctrl+D / Ctrl+C in the menu: leave quietly
        print()
        return 0


if __name__ == "__main__":
    sys.exit(main())
