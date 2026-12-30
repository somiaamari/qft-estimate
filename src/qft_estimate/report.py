"""JSON and Markdown resource report generation."""

import json

from .accounting import LogicalResources
from .profiles import HardwareProfile


def report_data(
    workload: str,
    resources: LogicalResources,
    profile: HardwareProfile,
) -> dict[str, object]:
    return {
        "workload": workload,
        "resources": resources.to_dict(),
        "profile": profile.to_dict(),
    }


def render_json(data: dict[str, object]) -> str:
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def render_markdown(data: dict[str, object]) -> str:
    resources = data["resources"]
    profile = data["profile"]
    if not isinstance(resources, dict) or not isinstance(profile, dict):
        raise TypeError("Report data must contain resource and profile mappings")
    rows = [
        ("Workload", data["workload"]),
        ("Hardware profile", profile["name"]),
        ("Qubits", resources["qubit_count"]),
        ("Circuit depth", resources["circuit_depth"]),
        ("Total gates", resources["gate_count"]),
        ("One-qubit gates", resources["one_qubit_gate_count"]),
        ("Two-qubit gates", resources["two_qubit_gate_count"]),
        ("Clifford gates", resources["clifford_gate_count"]),
        ("Exact T/Tdg gates", resources["t_gate_count"]),
        ("Rotations", resources["rotation_count"]),
        ("Estimated T count", resources["estimated_t_count"]),
        ("Synthesis epsilon", resources["synthesis_eps"]),
    ]
    table = "\n".join(f"| {label} | {value} |" for label, value in rows)
    return (
        f"# {data['workload']} resource estimate\n\n"
        "| Metric | Value |\n| --- | ---: |\n"
        f"{table}\n\n"
        "Profile parameters are recorded for context; they are not applied to these "
        "logical resource counts.\n"
    )
