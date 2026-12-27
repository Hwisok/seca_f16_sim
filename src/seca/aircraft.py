"""Aircraft state and constant-speed dynamics."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

from .constants import DEG, G, M90_VT, ALT_20K


@dataclass
class Aircraft:
    n: float
    e: float
    alt: float
    psi: float
    theta: float = 0.0
    phi: float = 0.0
    Vt: float = M90_VT
    p: float = 0.0
    q: float = 0.0
    r: float = 0.0
    tgt_psi: float = 0.0
    tgt_Vt: float = M90_VT
    tgt_phi: float = 0.0
    tgt_alt: float = ALT_20K
    action: str = "NONE"
    radar_lock: bool = False
    illuminated: bool = False
    under_mr: bool = False
    under_sr: bool = False
    mr_mid: bool = False
    mr_term: bool = False
    dist: float = 1e9
    aspect: float = 0.0
    f_pole_t: float = 0.0
    aim120: int = 4
    aim9: int = 2
    last_fire: float = -100.0
    missile_in_flight: bool = False
    alive: bool = True
    name: str = ""
    coalition: str = "Blue"
    fuel: float = 7000.0
    evade_timer: float = 0.0
    oid: int = 0

    def set_action(self, code: str, enemy: Optional["Aircraft"]) -> None:
        """Map doctrine action codes to commanded turn / speed."""
        self.action = code
        self.tgt_Vt = M90_VT  # constant-speed turns

        if code == "a0" and enemy and enemy.alive:
            dx = enemy.e - self.e
            dy = enemy.n - self.n
            self.tgt_psi = math.atan2(dx, dy)
            self.tgt_phi = 0.0
        elif code == "a1":  # U_TURN
            self.tgt_psi = (self.psi + math.pi) % (2 * math.pi)
            self.tgt_phi = 60 * DEG * (1 if np.random.rand() > 0.5 else -1)
            self.evade_timer = 12.0
            print(f"    >> {self.name} U_TURN (const speed)")
        elif code == "a2" and enemy:  # F_POLE
            dx = enemy.e - self.e
            dy = enemy.n - self.n
            los = math.atan2(dx, dy)
            offset = 90 * DEG if np.random.rand() > 0.5 else -90 * DEG
            self.tgt_psi = (los + offset) % (2 * math.pi)
            self.tgt_phi = 40 * DEG
            self.f_pole_t = 12.0
            print(f"    >> {self.name} F_POLE (const speed)")
        elif code == "a3":  # TURN_90
            side = 1 if np.random.rand() > 0.5 else -1
            self.tgt_psi = (self.psi + side * 90 * DEG) % (2 * math.pi)
            self.tgt_phi = side * 55 * DEG
            self.evade_timer = 10.0
            print(f"    >> {self.name} TURN_90 (const speed)")

    def step(self, dt: float, enemy: Optional["Aircraft"]) -> None:
        """Advance rigid-body state one timestep (constant-speed coordinated turn)."""
        if not self.alive:
            return

        if self.evade_timer > 0:
            self.evade_timer -= dt
        elif self.action == "a0" and enemy and enemy.alive:
            dx = enemy.e - self.e
            dy = enemy.n - self.n
            self.tgt_psi = math.atan2(dx, dy)

        # Bank toward commanded heading / bank
        hdg_err = (self.tgt_psi - self.psi + math.pi) % (2 * math.pi) - math.pi
        des_phi = np.clip(hdg_err * 1.6, -65 * DEG, 65 * DEG)
        if abs(self.tgt_phi) > 5 * DEG and (
            self.evade_timer > 0 or self.action in ("a1", "a2", "a3")
        ):
            des_phi = self.tgt_phi

        self.p = np.clip((des_phi - self.phi) * 2.2, -1.8, 1.8)
        self.phi += self.p * dt
        self.phi = float(np.clip(self.phi, -70 * DEG, 70 * DEG))

        # Constant-speed turn: ω = g * tan(φ) / V
        self.r = G * math.tan(self.phi) / max(self.Vt, 80.0)
        self.psi = (self.psi + self.r * dt) % (2 * math.pi)

        # Speed hold
        self.Vt += np.clip(self.tgt_Vt - self.Vt, -8, 8) * 0.8 * dt
        self.Vt = float(np.clip(self.Vt, M90_VT - 15, M90_VT + 15))

        # Altitude hold (tight proportional pitch)
        alt_err = self.tgt_alt - self.alt
        self.theta = float(np.clip(alt_err * 0.0004, -3 * DEG, 3 * DEG))

        vn = self.Vt * math.cos(self.psi) * math.cos(self.theta)
        ve = self.Vt * math.sin(self.psi) * math.cos(self.theta)
        vd = self.Vt * math.sin(self.theta)

        self.n += vn * dt
        self.e += ve * dt
        self.alt -= vd * dt
        self.alt = float(np.clip(self.alt, ALT_20K - 500, ALT_20K + 500))

        self.fuel -= 1.5 * dt
        if self.f_pole_t > 0:
            self.f_pole_t -= dt
