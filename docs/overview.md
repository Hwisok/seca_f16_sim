# Design overview

## Architecture

```
run_sim.py
    └── seca.sim.run_engagement()
            ├── DoctrineEngine  (YAML rules, threat priority)
            ├── Aircraft.step() (const-speed coordinated turn)
            ├── Missile update  (WEZ gate → launch → PN-ish flyout)
            ├── ACMIWriter      (Tacview 2.2)
            └── DebugCSVWriter  (per-timestep aircraft / missile state)
```

## Dynamics (simplified)

- Horizontal velocity from heading `ψ` and pitch `θ`
- Turn rate: `r = g · tan(φ) / V` (constant-speed coordinated turn)
- Altitude held near 20,000 ft with small pitch; hard clamp ±500 m
- Speed held near Mach 0.90

This is **not** a full Stevens & Lewis 6-DoF aero table implementation; it is a kinematics layer suitable for doctrine / RL research. Full 6-DoF tables can be swapped into `Aircraft.step` later.

## Missile model

- AIM-120 / AIM-9 simplified WEZ (range + aspect + altitude)
- One active missile per shooter
- Crude proportional navigation; reduced turn rate when target is evading
- Lifetime / speed floor → expire and remove from Tacview

## Extending for RL (Blue)

Suggested interfaces (future):

```python
# Blue policy
action = blue_policy.act(obs)   # e.g. bank cmd, speed cmd, fire flag
blue.apply_rl_action(action)

# Expert feedback
reward += expert_score(trajectory_segment)
```

Keep Red on `DoctrineEngine` for a stable adversarial baseline.
