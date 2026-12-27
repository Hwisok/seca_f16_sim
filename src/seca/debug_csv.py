"""CSV export of per-timestep simulation state for debugging."""

from __future__ import annotations

import csv
from pathlib import Path

from .aircraft import Aircraft
from .constants import RAD
from .missile import Missile


FIELDS = [
    "time_s",
    "entity_type",
    "oid",
    "name",
    "coalition",
    "state",
    "event",
    "action",
    "next_state",
    "commanded_action",
    "north_m",
    "east_m",
    "altitude_m",
    "heading_deg",
    "roll_deg",
    "pitch_deg",
    "speed_mps",
    "distance_m",
    "aspect_deg",
    "radar_lock",
    "illuminated",
    "under_mr",
    "under_sr",
    "mr_mid",
    "mr_term",
    "alive",
    "aim120_remaining",
    "aim9_remaining",
    "missile_phase",
    "missile_age_s",
    "missile_active",
    "shooter",
    "target",
    "missile_event",
]


class DebugCSVWriter:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.rows: list[dict[str, object]] = []

    def aircraft(
        self,
        t: float,
        ac: Aircraft,
        state: str,
        event: str,
        action: str,
        next_state: str,
    ) -> None:
        self.rows.append(
            {
                "time_s": t,
                "entity_type": "aircraft",
                "oid": ac.oid,
                "name": ac.name,
                "coalition": ac.coalition,
                "state": state,
                "event": event,
                "action": action,
                "next_state": next_state,
                "commanded_action": ac.action,
                "north_m": ac.n,
                "east_m": ac.e,
                "altitude_m": ac.alt,
                "heading_deg": ac.psi * RAD,
                "roll_deg": ac.phi * RAD,
                "pitch_deg": ac.theta * RAD,
                "speed_mps": ac.Vt,
                "distance_m": ac.dist,
                "aspect_deg": ac.aspect * RAD,
                "radar_lock": ac.radar_lock,
                "illuminated": ac.illuminated,
                "under_mr": ac.under_mr,
                "under_sr": ac.under_sr,
                "mr_mid": ac.mr_mid,
                "mr_term": ac.mr_term,
                "alive": ac.alive,
                "aim120_remaining": ac.aim120,
                "aim9_remaining": ac.aim9,
            }
        )

    def missile(self, t: float, missile: Missile, event: str) -> None:
        self.rows.append(
            {
                "time_s": t,
                "entity_type": "missile",
                "oid": missile.oid,
                "name": missile.typ,
                "coalition": missile.shooter.coalition,
                "north_m": missile.n,
                "east_m": missile.e,
                "altitude_m": missile.alt,
                "heading_deg": missile.psi * RAD,
                "speed_mps": missile.spd,
                "missile_phase": missile.phase,
                "missile_age_s": missile.t,
                "missile_active": missile.active,
                "shooter": missile.shooter.name,
                "target": missile.tgt.name,
                "missile_event": event,
            }
        )

    def save(self) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8", newline="") as output:
            writer: csv.DictWriter[str] = csv.DictWriter(output, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)
        print(f"[CSV] saved → {self.path}")
        return self.path
