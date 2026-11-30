# AI Usage

This is a backward-looking, honest log. Update it as you go, not at the end.

## Tools used
- Claude (chat): brainstormed the project idea, planned the structure, drafted the first scaffold.
- Claude Code (CLI): read through the project, added the `http_fetch` error-handling tests, and switched the tooling to uv.

## Where AI helped
- Chose the project scope (`explain` + `why-pit` + `glossary`) and the offline-testable design (injectable `fetch`).
- Drafted the initial modules, tests, CI workflow, and docs.
- 2026-11-29, Claude Code: asked for tests of `http_fetch` error handling. It added 5 tests that swap in a fake `requests.get` with pytest's `monkeypatch` (success, connection error, HTTP error, bad JSON, non-list response).
- 2026-11-29, Claude Code: asked to make the project use uv. It moved the pytest dev dependency to a `[dependency-groups]` table (so plain `uv sync` installs it), pinned Python 3.12 in `.python-version`, committed `uv.lock`, switched CI to `astral-sh/setup-uv`, and updated the README/AGENTS setup steps.
- 2026-11-29, Claude Code: asked to use real gap data. It added `gaps.py` (the latest `intervals` reading per driver at the start of the stop lap, from `laps`), synthetic `laps.json`/`intervals.json` fixtures, and 8 tests. `--gap-ahead`/`--gap-behind` still override.
- 2026-11-29, Claude Code: asked to handle bad input. It first ran the CLI on deliberately broken data files: a `null` field and a JSON object instead of a list crashed with Python tracebacks, and other cases gave vague errors like `error: lap_start`. It fixed `models.py`, `api.py` and `gaps.py` and added 11 tests, then checked that 9 of them fail on the old code. The other 2 test parsing that already worked.
- 2026-11-29, Claude Code: asked to make the tool easier for newcomers. It added an interactive numbered menu (`menu.py`; plain `f1` opens it) that lists the season's races, the drivers and the pit stops. It first moved shared loading code into `race.py`. The menu takes `ask`/`say` functions, so 10 tests drive it with scripted answers.
- 2026-11-29, Claude Code: asked to handle upcoming races and mark races with no data. It tags races as upcoming or live from OpenF1's `date_start`/`date_end` (with an injectable `now` so tests are fixed in time). Past races with no data are only marked `[no data]` after you try one, because checking every race up front would mean ~24 extra requests. 5 tests added.
- 2026-11-29, Claude Code: asked to save real OpenF1 data as fixtures. It wrote `scripts/capture_monza_2024.py`, which saves the 2024 Italian GP responses into `tests/fixtures/monza_2024/` and trims `intervals` from ~20,000 rows to the 514 in the minute before each Norris stop (what `gaps.py` reads), and added 5 tests with the real numbers. It kept the synthetic fixtures for edge cases rather than replacing them, since the menu tests need a cancelled race and a race with no data.
- 2026-11-29, Claude Code: asked to try a wet race (2024 Sao Paulo GP) and the 2026 race in Malaysia. It ran the commands on real OpenF1 data and found the problems listed below. It fixed them: `conditions.py` reads red flags, safety cars and VSCs from `race_control`; the story reads `session_result` for DNF/DNS/DSQ and counts stops from pit-lane records; why-pit explains rain and cheap safety-car stops. It also saved both races as real fixtures and added 27 tests.
- 2026-11-29, Claude Code: asked to check the README against actual behavior. It installed from a fresh clone, replayed the menu transcript, and ran every documented command and flag live and offline. It fixed one bug and several out-of-date README lines (below).
- 2026-11-29, Claude Code: asked to offer F1 terms earlier in the menu and to add grid position, position changes and penalties to the race story. It added a first menu question (race or term), `positions.py` and `penalties.py`, captured `position` and `laps` for the three real races, and added 22 tests.
- 2026-11-29, Claude Code: asked to explain more behind pit stops (damage like Hadjar's front wing in Las Vegas, racing a rival, undercuts, overcuts and covering a rival's stop). OpenF1 has no reason for a stop, so it worked these out from the data: `battles.py` finds the car directly ahead or behind before the stop and compares places after both stops; an unusually long stationary time (`stop_duration`) marks repairs or a served penalty. It captured Las Vegas 2026 and added 21 tests.
- 2026-11-29, Claude Code: asked to let the menu go back to another driver or race instead of quitting. It split the menu into a season, race and driver step with `b` to go back, added 'Pick another driver' / 'Pick another race', and noticed that every driver switch re-downloaded the whole race (8 requests, against OpenF1's 30 a minute), so it added a small cache. 7 tests added.
- 2026-11-29, Claude Code: asked what else OpenF1 offers, then to add all five suggestions (lap times, overtakes, championship standings, weather, meeting names). It recaptured the four real races with the new endpoints, added `pace.py`, overtake and rain helpers, Grand Prix name matching, and grouped `why_pit`'s and `explain_race`'s growing argument lists into `StopContext` and `StoryData`. 24 tests added.

## Where AI was wrong or needed fixing
*(Fill this in honestly. Examples to look for: invented API fields, wrong pit-lap matching, over-confident strategy claims.)*
- The original `http_fetch` passed any JSON on unchecked, so an OpenF1 error object (a dict such as `{"detail": ...}`) was treated as data. Claude Code found this while writing the tests, and it now raises `OpenF1Error`.
- `gaps.py` was written while OpenF1 was blocking past-session data (a live session was on), so the `intervals`/`laps` field names and the guess that the leader has `gap_to_leader` 0 come from OpenF1's docs, not a real response. Needs checking.
- First run against real OpenF1 data (2024 Italian GP and the 2026 season) once the live lock lifted. The field names Claude Code had taken from the docs all matched, and so did the guess that the leader's `gap_to_leader` is 0. But real `full_name` is 'Lando NORRIS' (surname in capitals), the story said 'a 18-lap stint', and two 2026 races are marked `is_cancelled`, a field the code didn't know about. None of these showed up with the hand-written fixtures. All three are fixed, with tests.
- Claude Code's first `[live now]` label used only the race's exact start and end times. I checked OpenF1's docs and found it counts 30 minutes before and after as live, so a race that had just ended would have been offered, and then failed with a raw 401. Claude Code also hadn't realised that during the lock OpenF1 won't send even the race list, so the label is mostly seen with saved data. Fixed by using the 30-minute margin and adding a plain-English explanation to 401 errors.
- The menu first used `ask=input` as a default argument. Python binds that when the module loads, so tests that replaced `input` still read real stdin and failed ("reading from stdin while output is captured"). The failing tests caught it, and the fix was to look up `input`/`print` when the function runs.
- When switching CI to uv, Claude Code wrote `astral-sh/setup-uv@v10`, but that action only publishes full version tags, so the first CI run failed with "unable to find version `v10`". Fixed by pinning `@v10.4.0`.
- Real data from a wet, chaotic race broke assumptions that held at dry Monza, none of which the hand-written fixtures could show:
  - OpenF1 answers an empty query with a 404, not `[]`, so drivers with no pit stops crashed `explain`.
  - The 23-minute red-flag stoppage at Sao Paulo was told as "1409.3s in the pit lane".
  - Switching to full wets was explained as tyre wear and an undercut, when it was rain.
  - Sainz's story read as if he finished; Stroll and Albon never started.
  - In Malaysia, OpenF1's `stints` missed two of Verstappen's three stops and showed tyre changes on the grid as stops, so the story gave the wrong laps.
  - `--race Malaysia` found nothing because OpenF1 files that race as the Bahrain Grand Prix, and `Sao Paulo` didn't match 'São Paulo'.
  - Running all those commands hit OpenF1's 30-requests-a-minute limit, which showed as a raw 429 error.
  - Claude Code first queried driver #1 for Verstappen in 2026, but Verstappen races as #3 that year, so the raw data looked like it contradicted the tool. Checking the `drivers` list sorted it out.
- The README said `--race` accepts a country, but Claude Code's original `find_session` returned the first match, so `--race Italy` in 2024 silently explained Imola instead of Monza (and the United States had three races). Found by running the README's claims one by one; it now lists the matching races and asks you to pick one.
- For the story additions, Claude Code first tried OpenF1's `starting_grid` endpoint, which has nothing for race sessions. It checked that each driver's first `position` reading matched the real grid in all three races before using that instead.
- Its first "best position" used every position reading, so Bortoleto (Malaysia 2026) "ran as high as 2nd" from a reading that lasted under a minute while other cars were in the pits. It now only uses end-of-lap positions. That one happens to be a real end of lap, so it still shows.
- Checking the new stories on real data also showed an older bug: one pit stop could be matched to two quick tyre changes, so Bortoleto's lap-2 stop was told twice.
- Claude Code's first commit of the story changes also included the new fixture files but not the capture-script change that made them. It split them into two commits before pushing, each passing the tests on its own.
- Claude Code's first long-stop check called every long stop "likely damage". On real Las Vegas data, Hamilton's 13.6s stop was actually serving a 10-second penalty given on lap 17, so it now checks for an unserved time penalty first.
- Its first rival check found "battles" in Malaysia's chaotic first laps, where cars changed tyres on the grid; stops with no completed lap before them are now skipped. It also listed two different "cars behind" for one stop; now it keeps the one whose stop was closest.
- The incident message for Hadjar's contact with Russell was only posted 5 laps after his front-wing stop, so the tool can't link the two. It says "likely repairs" from the long stop alone.
- Its first overtake count used OpenF1's `overtakes` as is, giving Norris 10 passes made and 13 suffered at a dry Monza. Most were places swapped while one car was in the pit lane, so it now leaves those out (3 and 3). The first version of that filter then hid Verstappen's real pass on Ocon for the lead in Sao Paulo, because red-flag 'stops' last over 20 minutes; it now only counts the first minute of a stop.
- Known to verify: the tyre-life numbers (now only a fallback when lap times are missing) in `strategy.py` are teaching heuristics, not real team data.
- Checked: OpenF1 field names now match real responses (2024 Italian GP fixtures). Real `pit` rows also carry `lane_duration` and `stop_duration` (often `null`), which the code doesn't use yet.

## What I would change
*(Fill in at the end.)*

## Understanding check
I read and can explain every file in `src/`. *(Only keep this line once it is true.)*
