"""Save real OpenF1 responses for the 2024 Italian GP into tests/fixtures/monza_2024/.

Run it once with `uv run python scripts/capture_monza_2024.py` while OpenF1 is open (no live session).
The tests then read these files offline. `intervals` for the whole race is about 3 MB, so only
the readings from the minute before each of Lando Norris's (NOR, #4) stops are kept;
that is all `gaps.py` looks at for those stops.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from f1explained.api import http_fetch
from f1explained.gaps import FRESH_S

SESSION_KEY = 9590  # 2024 Italian GP race
DRIVER = 4  # Lando Norris
OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "monza_2024"


def save(endpoint: str, rows: list[dict]) -> None:
    (OUT / f"{endpoint}.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8")
    print(f"{endpoint}: {len(rows)} rows")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    save("sessions", http_fetch("sessions", session_key=SESSION_KEY))
    save("drivers", http_fetch("drivers", session_key=SESSION_KEY))
    save("stints", http_fetch("stints", session_key=SESSION_KEY))
    save("pit", http_fetch("pit", session_key=SESSION_KEY))

    laps = http_fetch("laps", session_key=SESSION_KEY, driver_number=DRIVER)
    save("laps", laps)

    # NOR's stop laps are the last lap of each stint but the final one.
    stints = sorted(http_fetch("stints", session_key=SESSION_KEY, driver_number=DRIVER), key=lambda s: s["stint_number"])
    stop_laps = {s["lap_end"] for s in stints[:-1]}
    starts = [datetime.fromisoformat(l["date_start"]) for l in laps if l["lap_number"] in stop_laps and l["date_start"]]

    def near_a_stop(row: dict) -> bool:
        if not row.get("date"):
            return False
        at = datetime.fromisoformat(row["date"])
        return any(0 <= (start - at).total_seconds() <= FRESH_S for start in starts)

    save("intervals", [r for r in http_fetch("intervals", session_key=SESSION_KEY) if near_a_stop(r)])


if __name__ == "__main__":
    main()
