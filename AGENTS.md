# AGENTS.md

Instructions for AI agents and new contributors. For the history of how AI was used, see `AI_USAGE.md`.

## Purpose
`f1-explained` is a Python command-line tool that explains Formula 1 races and pit strategy in plain English for newcomers, using data from the OpenF1 API (https://openf1.org). Commands: `f1 explain`, `f1 why-pit`, `f1 glossary`.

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
- `src/f1explained/models.py`: `Stint` and `Pit` dataclasses parsed from API JSON
- `src/f1explained/explain.py`: builds the race story (`f1 explain`)
- `src/f1explained/strategy.py`: explains why a stop happened (`f1 why-pit`)
- `src/f1explained/gaps.py`: gaps to the cars ahead/behind at a lap, from OpenF1 `intervals` + `laps`
- `src/f1explained/glossary.py`: term definitions (`f1 glossary`)
- `src/f1explained/cli.py`: argparse entry point; the only module that prints or exits
- `tests/`: pytest suite; `tests/fixtures/`: sample OpenF1-shaped JSON

## Conventions
- Python 3.10+, type hints on public functions, standard library first (only `requests` at runtime).
- Core logic functions are pure: they take data in and return strings or lists, never print.
- Anything that fetches data takes a `fetch` function, so tests can inject `file_fetch`.
- Errors: raise `OpenF1Error` / `ValueError` / `KeyError` in library code; `cli.main` turns them into `error: ...` on stderr and exit code 1.
- Every new behavior gets a test, including at least one failure case.

## Do not change
- The `fetch(endpoint, **params) -> list[dict]` signature shared by `http_fetch` and `file_fetch`.
- The CLI command names (`explain`, `why-pit`, `glossary`) and flags documented in `README.md`.
- Tests must stay offline, and CI (`.github/workflows/ci.yml`) must keep running `pytest` on every push to `main`.
- Do not commit secrets or API keys.

## Known data caveat
The fixtures in `tests/fixtures/` are small hand-written samples in the OpenF1 response shape (synthetic values, not real race results). Replace or supplement them with real captured responses before presenting numbers as real.
