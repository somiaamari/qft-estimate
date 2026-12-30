"""Logical gate resource accounting."""

import math
from dataclasses import asdict, dataclass

from .ir import GateOp, LogicalCircuit


@dataclass(frozen=True)
class LogicalResources:
    qubit_count: int
    circuit_depth: int
    gate_count: int
    one_qubit_gate_count: int
    two_qubit_gate_count: int
    clifford_gate_count: int
    t_gate_count: int
    rotation_count: int
    estimated_t_count: int
    synthesis_eps: float
    synthesis_t_per_rotation_estimate: int

    def to_dict(self) -> dict[str, int | float]:
        return asdict(self)


_ONE_QUBIT = {GateOp.H, GateOp.S, GateOp.T, GateOp.TDG, GateOp.RZ, GateOp.RX, GateOp.M}
_TWO_QUBIT = {GateOp.CNOT, GateOp.CZ}
_CLIFFORD = {GateOp.H, GateOp.S, GateOp.CNOT, GateOp.CZ, GateOp.M}
_ROTATIONS = {GateOp.RZ, GateOp.RX}


def count_resources(circuit: LogicalCircuit, eps: float = 1e-6) -> LogicalResources:
    if not math.isfinite(eps) or not 0 < eps < 1:
        raise ValueError("eps must be finite and between 0 and 1")
    counts = {op: 0 for op in GateOp}
    for gate in circuit.gates:
        counts[gate.op] += 1
    rotations = sum(counts[op] for op in _ROTATIONS)
    # Planning estimate based on a Ross-Selinger-style logarithmic synthesis bound.
    t_per_rotation = math.ceil(3 * math.log2(1 / eps) + 10)
    exact_t = counts[GateOp.T] + counts[GateOp.TDG]
    return LogicalResources(
        qubit_count=circuit.width,
        circuit_depth=circuit.depth,
        gate_count=len(circuit.gates),
        one_qubit_gate_count=sum(counts[op] for op in _ONE_QUBIT),
        two_qubit_gate_count=sum(counts[op] for op in _TWO_QUBIT),
        clifford_gate_count=sum(counts[op] for op in _CLIFFORD),
        t_gate_count=exact_t,
        rotation_count=rotations,
        estimated_t_count=exact_t + rotations * t_per_rotation,
        synthesis_eps=eps,
        synthesis_t_per_rotation_estimate=t_per_rotation,
    )
