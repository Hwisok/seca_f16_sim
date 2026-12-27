"""YAML doctrine state machine with threat-priority matching."""

from __future__ import annotations

from typing import Any, Dict, List, Set

from .aircraft import Aircraft


class DoctrineEngine:
    """Rule-based SECA doctrine engine."""

    def __init__(self, doc: Dict[str, Any]):
        self.rules: List[Dict[str, Any]] = doc["rules"]
        self.state: str = doc["simulation"].get("initial_state", "s0")
        self.last_state = self.state
        self.last_events: Set[str] = set()
        self.last_action = "NONE"
        self.last_next_state = self.state

    def events(self, ac: Aircraft, en: Aircraft) -> Set[str]:
        active: Set[str] = set()
        if ac.radar_lock:
            active.add("e0")
        if ac.illuminated:
            active.update(["e1", "e2"])
        if ac.under_sr:
            active.add("e3")
        if ac.under_mr:
            active.add("e4")
        if ac.mr_mid:
            active.add("e5")
        if ac.mr_term:
            active.add("e6")
        if ac.dist < 25000:
            active.add("e7")
        if ac.dist < 12000:
            active.add("e8")
        if not en.alive:
            active.add("e9")
        if ac.f_pole_t <= 0 and ac.action == "a2":
            active.add("e10")
        return active

    def match(self, expr: str, active: Set[str]) -> bool:
        expr = expr.strip().lower()
        if expr == "any":
            return True
        if expr == "none":
            return len(active) == 0
        for code in [
            "e0", "e1", "e2", "e3", "e4", "e5",
            "e6", "e7", "e8", "e9", "e10",
        ]:
            expr = expr.replace(code, "True" if code in active else "False")
        expr = (
            expr.replace("and", " and ")
            .replace("or", " or ")
            .replace("not", " not ")
        )
        try:
            return bool(eval(expr))  # noqa: S307 – controlled doctrine DSL
        except Exception:
            return False

    def step(self, ac: Aircraft, en: Aircraft) -> str:
        """Evaluate rules; threat events (e3/e4) take priority."""
        active = self.events(ac, en)
        act = "NONE"
        old = self.state

        threat, other = [], []
        for r in self.rules:
            if r["state"] != self.state:
                continue
            ev = str(r["event"]).lower()
            if "e3" in ev or "e4" in ev:
                threat.append(r)
            else:
                other.append(r)

        matched = None
        for r in threat + other:
            if self.match(str(r["event"]), active):
                matched = r
                break

        if matched:
            act = matched.get("action", "NONE")
            self.state = matched.get("next_state", self.state)

        self.last_state = old
        self.last_events = active
        self.last_action = act
        self.last_next_state = self.state

        if self.state != old:
            print(
                f"    [{ac.name}] {old}→{self.state} "
                f"act={act} ev={sorted(active)}"
            )
        if act and str(act).lower() != "none":
            ac.set_action(act, en)
        return act
