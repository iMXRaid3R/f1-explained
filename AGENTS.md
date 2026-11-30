# AGENTS.md

Instructions for AI agents and new contributors. For the history of how AI was used, see `AI_USAGE.md`.

## Purpose
`f1-explained` is a Python command-line tool that explains Formula 1 races and pit strategy in plain English for newcomers, using data from the OpenF1 API (https://openf1.org). Commands: `f1` (interactive menu, also `f1 menu`), `f1 explain`, `f1 why-pit`, `f1 glossary`.

## Setup
Uses [uv](https://docs.astral.sh/uv/); Python 3.12 is pinned in `.python-version`.
```bash
uv sync          # creates .venv, installs the project + dev group (pytest) from uv.lock
```
Add runtime dependencies with `uv add <pkg>` and dev tools with `uv add --dev <pkg>`; commit the updated `uv.lock`.

## Testing
```bash
uv run pytest -v
```
Tests must never hit the network. They use JSON fixtures in `tests/fixtures/` through `api.file_fetch`.

## File layout
- `src/f1explained/api.py`: OpenF1 access (`http_fetch` for the network, `file_fetch` for fixtures/offline), `find_session`, `find_driver`
- `src/f1explained/models.py`: `Stint` and `Pit` dataclasses parsed from API JSON (`Pit` keeps both pit-lane time and stationary time)
- `src/f1explained/explain.py`: builds the race story (`f1 explain`)
- `src/f1explained/strategy.py`: explains why a stop happened (`f1 why-pit`), including long stops (damage or a served penalty)
- `src/f1explained/pace.py`: tyre fade over a stint and the fastest lap, from `laps` lap times
- `src/f1explained/battles.py`: the rival just ahead/behind around a stop, and whether it was an undercut, overcut or cover
- `src/f1explained/race.py`: `DriverRace` and `load_driver_race` (one driver's stints, pits, race control messages, result, positions and laps), `race_story`, `stop_reasons`, `stop_laps`, `auto_gaps`; shared by the CLI commands and the menu
- `src/f1explained/conditions.py`: red flag / safety car / VSC laps from OpenF1 `race_control`, and rain laps from `weather`
- `src/f1explained/positions.py`: grid slot, places gained or lost, best position and on-track overtakes, from OpenF1 `position`, `laps` and `overtakes`
- `src/f1explained/penalties.py`: penalties, black-and-white flags and deleted lap times, read from `race_control` message text
- `src/f1explained/menu.py`: the interactive menu (`f1` with no command); talks to the user only through injected `ask`/`say` functions. `b` goes back a step (`BACK`), and `remember` caches fetches for the session
- `src/f1explained/gaps.py`: gaps to the cars ahead/behind at a lap, from OpenF1 `intervals` + `laps`
- `src/f1explained/glossary.py`: term definitions (`f1 glossary`)
- `src/f1explained/cli.py`: argparse entry point; the only module that prints or exits (apart from `menu.py`, which prints only through its `say` function)
- `tests/`: pytest suite; `tests/fixtures/`: hand-written OpenF1-shaped samples for edge cases; `tests/fixtures/<race>_<year>/`: real OpenF1 responses for four races (`tests/test_real_races.py`)
- `scripts/capture_fixtures.py`: re-saves the real-race fixtures from OpenF1 (run by hand, never from tests)

## Conventions
- Python 3.10+, type hints on public functions, standard library first (only `requests` at runtime).
- Core logic functions are pure: they take data in and return strings or lists, never print.
- Anything that fetches data takes a `fetch` function, so tests can inject `file_fetch`.
- Errors: raise `OpenF1Error` / `ValueError` / `KeyError` in library code; `cli.main` turns them into `error: ...` on stderr and exit code 1.
- Every new behavior gets a test, including at least one failure case.

### Naming and style
- PEP 8: `snake_case` functions and variables, `PascalCase` classes, `UPPER_CASE` module constants (e.g. `TYPICAL_LIFE`, `FRESH_S`).
- Private helpers start with `_` (e.g. `cli._gaps`). Keep functions short and readable over clever.
- Each module starts with a one-line docstring saying what it does; public functions get a docstring too.
- Test files are `tests/test_<module>.py`, and test names describe the behavior: `test_<what>_<expected>` (e.g. `test_lapped_car_gap_is_none`).
- Fixture files are named after the OpenF1 endpoint they stand in for (`tests/fixtures/<endpoint>.json`).
- User-facing text is plain English for F1 newcomers, and uses the driver's name or neutral wording, not "he"/"she".

### Commits
- Small commits, one logical change each; the commit history is graded.
- Subject line: imperative mood, about 50-72 characters, no trailing period (e.g. `Read why-pit gaps from OpenF1 intervals`). An area prefix is fine for docs-only commits (`README: ...`).
- Add a body when the *why* isn't obvious from the subject.
- Run `uv run pytest` before committing; never commit with failing tests.
- After significant AI help, add an entry to `AI_USAGE.md` and tick off the item in `PLAN.md`.

## Do not change
- The `fetch(endpoint, **params) -> list[dict]` signature shared by `http_fetch` and `file_fetch`.
- The CLI command names (`explain`, `why-pit`, `glossary`, `menu`), plain `f1` opening the menu, and the flags documented in `README.md`.
- Tests must stay offline, and CI (`.github/workflows/ci.yml`) must keep running `pytest` on every push to `main`.
- Do not commit secrets or API keys.

## Known data caveat
The top-level files in `tests/fixtures/` are small hand-written samples in the OpenF1 response shape (synthetic values, not real race results); use them for edge cases only. Real numbers come from `tests/fixtures/monza_2024/` (dry), `sao_paulo_2024/` (rain, red flag, DNF/DNS/DSQ) `kuala_lumpur_2026/` (safety cars, incomplete tyre data) and `las_vegas_2026/` (a front-wing stop and a served penalty), captured from OpenF1 on 2026-11-29. All four have `position`, `overtakes`, `weather`, `championship_drivers`, `meetings` and every driver's `laps` (trimmed to the six fields the code reads). Only Monza has `intervals`, trimmed to the minute before each Norris (#4) stop, so gaps for other drivers or laps are not in it.

Other things real OpenF1 data does: it answers a query with no matches with a 404 `{"detail": "No results found."}` (treated as `[]`); it allows about 30 requests a minute; `stints` can miss a stint or include a tyre change on the grid with no `pit` row; the 2026 race in Malaysia has `country_name` 'Bahrain'; `starting_grid` has nothing for race sessions (the first `position` reading is the grid instead); penalty messages have an empty `driver_number`, so the car number comes from the text; `overtakes` includes places swapped while a car is in the pit lane (filtered out using `pit` times); and a `pit` row's `date` can be nearer the pit exit than the entry.
