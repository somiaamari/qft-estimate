"""Typed hardware profile loading and validation."""

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class HardwareProfile:
    name: str
    p_phy: float
    cycle_time_us: float
    gate_time_ns: float

    def to_dict(self) -> dict[str, str | float]:
        return {
            "name": self.name,
            "p_phy": self.p_phy,
            "cycle_time_us": self.cycle_time_us,
            "gate_time_ns": self.gate_time_ns,
        }


def load_profile(path: str | Path) -> HardwareProfile:
    profile_path = Path(path)
    with profile_path.open("rb") as stream:
        data: dict[str, Any] = tomllib.load(stream)
    name = data.get("name", profile_path.stem)
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Profile name must be a non-empty string")
    values: dict[str, float] = {}
    for key in ("p_phy", "cycle_time_us", "gate_time_ns"):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Profile field {key} must be numeric")
        numeric = float(value)
        if not math.isfinite(numeric):
            raise ValueError(f"Profile field {key} must be finite")
        values[key] = numeric
    if not 0 < values["p_phy"] < 1:
        raise ValueError("p_phy must be between 0 and 1")
    if values["cycle_time_us"] <= 0 or values["gate_time_ns"] <= 0:
        raise ValueError("Profile timing values must be positive")
    return HardwareProfile(name=name.strip(), **values)
