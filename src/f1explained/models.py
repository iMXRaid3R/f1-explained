"""Small data classes parsed from OpenF1 JSON."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Stint:
    driver_number: int
    number: int
    lap_start: int
    lap_end: int | None
    compound: str
    tyre_age_at_start: int = 0

    @property
    def laps(self) -> int | None:
        """Number of laps in the stint, or None if the stint is still open."""
        if self.lap_end is None:
            return None
        return self.lap_end - self.lap_start + 1

    @classmethod
    def from_api(cls, d: dict) -> "Stint":
        return cls(
            driver_number=int(d["driver_number"]),
            number=int(d["stint_number"]),
            lap_start=int(d["lap_start"]),
            lap_end=int(d["lap_end"]) if d.get("lap_end") is not None else None,
            compound=str(d.get("compound") or "UNKNOWN").upper(),
            tyre_age_at_start=int(d.get("tyre_age_at_start") or 0),
        )


@dataclass(frozen=True)
class Pit:
    driver_number: int
    lap: int
    duration: float | None

    @classmethod
    def from_api(cls, d: dict) -> "Pit":
        dur = d.get("pit_duration")
        return cls(
            driver_number=int(d["driver_number"]),
            lap=int(d["lap_number"]),
            duration=float(dur) if dur is not None else None,
        )
