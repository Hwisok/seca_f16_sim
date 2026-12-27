"""Tacview ACMI 2.2 writer."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Optional, Set

from .constants import RAD


class ACMIWriter:
    def __init__(self, path: str | Path, title: str = "SECA F-16"):
        self.path = Path(path)
        self.lines = [
            "FileType=text/acmi/tacview",
            "FileVersion=2.2",
            "0,ReferenceTime=2026-12-27T12:00:00Z",
            "0,DataSource=SECA",
            f"0,Title={title}",
            "0,ReferenceLongitude=0.0",
            "0,ReferenceLatitude=0.0",
        ]
        self.destroyed: Set[int] = set()

    def add_object(
        self,
        oid: int,
        name: str,
        coalition: str,
        typ: str = "Air+FixedWing",
    ) -> None:
        color = "Blue" if coalition == "Blue" else "Red"
        self.lines.append(
            f"{oid},T=0|0|0,Type={typ},Name={name},"
            f"Coalition={coalition},Color={color}"
        )

    def frame(
        self,
        t: float,
        oid: int,
        n: float,
        e: float,
        alt: float,
        roll: float,
        pitch: float,
        yaw: float,
        tas: Optional[float] = None,
    ) -> None:
        if oid in self.destroyed:
            return
        lat = n / 111320.0
        lon = e / (111320.0 * max(math.cos(math.radians(lat)), 0.2))
        self.lines.append(f"#{t:.2f}")
        line = (
            f"{oid},T={lon:.8f}|{lat:.8f}|{alt:.1f}|"
            f"{(roll * RAD):.2f}|{(pitch * RAD):.2f}|{(yaw * RAD) % 360:.2f}"
        )
        if tas is not None:
            line += f",TAS={tas * 1.94384:.0f}"
        self.lines.append(line)

    def destroy(self, t: float, oid: int) -> None:
        if oid in self.destroyed:
            return
        self.destroyed.add(oid)
        self.lines.append(f"#{t:.2f}")
        self.lines.append(f"{oid},Alive=0")

    def save(self) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("\n".join(self.lines), encoding="utf-8")
        print(f"[ACMI] saved → {self.path}")
        return self.path
