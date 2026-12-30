import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

from qft_estimate.accounting import count_resources
from qft_estimate.ir import Gate, GateOp, LogicalCircuit
from qft_estimate.profiles import load_profile
from qft_estimate.workloads import ghz, ising_chain, qft

ROOT = Path(__file__).resolve().parents[1]


def test_circuit_depth_layers_disjoint_gates() -> None:
    circuit = LogicalCircuit(
        3,
        (
            Gate(GateOp.H, (0,)),
            Gate(GateOp.H, (1,)),
            Gate(GateOp.CNOT, (0, 2)),
            Gate(GateOp.RZ, (2,), 0.5),
        ),
    )
    assert circuit.width == 3
    assert circuit.depth == 3


def test_workload_counts_are_deterministic() -> None:
    assert count_resources(ghz(4)).gate_count == 4
    ising_resources = count_resources(ising_chain(3, steps=2))
    assert ising_resources.rotation_count == 10
    assert ising_resources.two_qubit_gate_count == 8
    qft_resources = count_resources(qft(2))
    assert qft_resources.qubit_count == 2
    assert qft_resources.gate_count == 10


def test_rotation_synthesis_estimate_grows_as_eps_tightens() -> None:
    circuit = ising_chain(2)
    loose = count_resources(circuit, eps=1e-3)
    tight = count_resources(circuit, eps=1e-9)
    assert tight.synthesis_t_per_rotation_estimate > loose.synthesis_t_per_rotation_estimate
    assert tight.estimated_t_count > loose.estimated_t_count
    assert tight.estimated_t_count == math.ceil(3 * math.log2(1e9) + 10) * 3


def test_profile_loader_validates_values(tmp_path: Path) -> None:
    profile = load_profile(ROOT / "profiles" / "superconducting.toml")
    assert profile.name == "superconducting"
    assert profile.p_phy == pytest.approx(1e-3)

    invalid = tmp_path / "invalid.toml"
    invalid.write_text("p_phy = 1.0\ncycle_time_us = 1\ngate_time_ns = 50\n", encoding="utf-8")
    with pytest.raises(ValueError, match="p_phy"):
        load_profile(invalid)


def test_cli_smoke_writes_json_and_markdown(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "qft_estimate.cli",
            "analyze",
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
    report_path = tmp_path / "ghz_superconducting.json"
    assert json.loads(report_path.read_text(encoding="utf-8"))["resources"]["qubit_count"] == 3
    assert (tmp_path / "ghz_superconducting.md").is_file()
