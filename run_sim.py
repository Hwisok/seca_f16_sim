#!/usr/bin/env python3
"""CLI entry point for SECA F-16 engagement simulation."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# Allow running without installing the package
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from seca.sim import run_engagement  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SECA doctrine F-16 vs F-16 air combat simulation"
    )
    parser.add_argument(
        "--doctrine",
        type=Path,
        default=ROOT / "config" / "seca_doctrine.yaml",
        help="Path to doctrine YAML",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "output" / "engagement.acmi",
        help="Output ACMI path for Tacview",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=None,
        help="Debug CSV path (defaults to the ACMI path with a .csv extension)",
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=300.0,
        help="Simulation duration in seconds (default: 300)",
    )
    parser.add_argument(
        "--dt",
        type=float,
        default=0.2,
        help="Integration timestep in seconds (default: 0.2)",
    )
    args = parser.parse_args()

    if not args.doctrine.is_file():
        raise SystemExit(f"Doctrine file not found: {args.doctrine}")

    run_engagement(
        doctrine_path=args.doctrine,
        output_acmi=args.output,
        duration_s=args.duration,
        dt=args.dt,
        output_csv=args.output_csv,
    )


if __name__ == "__main__":
    main()
