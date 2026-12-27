"""Missile kinematics, WEZ checks, and flight update."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from .constants import DEG, NM2M, RAD

if TYPE_CHECKING:
    from .aircraft import Aircraft


@dataclass
class Missile:
    n: float
    e: float
    alt: float
    psi: float
    spd: float
    tgt: "Aircraft"
    shooter: "Aircraft"
    typ: str
    t: float = 0.0
    active: bool = True
    phase: str = "mid"
    oid: int = 0


def wez_aim120(dist: float, aspect: float, alt: float) -> bool:
    """Simplified AIM-120 weapon employment zone."""
    dnm = dist / NM2M
    asp = abs(aspect) * RAD
    fac = 1.0 - 0.35 * (asp / 180.0)
    mx = 38.0 * fac * (0.8 + 0.2 * min(alt / 10000, 1.2))
    return 2.5 < dnm < mx


def wez_aim9(dist: float, aspect: float) -> bool:
    """Simplified AIM-9 weapon employment zone."""
    dnm = dist / NM2M
    asp = abs(aspect) * RAD
    mx = 9.0 if asp > 50 else 7.0
    return 0.7 < dnm < mx


def update_missile(m: Missile, dt: float) -> str:
    """
    Advance one missile. Returns status:
      'active' | 'hit' | 'expired' | 'target_dead'
    """
    if not m.active:
        return "expired"
    if not m.tgt.alive:
        m.active = False
        m.shooter.missile_in_flight = False
        return "target_dead"

    m.t += dt
    dx = m.tgt.e - m.e
    dy = m.tgt.n - m.n
    dist = math.hypot(dx, dy)
    des = math.atan2(dx, dy)
    err = (des - m.psi + math.pi) % (2 * math.pi) - math.pi

    max_turn = 22 * DEG if m.tgt.evade_timer > 0 else 30 * DEG
    m.psi += float(np.clip(err * 2.0, -max_turn, max_turn)) * dt
    m.spd = max(m.spd - 5.5 * dt, 300.0)
    m.n += m.spd * math.cos(m.psi) * dt
    m.e += m.spd * math.sin(m.psi) * dt

    if m.t > 8:
        m.phase = "term"

    if dist < 50:
        m.active = False
        m.tgt.alive = False
        m.shooter.missile_in_flight = False
        return "hit"

    if m.t > 55 or m.spd < 320:
        m.active = False
        m.shooter.missile_in_flight = False
        return "expired"

    return "active"
