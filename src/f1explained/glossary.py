"""Beginner-friendly definitions of common F1 terms."""

from __future__ import annotations

import difflib

GLOSSARY = {
    "undercut": "Pitting before a rival so fresh tyres give faster laps, letting you jump ahead when they stop.",
    "overcut": "Staying out longer than a rival, hoping clear track and lighter fuel beat their fresh-tyre advantage.",
    "drs": "Drag Reduction System: a flap on the rear wing that opens in set zones to help a car within one second of the one ahead.",
    "stint": "A run of laps on one set of tyres between pit stops.",
    "compound": "The tyre rubber type: soft (fast, wears quickly), medium, or hard (slow, lasts longest). Wet-weather tyres are intermediates and full wets.",
    "degradation": "How much a tyre loses grip as it wears. Often shortened to 'deg'.",
    "pit stop": "A visit to the pit lane to change tyres, usually taking about 2-3 seconds stationary and 20+ seconds including the pit lane.",
    "safety car": "A car that leads the field at reduced speed after an incident, bunching the cars up. Teams often pit under it for cheap stops.",
    "vsc": "Virtual Safety Car: all drivers must slow to a set delta time without a physical car on track.",
    "box": "Radio call meaning 'come into the pits'.",
    "slipstream": "Following closely behind another car to use its wake for less drag and more speed.",
    "red flag": "The race is stopped, usually after a crash or heavy rain. Cars wait in the pit lane and may change tyres for free before the restart.",
    "intermediate": "A wet-weather tyre (green) with shallow grooves, for a damp track or light rain. Full wets (blue) have deeper grooves for heavy rain.",
    "dnf": "Did Not Finish: the driver retired from the race, for example after a crash or a car failure. DNS means Did Not Start, DSQ means disqualified.",
    "parc ferme": "Rules that lock a car's setup from qualifying onwards so teams can't make big changes before the race.",
}

ALIASES = {"tire": "compound", "tyre": "compound", "deg": "degradation", "pit": "pit stop", "virtual safety car": "vsc", "pitstop": "pit stop", "inter": "intermediate", "inters": "intermediate", "wet": "intermediate", "dns": "dnf", "dsq": "dnf"}


def lookup(term: str) -> tuple[str, str]:
    """Return (canonical term, definition) or raise KeyError with suggestions."""
    key = term.strip().lower()
    key = ALIASES.get(key, key)
    if key in GLOSSARY:
        return key, GLOSSARY[key]
    close = difflib.get_close_matches(key, GLOSSARY.keys(), n=3)
    hint = f" Did you mean: {', '.join(close)}?" if close else ""
    raise KeyError(f"Unknown term '{term}'.{hint}")
