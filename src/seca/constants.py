"""Shared physical and unit constants."""

import math

DEG = math.pi / 180.0
RAD = 180.0 / math.pi
NM2M = 1852.0
FT2M = 0.3048
G = 9.80665

# ISA approx at 20,000 ft
A_20K = 316.0          # m/s, speed of sound
M90_VT = 0.90 * A_20K  # ~284.4 m/s
ALT_20K = 20000.0 * FT2M  # ~6096 m
