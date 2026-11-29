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

Nothing below has been run against real data yet; every result so far comes from the synthetic fixtures.
- [ ] Menu: `uv run f1`, pick 2024 → check the race list (about 24 races, in date order, sensible names)
- [ ] Menu: pick the current season → past races untagged, next race `[upcoming, no data yet]`; confirm real sessions have `date_end`
- [ ] Menu: pick a real race and driver → story, then "Why did they pit?" for each stop; check the stop laps look right
- [ ] Direct commands: `uv run f1 explain --year 2024 --race Monza --driver NOR`, and `why-pit` on one of his real stop laps (no gap flags)
- [ ] Field names: confirm `stints` (`stint_number`, `lap_start`, `lap_end`, `compound`, `tyre_age_at_start`), `pit` (`lap_number`, `pit_duration`), `laps` (`date_start`), `intervals` (`date`, `gap_to_leader`, `interval`)
- [ ] Gaps: does the race leader have `gap_to_leader` 0 or `null`? (`gaps.py` assumes 0; if `null`, the leader never gets a gap behind)
- [ ] Gaps: lapped cars give text like `"+1 LAP"`? Gap numbers look believable against the race?
- [ ] Speed: how long does `why-pit` take? (`intervals` is fetched for the whole race, maybe tens of thousands of rows)
- [ ] Edge cases: a sprint weekend (only `Race` sessions are listed), a wet race (`INTERMEDIATE`/`WET`), a driver who retired early
- [ ] Fix anything that doesn't match, with a test for each fix
- [ ] Save that race's real responses into `tests/fixtures/`, replacing the synthetic samples, and update tests/README numbers
- [ ] Record what was wrong in `AI_USAGE.md` (the field names came from OpenF1's docs, not real responses)

## Then (ordered by rubric risk)
- [x] Bad input: clear errors for missing/null/bad fields, invalid or non-list data files, and OpenF1 refusals (shows OpenF1's reason); bad `intervals` rows are skipped; 46 tests
- [x] README: real clone URL, how to install uv, note on OpenF1 blocking past data during live sessions
- [ ] README: review every claim against actual behavior (after the real-data check)
- [x] AGENTS.md: add naming and commit-message conventions
- [x] Code quality: `why-pit` says "He came in"; use neutral wording
- [x] Code quality: `cli._load_driver_data` (six-value tuple) replaced by `_load_driver_race` returning a `_DriverRace` dataclass
- [ ] AI_USAGE.md: rewrite in my own words; remove placeholders; add how each mistake was caught; fill in "What I would change"
- [ ] Understanding check: be able to explain every line in `src/` and `tests/`
- [ ] Final: tests pass locally, Actions green on `main`, submit repo link on Canvas

## Stretch
- [ ] Add `--session` demo and more glossary terms
- [ ] Safety car / VSC detection from race control messages
- [ ] Live mode (requires paid OpenF1 access)
