"""JSON and Markdown resource report generation."""

import json

from .accounting import LogicalResources
from .profiles import HardwareProfile
from .qec import SpaceTimeEstimate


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


def qec_report_data(
    workload: str,
    resources: LogicalResources,
    profile: HardwareProfile,
    estimate: SpaceTimeEstimate,
) -> dict[str, object]:
    return {
        "workload": workload,
        "resources": resources.to_dict(),
        "profile": profile.to_dict(),
        "qec": estimate.to_dict(),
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


def render_qec_markdown(data: dict[str, object]) -> str:
    resources = data["resources"]
    profile = data["profile"]
    qec = data["qec"]
    if (
        not isinstance(resources, dict)
        or not isinstance(profile, dict)
        or not isinstance(qec, dict)
    ):
        raise TypeError("QEC report data must contain resource, profile, and QEC mappings")
    footprint = qec["footprint"]
    if not isinstance(footprint, dict):
        raise TypeError("QEC report footprint must be a mapping")
    rows = [
        ("Hardware profile", profile["name"]),
        ("Physical error rate", profile["p_phy"]),
        ("Logical qubits", footprint["logical_qubits"]),
        ("Surface-code distance", footprint["code_distance"]),
        ("Encoded patches", footprint["encoded_patch_count"]),
        ("Estimated total logical error", footprint["estimated_total_logical_error"]),
        ("Target logical error budget", footprint["target_logical_error_budget"]),
        ("Data qubits", footprint["data_qubits"]),
        ("Syndrome ancilla qubits", footprint["syndrome_ancilla_qubits"]),
        ("Routing ancilla qubits", footprint["routing_ancilla_qubits"]),
        ("Magic-state factories", footprint["magic_state_factory_count"]),
        ("Magic-state factory qubits", footprint["magic_state_factory_qubits"]),
        ("Total physical qubits", footprint["physical_qubit_count"]),
        ("Logical cycles", qec["logical_cycles"]),
        ("Estimated runtime (seconds)", qec["runtime_seconds"]),
        ("Cycle time (seconds)", qec["cycle_time_seconds"]),
        ("Estimated T count", resources["estimated_t_count"]),
    ]
    if qec["decoder_latency_seconds_per_round"] is not None:
        rows.extend(
            (
                (
                    "Decoder latency per round (seconds)",
                    qec["decoder_latency_seconds_per_round"],
                ),
                ("Decoder margin (seconds)", qec["decoder_margin_seconds"]),
                ("Decoder keeps up", qec["decoder_keeps_up"]),
            )
        )
    table = "\n".join(f"| {label} | {value} |" for label, value in rows)
    assumptions = [*footprint["assumptions"], *qec["assumptions"]]
    warnings = [*footprint["warnings"], *qec["warnings"]]
    assumption_text = "\n".join(f"- {item}" for item in assumptions)
    warning_text = "\n".join(f"- {item}" for item in warnings) or "- None."
    return (
        f"# {data['workload']} QEC estimate\n\n"
        "| Metric | Value |\n| --- | ---: |\n"
        f"{table}\n\n"
        "## Assumptions\n\n"
        f"{assumption_text}\n\n"
        "## Warnings\n\n"
        f"{warning_text}\n"
    )
