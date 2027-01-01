"""Logical quantum resource estimation."""

from .accounting import LogicalResources, count_resources
from .ir import Gate, GateOp, LogicalCircuit
from .qec import (
    QecConfig,
    QecFootprint,
    SpaceTimeEstimate,
    estimate_qec,
    select_code_distance,
)

__all__ = [
    "Gate",
    "GateOp",
    "LogicalCircuit",
    "LogicalResources",
    "QecConfig",
    "QecFootprint",
    "SpaceTimeEstimate",
    "count_resources",
    "estimate_qec",
    "select_code_distance",
]
