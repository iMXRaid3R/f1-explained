# f1-explained

A command-line tool that explains Formula 1 races and pit strategy in plain English, for people who are new to the sport. It pulls race data from the free [OpenF1 API](https://openf1.org) and turns it into short, readable stories.

## What it does
- `f1` on its own: an interactive menu. Pick a season, race and driver from numbered lists, then choose what you want explained. You don't need to know race names, driver codes or lap numbers.
- `f1 explain`: tells the story of one driver's race (starting tyres, each pit stop, overall strategy).
- `f1 why-pit`: explains why a driver pitted on a particular lap (tyre wear, undercut, defence).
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
3. Check it works. This runs offline on the bundled sample data:
   ```bash
   uv run f1 explain --year 2024 --race Monza --driver NOR --data-dir tests/fixtures
   ```

Run the commands below with `uv run` in front (`uv run f1 glossary`), or activate `.venv` first (`source .venv/Scripts/activate` in Git Bash, `.venv\Scripts\Activate.ps1` in PowerShell, `source .venv/bin/activate` on macOS/Linux) and use `f1` directly.

## Usage
### Interactive menu (easiest)
```bash
f1                                 # live OpenF1 data
f1 menu --data-dir tests/fixtures  # same menu, using the bundled sample data
```
Type the number of an option and press Enter; `q` (or Ctrl+C) quits:
```
Which season? 2023-2026 [Enter for 2026, q to quit]: 2024

Races in 2024:
  1. 2024-03-02  Bahrain (Sakhir)
  2. 2024-04-07  Japan (Suzuka)  [cancelled]
  3. 2024-09-01  Italy (Monza)
  4. 2024-12-08  United Arab Emirates (Yas Marina Circuit)
Pick 1-4 (q to quit): 3

Drivers:
  1. Lando Norris (NOR, McLaren)
  2. Max Verstappen (VER, Red Bull Racing)
Pick 1-2 (q to quit): 1

What would you like to know about Lando Norris?
  1. Tell me the story of their race
  2. Why did they pit? (stops on laps 14, 35)
  3. Explain an F1 term
Pick 1-3 (q to quit): 2

Which stop?
  1. Lap 14
  2. Lap 35
Pick 1-2 (q to quit): 2
Lando Norris came in from medium tyres that were 21 laps old and fitted fresh hards.
...
Defence: the car behind was 1.2s back. Pitting covers the risk of being undercut.
```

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
`--race` accepts a country, circuit, or location. `--driver` accepts a 3-letter code (`VER`) or car number. Add `--data-dir <folder>` to read saved JSON files instead of the network.

`why-pit` reads the gaps to the cars ahead and behind from OpenF1's `intervals` data at the start of the stop lap. Pass `--gap-ahead` / `--gap-behind` (seconds) to use your own numbers instead. If no gap data is available, it prints a note and explains the stop from tyre wear only.

## Examples
These outputs use real OpenF1 data for the 2024 Italian GP, saved in `tests/fixtures/monza_2024/` (so they work offline; drop `--data-dir` to fetch the same data live):

```
$ f1 explain --year 2024 --race Monza --driver NOR --data-dir tests/fixtures/monza_2024
Lando Norris started the race on medium tyres.
On lap 14, Lando Norris pitted and switched to hard tyres (about 24.1s in the pit lane), ending a 14-lap stint on mediums.
On lap 32, Lando Norris pitted and switched to hard tyres (about 24.8s in the pit lane), ending an 18-lap stint on hards.
Overall that was a two-stop strategy.

$ f1 why-pit --year 2024 --race Monza --driver NOR --lap 14 --data-dir tests/fixtures/monza_2024
Lando Norris came in from medium tyres that were 14 laps old and fitted fresh hards.
The tyres were not close to worn out (14 of roughly 28 laps), so this stop was a strategic choice, not forced by wear.
Undercut: the car ahead was only 1.0s away. ...

$ f1 why-pit --year 2024 --race Monza --driver NOR --lap 32 --data-dir tests/fixtures/monza_2024
Lando Norris came in from hard tyres that were 18 laps old and fitted fresh hards.
The tyres were not close to worn out (18 of roughly 38 laps), so this stop was a strategic choice, not forced by wear.
Defence: the car behind was 0.8s back. Pitting covers the risk of being undercut.

$ f1 glossary undercut
undercut: Pitting before a rival so fresh tyres give faster laps, letting you jump ahead when they stop.
```

## Running the tests
```bash
uv run pytest -v
```
Tests run fully offline using fixtures: real OpenF1 responses for the 2024 Italian GP in `tests/fixtures/monza_2024/` (saved with `uv run python scripts/capture_monza_2024.py`), plus small hand-written samples in `tests/fixtures/` for edge cases such as cancelled races and missing data.

## Known limitations
- Tyre-life figures are rough teaching heuristics, not real team models.
- Gaps are read at the moment the stop lap began; OpenF1 `intervals` exists only for races from 2023 onwards.
- Only race sessions with stint and pit data are supported; live data is not.
- OpenF1 treats a session (practice, qualifying, sprint or race) as live from 30 minutes before it starts until 30 minutes after it ends. During that time it limits all data to paying users, past races included. Network commands, including the menu, then stop with `error: OpenF1 refused 'sessions': 401 ...` followed by an explanation of this rule. Try again after the window, or use `--data-dir` with saved files (e.g. `f1 menu --data-dir tests/fixtures`).
