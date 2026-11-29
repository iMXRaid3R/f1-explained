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

## Next (ordered by rubric risk)
- [ ] Functionality: try the menu against the real API (check real `date_start`/`date_end` for upcoming races, long driver lists, sprint weekends)
- [ ] Functionality: run every command against the real API for one real race; fix any field-name mismatches
- [ ] Functionality: capture that race's responses and replace the synthetic fixtures
- [ ] Functionality: check the `intervals`/`laps` field names and the leader's `gap_to_leader` value in the real data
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
