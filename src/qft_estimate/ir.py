"""Minimal logical circuit representation for resource estimation."""

from dataclasses import dataclass
from enum import Enum
import math


class GateOp(str, Enum):
    H = "H"
    S = "S"
    CNOT = "CNOT"
    CZ = "CZ"
    T = "T"
    TDG = "Tdg"
    RZ = "RZ"
    RX = "RX"
    M = "M"


@dataclass(frozen=True)
class Gate:
    op: GateOp
    targets: tuple[int, ...]
    angle: float | None = None

    def __post_init__(self) -> None:
        expected = 2 if self.op in {GateOp.CNOT, GateOp.CZ} else 1
        if len(self.targets) != expected:
            raise ValueError(f"{self.op.value} requires {expected} target(s)")
        if any(not isinstance(target, int) or isinstance(target, bool) for target in self.targets):
            raise ValueError("Qubit indices must be integers")
        if any(target < 0 for target in self.targets):
            raise ValueError("Qubit indices must be non-negative")
        if len(set(self.targets)) != len(self.targets):
            raise ValueError("A gate cannot target the same qubit more than once")
        if self.op in {GateOp.RZ, GateOp.RX}:
            if self.angle is None:
                raise ValueError(f"{self.op.value} requires an angle")
            if not math.isfinite(self.angle):
                raise ValueError(f"{self.op.value} angle must be finite")
        elif self.angle is not None:
            raise ValueError(f"{self.op.value} does not accept an angle")


@dataclass(frozen=True)
class LogicalCircuit:
    qubits: int
    gates: tuple[Gate, ...]

    def __post_init__(self) -> None:
        if self.qubits < 1:
            raise ValueError("A circuit must contain at least one qubit")
        if any(target >= self.qubits for gate in self.gates for target in gate.targets):
            raise ValueError("Gate target is outside the circuit width")

    @property
    def width(self) -> int:
        return self.qubits

    @property
    def depth(self) -> int:
        # A gate can start after the latest layer used by any of its qubits.
        available = [0] * self.qubits
        for gate in self.gates:
            layer = max(available[target] for target in gate.targets) + 1
            for target in gate.targets:
                available[target] = layer
        return max(available, default=0)
