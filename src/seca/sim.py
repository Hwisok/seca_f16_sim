"""Main engagement simulation loop."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List

import yaml

from .acmi import ACMIWriter
from .aircraft import Aircraft
from .constants import ALT_20K, FT2M, M90_VT, NM2M, RAD
from .debug_csv import DebugCSVWriter
from .engine import DoctrineEngine
from .missile import Missile, update_missile, wez_aim120, wez_aim9


def load_doctrine(path: str | Path) -> Dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def run_engagement(
    doctrine_path: str | Path,
    output_acmi: str | Path,
    duration_s: float = 300.0,
    dt: float = 0.2,
    output_csv: str | Path | None = None,
) -> Path:
    """
    Run Blue vs Red F-16 engagement under SECA doctrine.

    Both aircraft start at 20,000 ft, Mach 0.90, head-on.
    Red and Blue both use the YAML doctrine engine.
    One missile in flight per aircraft; expired missiles disappear;
    kill ends the simulation.
    """
    doc = load_doctrine(doctrine_path)

    blue = Aircraft(
        n=-30000.0, e=0.0, alt=ALT_20K, psi=0.0, Vt=M90_VT,
        name="F-16C Blue", coalition="Blue", oid=100,
    )
    blue.tgt_psi = 0.0
    blue.tgt_Vt = M90_VT
    blue.tgt_alt = ALT_20K

    red = Aircraft(
        n=30000.0, e=1000.0, alt=ALT_20K, psi=math.pi, Vt=M90_VT,
        name="F-16C Red", coalition="Red", oid=200,
    )
    red.tgt_psi = math.pi
    red.tgt_Vt = M90_VT
    red.tgt_alt = ALT_20K

    eng_b = DoctrineEngine(doc)
    eng_r = DoctrineEngine(doc)

    acmi = ACMIWriter(output_acmi, title="SECA F-16 20kft M0.9")
    debug_csv = DebugCSVWriter(
        output_csv if output_csv is not None else Path(output_acmi).with_suffix(".csv")
    )
    acmi.add_object(100, "F-16C Blue", "Blue")
    acmi.add_object(200, "F-16C Red", "Red")

    missiles: List[Missile] = []
    next_oid = 300
    t = 0.0
    next_log = 0.0
    sim_over = False

    print("=" * 64)
    print(f"SECA F-16  |  alt={ALT_20K / FT2M:.0f} ft  |  M0.90  |  {duration_s:.0f}s")
    print(f"Blue hdg=0°  Red hdg=180°")
    print("=" * 64)

    while t <= duration_s and not sim_over:
        # Geometry + radar
        for ac, en in [(blue, red), (red, blue)]:
            if not en.alive:
                ac.dist = 1e9
                ac.radar_lock = False
                continue
            dx, dy = en.e - ac.e, en.n - ac.n
            ac.dist = math.hypot(dx, dy)
            los = math.atan2(dx, dy)
            ac.aspect = (los - ac.psi + math.pi) % (2 * math.pi) - math.pi
            ac.radar_lock = ac.dist < 90000 and abs(ac.aspect) < 60 * (math.pi / 180)
            ac.illuminated = en.radar_lock

        # Threat flags
        for ac in (blue, red):
            ac.under_mr = any(
                m.active and m.typ == "AIM120" and m.tgt is ac for m in missiles
            )
            ac.under_sr = any(
                m.active and m.typ == "AIM9" and m.tgt is ac for m in missiles
            )
            ac.mr_mid = any(
                m.active and m.typ == "AIM120" and m.tgt is ac and m.phase == "mid"
                for m in missiles
            )
            ac.mr_term = any(
                m.active and m.typ == "AIM120" and m.tgt is ac and m.phase == "term"
                for m in missiles
            )
            ac.missile_in_flight = any(
                m.active and m.shooter is ac for m in missiles
            )

        eng_b.step(blue, red)
        eng_r.step(red, blue)

        # Launch (one missile in flight at a time)
        for ac, en in [(blue, red), (red, blue)]:
            if not (ac.alive and en.alive and ac.radar_lock):
                continue
            if ac.missile_in_flight:
                continue
            if (
                ac.aim120 > 0
                and (t - ac.last_fire) > 4.0
                and wez_aim120(ac.dist, ac.aspect, ac.alt)
            ):
                ac.aim120 -= 1
                ac.last_fire = t
                ac.missile_in_flight = True
                m = Missile(
                    ac.n, ac.e, ac.alt, ac.psi, 950.0, en, ac, "AIM120", oid=next_oid
                )
                missiles.append(m)
                acmi.add_object(next_oid, "AIM-120", ac.coalition, "Weapon+Missile")
                print(
                    f"  [{t:5.1f}s] {ac.name} AIM-120 "
                    f"left={ac.aim120} {ac.dist / NM2M:.1f}NM"
                )
                next_oid += 1
            elif (
                ac.aim9 > 0
                and (t - ac.last_fire) > 2.5
                and wez_aim9(ac.dist, ac.aspect)
            ):
                ac.aim9 -= 1
                ac.last_fire = t
                ac.missile_in_flight = True
                m = Missile(
                    ac.n, ac.e, ac.alt, ac.psi, 720.0, en, ac, "AIM9", oid=next_oid
                )
                missiles.append(m)
                acmi.add_object(next_oid, "AIM-9X", ac.coalition, "Weapon+Missile")
                print(
                    f"  [{t:5.1f}s] {ac.name} AIM-9X "
                    f"left={ac.aim9} {ac.dist / NM2M:.1f}NM"
                )
                next_oid += 1

        if blue.alive:
            blue.step(dt, red)
        if red.alive:
            red.step(dt, blue)

        # Missiles
        still: List[Missile] = []
        missile_events: List[tuple[Missile, str]] = []
        for m in missiles:
            status = update_missile(m, dt)
            missile_events.append((m, status))
            if status == "hit":
                acmi.destroy(t, m.oid)
                acmi.destroy(t, m.tgt.oid)
                print(f"  [{t:5.1f}s] *** {m.typ} HIT {m.tgt.name} – END ***")
                sim_over = True
                break
            if status in ("expired", "target_dead"):
                acmi.destroy(t, m.oid)
                if status == "expired":
                    print(f"  [{t:5.1f}s] {m.typ} oid={m.oid} expired – removed")
                continue
            still.append(m)
        if not sim_over:
            missiles = still

        # ACMI log
        if t >= next_log:
            if blue.alive:
                acmi.frame(
                    t, 100, blue.n, blue.e, blue.alt,
                    blue.phi, blue.theta, blue.psi, blue.Vt,
                )
            if red.alive:
                acmi.frame(
                    t, 200, red.n, red.e, red.alt,
                    red.phi, red.theta, red.psi, red.Vt,
                )
            for m in missiles:
                if m.active:
                    acmi.frame(t, m.oid, m.n, m.e, m.alt, 0.0, 0.0, m.psi, m.spd)
            next_log += 0.5

            if int(t) % 20 == 0:
                dnm = blue.dist / NM2M if (blue.alive and red.alive) else 0.0
                print(
                    f"t={t:5.1f}s | "
                    f"B alt={blue.alt / FT2M:6.0f}ft hdg={blue.psi * RAD:5.1f} | "
                    f"R alt={red.alt / FT2M:6.0f}ft hdg={red.psi * RAD:5.1f} | "
                    f"{dnm:5.1f}NM"
                )

        debug_csv.aircraft(
            t,
            blue,
            eng_b.last_state,
            "|".join(sorted(eng_b.last_events)),
            eng_b.last_action,
            eng_b.last_next_state,
        )
        debug_csv.aircraft(
            t,
            red,
            eng_r.last_state,
            "|".join(sorted(eng_r.last_events)),
            eng_r.last_action,
            eng_r.last_next_state,
        )
        for missile, event in missile_events:
            debug_csv.missile(t, missile, event)

        t += dt

    path = acmi.save()
    debug_csv.save()
    print("=" * 64)
    print(f"Ended t={t:.1f}s  {'(kill)' if sim_over else f'(full {duration_s:.0f}s)'}")
    print("=" * 64)
    return path
