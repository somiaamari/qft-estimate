import json
import os
import subprocess
import sys
from pathlib import Path

from qft_estimate import (
    ClassicalConfig,
    LogicalResources,
    SpaceTimeEstimate,
    compare_estimates,
    count_resources,
    estimate_classical,
    estimate_qec,
)
from qft_estimate.classical import run_sensitivity_sweep
from qft_estimate.profiles import load_profile
from qft_estimate.qec import QecConfig
from qft_estimate.workloads import ghz

ROOT = Path(__file__).resolve().parents[1]


def _resources(qubits: int = 4, gates: int = 8) -> LogicalResources:
    return LogicalResources(
        qubit_count=qubits,
        circuit_depth=max(gates, 1),
        gate_count=gates,
        one_qubit_gate_count=gates // 2,
        two_qubit_gate_count=gates - gates // 2,
        clifford_gate_count=0,
        t_gate_count=0,
        rotation_count=0,
        estimated_t_count=4,
        synthesis_eps=1e-6,
        synthesis_t_per_rotation_estimate=70,
    )


def test_classical_memory_and_runtime_scale_with_qubits_and_gates() -> None:
    config = ClassicalConfig(memory_limit_bytes=1 << 30)
    small = estimate_classical(_resources(qubits=4, gates=4), config)
    wider = estimate_classical(_resources(qubits=5, gates=4), config)
    more_gates = estimate_classical(_resources(qubits=4, gates=8), config)

    assert wider.dense_statevector_memory_bytes == 2 * small.dense_statevector_memory_bytes
    assert wider.dense_statevector_complex_operations == (
        2 * small.dense_statevector_complex_operations
    )
    assert more_gates.dense_statevector_complex_operations > (
        small.dense_statevector_complex_operations
    )
    assert more_gates.dense_statevector_runtime_seconds > (
        small.dense_statevector_runtime_seconds
    )


def test_classical_infeasibility_and_approximate_regime_are_explicit() -> None:
    limited = estimate_classical(
        _resources(qubits=12),
        ClassicalConfig(memory_limit_bytes=1024, runtime_limit_seconds=1e-6),
    )
    approximate = estimate_classical(
        _resources(qubits=12),
        ClassicalConfig(
            memory_limit_bytes=10_000,
            runtime_limit_seconds=1.0,
            complex_operations_per_second=1e15,
            mps_max_bond_dimension=2,
        ),
    )

    assert limited.dense_statevector_fits_memory is False
    assert limited.dense_statevector_feasible is False
    assert limited.dense_statevector_runtime_seconds is None
    assert limited.regime == "none"
    assert limited.sparse_exact_estimated is False
    assert limited.warnings
    assert approximate.mps_feasible is True
    assert approximate.mps_exact is False
    assert approximate.regime == "approximate_mps"
    assert any("accuracy" in warning for warning in approximate.warnings)


def test_crossover_accepts_phase2_spacetime_estimate() -> None:
    profile = load_profile(ROOT / "profiles" / "superconducting.toml")
    resources = count_resources(ghz(4))
    qec_estimate = estimate_qec(resources, profile)

    assert isinstance(qec_estimate, SpaceTimeEstimate)
    comparison = compare_estimates(
        resources,
        profile.p_phy,
        1e-6,
        ClassicalConfig(),
        qec_estimate=qec_estimate,
    )
    assert comparison.classical.dense_statevector_memory_bytes > 0
    assert comparison.resources == resources
    assert comparison.qpu_estimate == qec_estimate
    assert comparison.qpu_runtime_seconds == qec_estimate.runtime_seconds
    assert comparison.regime in {
        "classical_feasible",
        "qpu_faster_or_smaller_memory",
        "crossover_uncertain",
    }


def test_sweep_sorts_axes_and_records_unachievable_qec_points() -> None:
    profile = load_profile(ROOT / "profiles" / "superconducting.toml")
    summary = run_sensitivity_sweep(
        "ghz",
        profile,
        qubit_values=[5, 3],
        physical_error_rate_values=[1e-3, 1e-2],
        eps_values=[1e-3, 1e-6],
        classical_config=ClassicalConfig(
            memory_limit_bytes=1,
            runtime_limit_seconds=1e-6,
            mps_max_bond_dimension=1,
        ),
        qec_config=QecConfig(max_distance=3),
        logical_error_budget_values=[1e-6, 1e-8],
    )

    assert summary.qubit_values == (3, 5)
    assert summary.physical_error_rate_values == (1e-3, 1e-2)
    assert summary.logical_error_budget_values == (1e-8, 1e-6)
    assert summary.eps_values == (1e-6, 1e-3)
    assert len(summary.points) == 16
    assert summary.points[0].qubit_count == 3
    assert summary.points[0].physical_error_rate == 1e-3
    assert summary.points[0].logical_error_budget == 1e-8
    assert summary.points[0].synthesis_eps == 1e-6
    assert any(not point.qpu_feasible for point in summary.points)
    assert any(point.regime == "both_infeasible_under_assumptions" for point in summary.points)


def test_phase3_cli_compare_and_sweep_write_reports(tmp_path: Path) -> None:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    commands = [
        [
            "compare",
            "--workload",
            "ghz",
            "--qubits",
            "3",
            "--profile",
            str(ROOT / "profiles" / "superconducting.toml"),
            "--out",
            str(tmp_path),
        ],
        [
            "sweep",
            "--workload",
            "ghz",
            "--qubit-values",
            "3",
            "4",
            "--p-phy-values",
            "0.001",
            "--eps-values",
            "1e-6",
            "--error-budget-values",
            "1e-6",
            "--profile",
            str(ROOT / "profiles" / "superconducting.toml"),
            "--out",
            str(tmp_path),
        ],
    ]
    for command in commands:
        completed = subprocess.run(
            [sys.executable, "-m", "qft_estimate.cli", *command],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr

    compare = json.loads(
        (tmp_path / "ghz_superconducting_compare.json").read_text(encoding="utf-8")
    )
    sweep = json.loads(
        (tmp_path / "ghz_superconducting_sweep.json").read_text(encoding="utf-8")
    )
    assert compare["phase"] == 3
    assert compare["comparison"]["classification_basis"]
    assert compare["comparison"]["resources"]["qubit_count"] == 3
    assert (
        compare["comparison"]["qpu_estimate"]["footprint"]["physical_qubit_count"]
        > 0
    )
    assert len(sweep["sweep"]["points"]) == 2
    assert all(point["qpu_estimate"] for point in sweep["sweep"]["points"])
    assert (tmp_path / "ghz_superconducting_compare.md").is_file()
    assert (tmp_path / "ghz_superconducting_sweep.md").is_file()
