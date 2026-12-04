# Plan

Requirements: https://bgreenwell.github.io/is4010-website/project.html
(35 pts: functionality 10, code quality 8, tests 7, README 5, CI 5; plus `AGENTS.md`, `AI_USAGE.md`, commit history.)
Due: the Sunday before exam week, 11:59 PM. Submit the public repo link on Canvas.

## Done
- [x] Repo scaffold, packaging, CI workflow
- [x] `f1 explain`, `f1 why-pit`, `f1 glossary` working against fixtures
- [x] `why-pit` reads gaps from OpenF1 `intervals` (flags still override); 35 tests
- [x] Switched setup, tests and CI to uv (`uv sync`, `uv run pytest`, committed `uv.lock`)
- [x] Test `http_fetch` error handling (fake `requests.get` via `monkeypatch`); non-list responses now raise `OpenF1Error`

- [x] Interactive menu: plain `f1` (or `f1 menu`) picks season, race, driver and stop from numbered lists
- [x] Menu marks races `[upcoming, no data yet]` / `[live now, ...]` from their dates, and `[no data]` once tried; picking one explains why
- [x] Live window matches OpenF1 (30 min before start to 30 min after end); a 401 now explains the live lock; 63 tests

## Next: test against the real OpenF1 API (top priority, functionality = 10 pts)
Do this when no F1 session is live: OpenF1 locks free access from 30 min before a session
starts until 30 min after it ends. Quick check (a JSON list means it's open, `{"detail": ...}` means locked):
`curl "https://api.openf1.org/v1/sessions?year=2024&session_name=Race&circuit_short_name=Monza"`

First real run: 2026-11-29 evening, 2024 Italian GP (session 9590) and the 2026 season. Results noted per item.
- [x] Menu: `uv run f1`, pick 2024 → check the race list (about 24 races, in date order, sensible names)
- [x] Menu: pick the current season → 25 races in date order, Abu Dhabi `[upcoming, no data yet]`, real sessions have `date_end`. Found 2 `is_cancelled` races (Bahrain, Saudi Arabia 2026) → now tagged `[cancelled]`
- [x] Menu: pick a real race and driver → story, then "Why did they pit?" for each stop; check the stop laps look right
- [x] Direct commands: `explain` and `why-pit` (laps 14 and 32, no gap flags) work on Monza 2024. Fixed: names came out as 'Lando NORRIS' (real `full_name` capitalises the surname) and 'a 18-lap stint'
- [x] Field names: all match. Confirm `stints` (`stint_number`, `lap_start`, `lap_end`, `compound`, `tyre_age_at_start`), `pit` (`lap_number`, `pit_duration`), `laps` (`date_start`), `intervals` (`date`, `gap_to_leader`, `interval`)
- [x] Gaps: the leader has `gap_to_leader` 0.0 and `interval` 0.0, as `gaps.py` assumes. Some rows have `null` (99 gaps, 185 intervals in the race), treated as no gap
- [x] Gaps: lapped cars give `"+1 LAP"` (2,138 rows), handled. Readings arrive about every 4s per car; NOR at lap 14 was 0.86-1.0s behind the car ahead and 3.7s off the leader, which looks right
- [x] Speed: whole-race `intervals` is 20,444 rows / 2.9 MB / ~2s; `explain` takes ~2.3s. Fine. How long does `why-pit` take? (`intervals` is fetched for the whole race, maybe tens of thousands of rows)
- [x] Edge cases: tried the wet 2024 Sao Paulo GP (session 9636) and the 2026 race in Malaysia (11731). Found and fixed: a 404 'No results found' for empty answers (crashed on Stroll/Albon), red-flag tyre changes told as 23-minute stops, rain stops explained by wear, no DNF/DNS/DSQ, accents ('Sao Paulo'), Malaysia filed as 'Bahrain', stints missing from OpenF1's tyre data, raw 429 rate-limit errors. Real fixtures for both races; 99 tests. Sprint sessions are named `Sprint`, so the menu lists only Grands Prix (fine)
- [x] Fix anything that doesn't match, with a test for each fix (names, a/an, cancelled)
- [x] Save that race's real responses: `tests/fixtures/monza_2024/` (via `scripts/capture_fixtures.py`, first called `capture_monza_2024.py`; `intervals` trimmed to the minute before NOR's stops, ~150 KB). Kept the synthetic files for edge cases instead of replacing them. 5 tests in `test_real_races.py`; README examples now real; 72 tests
- [x] Record what was wrong in `AI_USAGE.md` (the field names came from OpenF1's docs, not real responses)

## Then (ordered by rubric risk)
- [x] Bad input: clear errors for missing/null/bad fields, invalid or non-list data files, and OpenF1 refusals (shows OpenF1's reason); bad `intervals` rows are skipped; 46 tests
- [x] README: real clone URL, how to install uv, note on OpenF1 blocking past data during live sessions
- [x] README: reviewed every claim against actual behavior (fresh clone + `uv sync`, menu transcript, every command and flag, live and offline). Fixed: `--race Italy` silently picked Imola over Monza (now asks which), request count (6/8, not 'about 6'), undocumented `--session`, outdated why-pit summary and limitation line, install check now uses real data, OneDrive hardlink tip for `uv sync`
- [x] AGENTS.md: add naming and commit-message conventions
- [x] Code quality: `why-pit` says "He came in"; use neutral wording
- [x] Code quality: `cli._load_driver_data` (six-value tuple) replaced by `_load_driver_race` returning a `_DriverRace` dataclass
- [x] AI_USAGE.md: rewritten as paragraphs (drafted by Claude Code 2026-12-04, for me to check it says what I mean); placeholders gone; says how each mistake was caught; "What I would do differently" filled in
- [X] Understanding check: be able to explain every line in `src/` and `tests/` (mine to do; tick it, and add the line back to AI_USAGE.md, once it's true)
- [x] Final checks (2026-12-04): 177 tests pass locally, Actions green on `main` at the last push, repo is public
- [X] Submit the repo link on Canvas (https://github.com/iMXRaid3R/f1-explained)

- [x] Menu: F1 terms available from the first question, without picking a race and driver
- [x] Story: grid slot, position after lap 1 and around each stop, took the lead / best place, finish vs grid, penalties, black-and-white flags, deleted lap times (`positions.py`, `penalties.py`); 123 tests
- [x] why-pit: named rival battles (undercut / overcut / cover, and whether it worked), long stops explained as a served penalty or likely damage (`battles.py`); Las Vegas 2026 fixture; 144 tests
- [x] Menu: `b` goes back a step, and 'Pick another driver' / 'Pick another race' options, so exploring doesn't need a restart; fetches are remembered (3 requests per extra driver instead of 8); 151 tests
- [x] More OpenF1 data: real tyre fade and fastest lap from lap times (`pace.py`), on-track overtakes, rain laps from `weather`, championship points and place, Grand Prix names in `--race` and the menu; 175 tests

## Stretch
- [x] `--session` documented in the README (`--session Sprint`, checked live) and more glossary terms (red flag, intermediate, DNF)
- [x] Safety car / VSC / red flag detection from race control messages (`conditions.py`)
- [ ] Live mode (not doing: needs paid OpenF1 access)
