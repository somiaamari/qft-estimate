"""Parameterized logical workload builders."""

import math

from .ir import Gate, GateOp, LogicalCircuit


def ising_chain(
    qubits: int,
    steps: int = 1,
    coupling: float = 1.0,
    field: float = 1.0,
    time: float = 1.0,
) -> LogicalCircuit:
    if qubits < 1 or steps < 1:
        raise ValueError("qubits and steps must be positive")
    if not all(math.isfinite(value) for value in (coupling, field, time)):
        raise ValueError("Ising parameters must be finite")
    gates: list[Gate] = []
    dt = time / steps
    for _ in range(steps):
        for qubit in range(qubits - 1):
            gates.extend(
                (
                    Gate(GateOp.CNOT, (qubit, qubit + 1)),
                    Gate(GateOp.RZ, (qubit + 1,), 2 * coupling * dt),
                    Gate(GateOp.CNOT, (qubit, qubit + 1)),
                )
            )
        gates.extend(
            Gate(GateOp.RX, (qubit,), 2 * field * dt) for qubit in range(qubits)
        )
    return LogicalCircuit(qubits, tuple(gates))


def qft(qubits: int) -> LogicalCircuit:
    if qubits < 1:
        raise ValueError("qubits must be positive")
    gates: list[Gate] = []
    for target in range(qubits):
        gates.append(Gate(GateOp.H, (target,)))
        for control in range(target + 1, qubits):
            angle = math.pi / (2 ** (control - target))
            gates.extend(
                (
                    Gate(GateOp.RZ, (control,), angle / 2),
                    Gate(GateOp.RZ, (target,), angle / 2),
                    Gate(GateOp.CNOT, (control, target)),
                    Gate(GateOp.RZ, (target,), -angle / 2),
                    Gate(GateOp.CNOT, (control, target)),
                )
            )
    for left in range(qubits // 2):
        right = qubits - left - 1
        gates.extend(
            (
                Gate(GateOp.CNOT, (left, right)),
                Gate(GateOp.CNOT, (right, left)),
                Gate(GateOp.CNOT, (left, right)),
            )
        )
    return LogicalCircuit(qubits, tuple(gates))


def ghz(qubits: int) -> LogicalCircuit:
    if qubits < 1:
        raise ValueError("qubits must be positive")
    gates = [Gate(GateOp.H, (0,))]
    gates.extend(Gate(GateOp.CNOT, (qubit - 1, qubit)) for qubit in range(1, qubits))
    return LogicalCircuit(qubits, tuple(gates))
