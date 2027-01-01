"""Logical quantum resource estimation."""

from .accounting import LogicalResources, count_resources
from .classical import (
    ClassicalConfig,
    ClassicalEstimate,
    CrossoverPoint,
    SweepSummary,
    compare_estimates,
    estimate_classical,
    run_sensitivity_sweep,
)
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
    "ClassicalConfig",
    "ClassicalEstimate",
    "CrossoverPoint",
    "QecConfig",
    "QecFootprint",
    "SpaceTimeEstimate",
    "SweepSummary",
    "compare_estimates",
    "count_resources",
    "estimate_classical",
    "estimate_qec",
    "run_sensitivity_sweep",
    "select_code_distance",
]
