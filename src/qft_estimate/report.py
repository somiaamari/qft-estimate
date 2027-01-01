"""JSON and Markdown resource report generation."""

import json

from .accounting import LogicalResources
from .classical import CrossoverPoint, SweepSummary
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


def comparison_report_data(
    workload: str,
    resources: LogicalResources,
    profile: HardwareProfile,
    comparison: CrossoverPoint,
) -> dict[str, object]:
    return {
        "phase": 3,
        "workload": workload,
        "resources": resources.to_dict(),
        "profile": profile.to_dict(),
        "comparison": comparison.to_dict(),
    }


def sweep_report_data(
    summary: SweepSummary,
    profile: HardwareProfile,
) -> dict[str, object]:
    return {
        "phase": 3,
        "workload": summary.workload,
        "profile": profile.to_dict(),
        "sweep": summary.to_dict(),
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


def render_comparison_markdown(data: dict[str, object]) -> str:
    resources = data["resources"]
    profile = data["profile"]
    comparison = data["comparison"]
    if (
        not isinstance(resources, dict)
        or not isinstance(profile, dict)
        or not isinstance(comparison, dict)
    ):
        raise TypeError("Comparison report data must contain resource, profile, and comparison mappings")
    classical = comparison["classical"]
    if not isinstance(classical, dict):
        raise TypeError("Comparison report classical estimate must be a mapping")
    qpu_estimate = comparison["qpu_estimate"]
    qpu_footprint: dict[str, object] | None = None
    if isinstance(qpu_estimate, dict):
        footprint = qpu_estimate["footprint"]
        if not isinstance(footprint, dict):
            raise TypeError("Comparison report QPU footprint must be a mapping")
        qpu_footprint = footprint
    rows = [
        ("Hardware profile", profile["name"]),
        ("Physical error rate", comparison["physical_error_rate"]),
        ("Logical error budget", comparison["logical_error_budget"]),
        ("Synthesis epsilon", comparison["synthesis_eps"]),
        ("Logical qubits", resources["qubit_count"]),
        ("Estimated T count", resources["estimated_t_count"]),
        ("Crossover regime", comparison["regime"]),
        ("Classification basis", comparison["classification_basis"]),
        ("Classical regime", classical["regime"]),
        ("Classical memory limit (bytes)", classical["memory_limit_bytes"]),
        ("Classical runtime limit (seconds)", classical["runtime_limit_seconds"]),
        ("Complex operations per second", classical["complex_operations_per_second"]),
        ("Dense statevector memory (bytes)", classical["dense_statevector_memory_bytes"]),
        ("Dense statevector runtime (seconds)", classical["dense_statevector_runtime_seconds"]),
        ("Dense statevector feasible", classical["dense_statevector_feasible"]),
        ("MPS bond dimension", classical["mps_bond_dimension"]),
        ("MPS exact", classical["mps_exact"]),
        ("MPS runtime (seconds)", classical["mps_runtime_seconds"]),
        ("MPS feasible", classical["mps_feasible"]),
        ("QPU runtime (seconds)", comparison["qpu_runtime_seconds"]),
        ("QPU physical qubits", comparison["qpu_physical_qubit_count"]),
        ("QPU feasible", comparison["qpu_feasible"]),
        ("Sparse exact estimate", classical["sparse_exact_status"]),
    ]
    if qpu_footprint is not None:
        rows.insert(
            -1,
            ("QPU surface-code distance", qpu_footprint["code_distance"]),
        )
    table = "\n".join(f"| {label} | {value} |" for label, value in rows)
    assumptions = [*classical["assumptions"]]
    warnings = [*classical["warnings"]]
    if isinstance(qpu_estimate, dict):
        assumptions.extend(qpu_estimate["assumptions"])
        warnings.extend(qpu_estimate["warnings"])
    if comparison["qpu_failure_reason"]:
        warnings.append(comparison["qpu_failure_reason"])
    assumption_text = "\n".join(f"- {item}" for item in assumptions)
    warning_text = "\n".join(f"- {item}" for item in warnings) or "- None."
    return (
        f"# {data['workload']} classical/QPU comparison\n\n"
        "| Metric | Value |\n| --- | ---: |\n"
        f"{table}\n\n"
        "## Assumptions\n\n"
        f"{assumption_text}\n\n"
        "## Warnings\n\n"
        f"{warning_text}\n"
    )


def render_sweep_markdown(data: dict[str, object]) -> str:
    sweep = data["sweep"]
    profile = data["profile"]
    if not isinstance(sweep, dict) or not isinstance(profile, dict):
        raise TypeError("Sweep report data must contain sweep and profile mappings")
    points = sweep["points"]
    if not isinstance(points, (list, tuple)):
        raise TypeError("Sweep report points must be a list")
    rows: list[str] = []
    for point in points:
        if not isinstance(point, dict):
            raise TypeError("Sweep point must be a mapping")
        classical = point["classical"]
        if not isinstance(classical, dict):
            raise TypeError("Sweep point classical estimate must be a mapping")
        rows.append(
            "| {qubit_count} | {physical_error_rate:.6g} | {logical_error_budget:.6g} "
            "| {synthesis_eps:.6g} "
            "| {estimated_t_count} | {regime} | {classical_regime} | {qpu_runtime} |".format(
                **point,
                classical_regime=classical["regime"],
                qpu_runtime=point["qpu_runtime_seconds"],
            )
        )
    table_rows = "\n".join(rows)
    return (
        f"# {sweep['workload']} sensitivity sweep\n\n"
        f"Profile: **{profile['name']}**. Points are ordered by "
        f"{sweep['point_order']}.\n\n"
        "| Qubits | Physical error rate | Logical error budget | Synthesis epsilon | Estimated T count "
        "| Crossover regime | Classical regime | QPU runtime (seconds) |\n"
        "| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |\n"
        f"{table_rows}\n"
    )
