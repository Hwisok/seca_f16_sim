# SECA F-16 Air Combat Simulation

Rule-based (YAML doctrine) 1-v-1 F-16 engagement simulator with Tacview ACMI and debug CSV exports.

Designed as a research baseline: **Red** follows SECA doctrine; **Blue** can later be replaced by an RL agent (with optional expert feedback) and human-in-the-loop decisions.

## Features

- Constant-speed coordinated turns (20,000 ft, Mach 0.90)
- SECA doctrine state machine from YAML (search / track / attack / evade / defense)
- Threat-priority rule matching (missile inbound → TURN_90 / U_TURN)
- AIM-120 / AIM-9 simplified WEZ + one missile in flight per aircraft
- Expired missiles removed; kill ends simulation
- Tacview ACMI 2.2 output (`Roll|Pitch|Yaw` order)
- Per-timestep aircraft and missile state CSV output for debugging

## Project layout

```
seca_f16_sim/
├── README.md
├── requirements.txt
├── .gitignore
├── run_sim.py              # CLI entry
├── config/
│   └── seca_doctrine.yaml  # states, events, actions, rules
├── src/seca/
│   ├── __init__.py
│   ├── constants.py
│   ├── aircraft.py         # dynamics (const-speed turn)
│   ├── missile.py          # WEZ + PN-style flight
│   ├── engine.py           # doctrine FSM
│   ├── acmi.py             # Tacview writer
│   └── sim.py              # engagement loop
├── output/                 # generated .acmi and .csv (gitignored)
└── docs/
    └── overview.md
```

## Quick start

```bash
# clone
git clone <your-repo-url> seca_f16_sim
cd seca_f16_sim

# deps
pip install -r requirements.txt

# run 300 s engagement
python run_sim.py

# custom duration / paths
python run_sim.py --duration 120 --output output/test.acmi
```

The run also creates `output/engagement.csv` by default. Use `--output-csv` to
choose a different debug CSV path:

```bash
python run_sim.py --output output/test.acmi --output-csv output/test-debug.csv
```

The CSV contains one row per aircraft and active/ending missile per simulation
timestep. Aircraft rows include position, attitude, speed, doctrine `state`,
active `event` codes, selected `action`, and `next_state`; `commanded_action`
shows the aircraft's current command. Missile rows include phase and
`missile_event` lifecycle status. Open the resulting `.acmi` in
[Tacview](https://www.tacview.net/).

## Initial conditions

| Side  | Position (N, E)   | Altitude | Speed   | Heading |
|-------|-------------------|----------|---------|---------|
| Blue  | −30 km, 0         | 20,000 ft | M 0.90 | 0°      |
| Red   | +30 km, +1 km     | 20,000 ft | M 0.90 | 180°    |

## Doctrine (summary)

| ID | State   | Meaning              |
|----|---------|----------------------|
| s0 | CRUISE  | Initial              |
| s1 | SEARCH  | Looking for contact  |
| s2 | TRACK   | Radar lock / close   |
| s3 | ATTACK  | F-pole / employment  |
| s4 | EVADE   | Defensive turn       |
| s5 | DEFENSE | Under missile threat |

Events include radar lock, illumination, MR/SR missile inbound, range gates, etc.  
Actions: TRACK, U_TURN, F_POLE, TURN_90.

Edit `config/seca_doctrine.yaml` to change rules without touching Python.

## Research roadmap (not implemented here)

1. **Blue RL agent** — replace doctrine engine for Blue; keep Red rule-based
2. **Expert feedback** — preference / score signals in reward
3. **Human-in-the-loop** — manned aircraft decisions injected into the same sim loop

## License

Academic / research use. Add your preferred license before public release.

## Citation

If you use this baseline in a paper, please cite your own work and note this simulation scaffold.
