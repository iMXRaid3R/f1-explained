# f1-explained

A command-line tool that explains Formula 1 races and pit strategy in plain English, for people who are new to the sport. It pulls race data from the free [OpenF1 API](https://openf1.org) and turns it into short, readable stories.

## What it does
- `f1` on its own: an interactive menu. Pick a season, race and driver from numbered lists, then choose what you want explained, or look up an F1 term straight away. You don't need to know race names, driver codes or lap numbers.
- `f1 explain`: tells the story of one driver's race: grid slot and starting tyres, rain, places gained or lost, each pit stop, penalties, overtakes, fastest lap, where they finished and what it meant for the championship.
- `f1 why-pit`: explains why a driver pitted on a particular lap: tyre wear, rain, a safety car or red flag, the rival they were racing (undercut, overcut or covering a rival's stop, and whether it worked), or a long stop for repairs or to serve a penalty.
- `f1 glossary`: defines common F1 terms like *undercut*, *DRS*, and *stint*.

## Installation
You need [git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/). You don't need to install Python yourself: uv downloads Python 3.12 (pinned in `.python-version`) if it isn't already there.

1. Install uv (skip this if `uv --version` already works):
   ```bash
   # Windows (PowerShell)
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   # macOS / Linux
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```
   Open a new terminal afterwards so `uv` is on your PATH.
2. Get the code and install it:
   ```bash
   git clone https://github.com/iMXRaid3R/f1-explained.git
   cd f1-explained
   uv sync
   ```
   `uv sync` creates `.venv` and installs the project and its dependencies from `uv.lock`.
3. Check it works. This runs offline on saved real data for the 2024 Italian GP:
   ```bash
   uv run f1 explain --year 2024 --race Monza --driver NOR --data-dir tests/fixtures/monza_2024
   ```
   If `uv sync` fails with "failed to hardlink" (this can happen when the folder is synced by OneDrive), run `uv sync --link-mode=copy` instead.

Run the commands below with `uv run` in front (`uv run f1 glossary`), or activate `.venv` first (`source .venv/Scripts/activate` in Git Bash, `.venv\Scripts\Activate.ps1` in PowerShell, `source .venv/bin/activate` on macOS/Linux) and use `f1` directly.

## Usage
### Interactive menu (easiest)
```bash
f1                                 # live OpenF1 data
f1 menu --data-dir tests/fixtures  # same menu, offline, on small hand-written sample data
```
Type the number of an option and press Enter. `b` goes back one step (from a driver to the driver list, then the race list, the season and the first question), and `q` (or Ctrl+C) quits. The first question lets you look up an F1 term without picking a race (option 2):
```
What would you like to do?
  1. Explore a race
  2. Explain an F1 term
Pick 1-2 (q to quit): 1

Which season? 2023-2026 [Enter for 2026, b to go back, q to quit]: 2024

Races in 2024:
  1. 2024-03-02  Bahrain (Sakhir)
  2. 2024-04-07  Japan (Suzuka)  [cancelled]
  3. 2024-09-01  Italy (Monza)
  4. 2024-12-08  United Arab Emirates (Yas Marina Circuit)
Pick 1-4 (b to go back, q to quit): 3

Drivers:
  1. Lando Norris (NOR, McLaren)
  2. Max Verstappen (VER, Red Bull Racing)
Pick 1-2 (b to go back, q to quit): 1

What would you like to know about Lando Norris?
  1. Tell me the story of their race
  2. Why did they pit? (stops on laps 14, 35)
  3. Explain an F1 term
  4. Pick another driver from this race
  5. Pick another race
Pick 1-5 (b to go back, q to quit): 2

Which stop?
  1. Lap 14
  2. Lap 35
Pick 1-2 (b to go back, q to quit): 2
Lando Norris came in from medium tyres that were 21 laps old and fitted fresh hards.
...
Defence: the car behind was 1.2s back. Pitting covers the risk of being undercut.
```

After an answer you're back at the questions for that driver, so you can choose 4 or 5 to look at someone else. The menu remembers what it has already fetched, so another driver in the same race takes 3 requests to OpenF1 instead of 11.

Races that can't be explained are marked in the list. Picking one tells you why and takes you back to the list:
- `[cancelled]`: OpenF1 lists the race but marks it cancelled (e.g. Bahrain and Saudi Arabia 2026).
- `[upcoming, no data yet]`: the race hasn't started.
- `[live now, data after the race]`: it's within OpenF1's live window (30 minutes before the start to 30 minutes after the end), and OpenF1 only shares the data with free users once that's over. While any session is live, OpenF1 won't send even the race list, so in practice you'll mostly see this tag with saved data.
- `[no data]`: you already tried it this time and OpenF1 had nothing. Past races are only checked when you pick them, since checking all of them up front would mean one extra request per race.

### Direct commands
If you already know what you want, skip the menu:
```bash
f1 explain --year 2024 --race Monza --driver NOR
f1 why-pit --year 2024 --race Monza --driver NOR --lap 14
f1 glossary undercut
f1 glossary            # list all terms
```
`--race` accepts a country, circuit, location or Grand Prix name, with or without accents (`Sao Paulo`, `Emilia Romagna Grand Prix` and `Malaysia` all work). If a country had more than one race that season (Italy in 2024: Imola and Monza), the error lists them so you can pick one. If nothing matches, the error lists the locations you can use. Grand Prix names help when a race is filed somewhere unexpected: OpenF1 lists the 2026 race in Malaysia under country 'Bahrain', but its official name ends 'IN MALAYSIA', so `--race Malaysia` finds it. `--driver` accepts a 3-letter code (`VER`) or car number. Add `--session Sprint` to explain a sprint race instead of the Grand Prix, and `--data-dir <folder>` to read saved JSON files instead of the network.

`why-pit` looks at the cars directly ahead of and behind the driver just before the stop. If one of them pitted within 4 laps, it names them and says whether the stop was an **undercut** (pitting first to get ahead on fresher tyres), an **overcut** (staying out longer), or a **cover** (pitting straight after the car behind so it can't undercut), and who came out ahead. A stop where the car sat still much longer than the race's usual stop (4+ seconds more) is explained as **serving a time penalty** if one was waiting, otherwise as likely **repairs**, such as a new front wing.

It also reads the gaps to the cars ahead and behind from OpenF1's `intervals` data at the start of the stop lap. Pass `--gap-ahead` / `--gap-behind` (seconds) to use your own numbers instead. If no gap data is available, it prints a note and explains the stop without it.

Both commands also read OpenF1's race control messages, results, positions, lap times, overtakes, weather and championship standings, so they can tell you about:
- where the driver **started on the grid**, where they were after lap 1, their place before and after each stop, when they took the lead or their best place, and where they **finished** compared with the grid,
- **penalties** (time, drive-through, stop-and-go), the **black-and-white flag** warning, and lap times **deleted for track limits**,
- **overtakes** made and suffered on track (places swapped in the pit lane don't count), the biggest pass, and the driver's **fastest lap** against the race's fastest,
- **tyre wear from real lap times**: how much slower the last laps of a stint were than the first (the typical-tyre-life guess is only used when lap times are missing),
- the laps when OpenF1's **weather station recorded rain**, also used to back up a switch to or from wet-weather tyres,
- **championship** points scored and any change of place in the standings,
- a tyre change during a **red flag** (the race was stopped, so it isn't counted as a pit stop),
- a **cheap stop** under the safety car or virtual safety car (gaps are ignored then),
- a switch between dry and **wet-weather tyres**, explained by the rain rather than by wear,
- a driver who **retired (DNF)**, **didn't start (DNS)** or was **disqualified (DSQ)**.

Stops are counted from OpenF1's pit-lane records. Its tyre data sometimes misses a stint or records a tyre change made on the grid, and the story says so when that happens.

## Examples
These outputs use real OpenF1 data saved in `tests/fixtures/` (so they work offline; drop `--data-dir` to fetch the same data live). First the dry 2024 Italian GP:

```
$ f1 explain --year 2024 --race Monza --driver NOR --data-dir tests/fixtures/monza_2024
Lando Norris started 1st on the grid, on medium tyres.
After lap 1, Lando Norris was 3rd (down 2 places).
On lap 14, Lando Norris pitted and switched to hard tyres (about 24.1s in the pit lane), ending a 14-lap stint on mediums (3rd before the stop, 8th after).
On lap 32, Lando Norris pitted and switched to hard tyres (about 24.8s in the pit lane), ending an 18-lap stint on hards (2nd before the stop, 6th after).
Overall that was a two-stop strategy.
On track, Lando Norris made 3 overtakes and was passed 3 times. The biggest was passing Charles Leclerc for 2nd on lap 31.
Lando Norris set the fastest lap of the race: 1:21.432 on lap 53.
Lando Norris had 1 lap time deleted for going outside the track limits (all four wheels over the white lines).
Lando Norris finished 3rd, down 2 places from 1st on the grid.
In the championship, Lando Norris scored 16 points (241 in total) and stayed 2nd.

$ f1 why-pit --year 2024 --race Monza --driver NOR --lap 14 --data-dir tests/fixtures/monza_2024
Lando Norris came in from medium tyres that were 14 laps old and fitted fresh hards.
Lap times on these mediums were still holding up (even 0.4s a lap quicker than early in the stint, as the fuel burned off), so this stop was a strategic choice, not forced by wear.
Undercut on Charles Leclerc, the car just ahead: Lando Norris pitted first and Charles Leclerc came in 1 lap later. It worked: Lando Norris came out ahead.
...

$ f1 why-pit --year 2024 --race Monza --driver PIA --lap 16 --data-dir tests/fixtures/monza_2024
...
Cover: Charles Leclerc, the car just behind, pitted on lap 15, so Oscar Piastri came in the next lap to stop Charles Leclerc getting ahead with fresher tyres (an undercut). It worked: Oscar Piastri stayed ahead.
...

$ f1 why-pit --year 2024 --race Monza --driver NOR --lap 32 --data-dir tests/fixtures/monza_2024
Lando Norris came in from hard tyres that were 18 laps old and fitted fresh hards.
The tyres were not close to worn out (18 of roughly 38 laps), so this stop was a strategic choice, not forced by wear.
Defence: the car behind was 0.8s back. Pitting covers the risk of being undercut.
```

The wet 2024 Sao Paulo GP, with a red flag on lap 32:

```
$ f1 explain --year 2024 --race "Sao Paulo" --driver VER --data-dir tests/fixtures/sao_paulo_2024
Max Verstappen started 17th on the grid, on intermediate tyres.
After lap 1, Max Verstappen was 11th (up 6 places).
OpenF1's weather station recorded rain on laps 1-40 and 42-51.
On lap 32, the race was stopped with a red flag and Max Verstappen changed to intermediate tyres while waiting, ending a 32-lap stint on intermediates.
Overall that was a no-stop strategy (not counting the tyre change during the red flag).
Max Verstappen took the lead on lap 43.
On track, Max Verstappen made 12 overtakes and was passed 1 time. The biggest was passing Esteban Ocon for the lead on lap 43.
Max Verstappen set the fastest lap of the race: 1:20.472 on lap 67.
Max Verstappen finished 1st, up 16 places from 17th on the grid.
In the championship, Max Verstappen scored 26 points (393 in total) and stayed 1st.

$ f1 explain --year 2024 --race "Sao Paulo" --driver PIA --data-dir tests/fixtures/sao_paulo_2024
...
On lap 29, Oscar Piastri got a 10-second time penalty for causing a collision.
...
Oscar Piastri finished 8th, the same place as on the grid.

$ f1 why-pit --year 2024 --race "Sao Paulo" --driver PER --lap 27 --data-dir tests/fixtures/sao_paulo_2024
note: no gap data, so undercut/defence can't be judged (No data file for 'laps' in tests/fixtures/sao_paulo_2024)
Sergio Perez came in from intermediate tyres that were 27 laps old and fitted fresh wets.
Heavy rain: full wet tyres clear the most water, so drivers fit them when the track is very wet. OpenF1's weather station was recording rain at the time.

$ f1 explain --year 2024 --race "Sao Paulo" --driver SAI --data-dir tests/fixtures/sao_paulo_2024
...
Carlos Sainz retired from the race after 38 laps (DNF: did not finish).
```

The 2026 Las Vegas GP, where Isack Hadjar needed a new front wing and Lewis Hamilton served a penalty in the pits:

```
$ f1 why-pit --year 2026 --race "Las Vegas" --driver HAD --lap 26 --data-dir tests/fixtures/las_vegas_2026
Isack Hadjar came in from medium tyres that were 7 laps old and fitted fresh softs.
Long stop: the car was stationary for 13.4s, when most stops in this race took about 3.4s. That usually means extra work, such as fitting a new front wing after damage, or a problem with a wheel.

$ f1 why-pit --year 2026 --race "Las Vegas" --driver HAM --lap 20 --data-dir tests/fixtures/las_vegas_2026
...
Penalty served: the 10-second time penalty from lap 17 was served at this stop. The crew has to wait 10 seconds before touching the car, so it was stationary for 13.6s.
```

```
$ f1 glossary undercut
undercut: Pitting before a rival so fresh tyres give faster laps, letting you jump ahead when they stop.
```

## Running the tests
```bash
uv run pytest -v
```
Tests run fully offline using fixtures: real OpenF1 responses for four races in `tests/fixtures/monza_2024/`, `sao_paulo_2024/`, `kuala_lumpur_2026/` and `las_vegas_2026/` (saved with `uv run python scripts/capture_fixtures.py`), plus small hand-written samples in `tests/fixtures/` for edge cases such as cancelled races and missing data.

## Known limitations
- Tyre-life figures are rough teaching heuristics, not real team models.
- Gaps are read at the moment the stop lap began; OpenF1 `intervals` exists only for races from 2023 onwards.
- Grands Prix and sprint races (`--session Sprint`) are supported; the menu lists Grands Prix only. Practice and qualifying aren't explained, and live data isn't available.
- OpenF1 allows about 30 requests a minute for free. `explain` makes 11 requests and `why-pit` makes 12 (plus one if `--race` needs the Grand Prix names), so a few commands in quick succession can hit the limit. Going over gives `error: OpenF1 refused ...: 429 ...`; wait a minute and try again.
- OpenF1's tyre data is incomplete for some races, so a stop can show up with no tyre change (the story says so).
- The grid slot is the first position OpenF1 recorded for the driver, just before the start. Positions are read at the end of each lap, so a place gained and lost within a lap isn't mentioned.
- Penalties are read from the text of race control messages, so a penalty worded in a way the tool doesn't know is left out.
- OpenF1's `overtakes` also counts places swapped while a car is in the pit lane; those are left out using each stop's time, so a real pass right next to a pit stop may be missed.
- OpenF1 doesn't say why a car pitted. Rival battles are worked out from the running order (only the cars directly ahead and behind, within 4 laps), and "repairs, such as a new front wing" is a likely reason for a long stop, not a certainty.
- OpenF1 treats a session (practice, qualifying, sprint or race) as live from 30 minutes before it starts until 30 minutes after it ends. During that time it limits all data to paying users, past races included. Network commands, including the menu, then stop with `error: OpenF1 refused 'sessions': 401 ...` followed by an explanation of this rule. Try again after the window, or use `--data-dir` with saved files (e.g. `f1 menu --data-dir tests/fixtures`).
