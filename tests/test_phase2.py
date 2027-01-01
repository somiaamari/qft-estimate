import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from qft_estimate.accounting import LogicalResources
from qft_estimate.profiles import HardwareProfile, load_profile
from qft_estimate.qec import QecConfig, estimate_qec, select_code_distance

ROOT = Path(__file__).resolve().parents[1]


def _resources(
    qubits: int = 4,
    depth: int = 10,
    estimated_t_count: int = 20,
) -> LogicalResources:
    return LogicalResources(
        qubit_count=qubits,
        circuit_depth=depth,
        gate_count=depth,
        one_qubit_gate_count=0,
        two_qubit_gate_count=0,
        clifford_gate_count=0,
        t_gate_count=0,
        rotation_count=0,
        estimated_t_count=estimated_t_count,
        synthesis_eps=1e-6,
        synthesis_t_per_rotation_estimate=70,
    )


def test_distance_is_odd_and_increases_with_tighter_budget_and_noise() -> None:
    resources = _resources()
    baseline = select_code_distance(resources, 1e-3)
    tighter_budget = select_code_distance(
        resources, 1e-3, QecConfig(logical_error_budget=1e-9)
    )
    higher_noise = select_code_distance(resources, 1.5e-3)

    assert baseline >= 3 and baseline % 2 == 1
    assert tighter_budget >= baseline
    assert higher_noise > baseline


def test_factory_count_and_runtime_scale_with_work_and_hardware_time() -> None:
    profile = load_profile(ROOT / "profiles" / "superconducting.toml")
    resources = _resources()
    more_t_gates = _resources(estimated_t_count=80)
    more_depth = _resources(depth=20)
    slower_profile = HardwareProfile(
        name=profile.name,
        p_phy=profile.p_phy,
        cycle_time_us=profile.cycle_time_us * 2,
        gate_time_ns=profile.gate_time_ns,
    )
    baseline = estimate_qec(resources, profile)

    assert estimate_qec(more_t_gates, profile).footprint.magic_state_factory_count > (
        baseline.footprint.magic_state_factory_count
    )
    assert estimate_qec(more_t_gates, profile).footprint.physical_qubit_count > (
        baseline.footprint.physical_qubit_count
    )
    assert estimate_qec(more_depth, profile).runtime_seconds > baseline.runtime_seconds
    assert estimate_qec(resources, slower_profile).runtime_seconds == pytest.approx(
        baseline.runtime_seconds * 2
    )


def test_invalid_and_unachievable_budgets_are_rejected() -> None:
    with pytest.raises(ValueError, match="logical_error_budget"):
        QecConfig(logical_error_budget=0)
    with pytest.raises(ValueError, match="below.*threshold"):
        select_code_distance(_resources(), 1e-2)
    with pytest.raises(ValueError, match="unachievable logical error budget"):
        select_code_distance(
            _resources(),
            1e-3,
            QecConfig(logical_error_budget=1e-12, max_distance=3),
        )


def test_decoder_timing_warning_is_explicit() -> None:
    profile = load_profile(ROOT / "profiles" / "superconducting.toml")
    estimate = estimate_qec(_resources(), profile, decoder_latency_us=2.0)

    assert estimate.decoder_keeps_up is False
    assert estimate.decoder_margin_seconds == pytest.approx(-1e-6)
    assert estimate.warnings


def test_qec_cli_writes_json_and_markdown(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "qft_estimate.cli",
            "qec",
            "--workload",
            "ghz",
            "--qubits",
            "3",
            "--profile",
            str(ROOT / "profiles" / "superconducting.toml"),
            "--out",
            str(tmp_path),
        ],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    report_path = tmp_path / "ghz_superconducting_qec.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["qec"]["footprint"]["code_distance"] % 2 == 1
    assert (tmp_path / "ghz_superconducting_qec.md").is_file()
