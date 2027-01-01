"""Classical simulation planning and QPU crossover analysis."""

import math
from dataclasses import asdict, dataclass, replace
from typing import Literal

from .accounting import LogicalResources, count_resources
from .profiles import HardwareProfile
from .qec import QecConfig, SpaceTimeEstimate, estimate_qec
from .workloads import ghz, ising_chain, qft

CrossoverRegime = Literal[
    "classical_feasible",
    "qpu_faster_or_smaller_memory",
    "both_infeasible_under_assumptions",
    "crossover_uncertain",
]


@dataclass(frozen=True)
class ClassicalConfig:
    memory_limit_bytes: int = 16 * 1024**3
    runtime_limit_seconds: float = 3600.0
    complex_operations_per_second: float = 1e9
    mps_max_bond_dimension: int = 64
    qpu_max_physical_qubits: int | None = None
    qpu_runtime_limit_seconds: float | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.memory_limit_bytes, int)
            or isinstance(self.memory_limit_bytes, bool)
            or self.memory_limit_bytes < 1
        ):
            raise ValueError("memory_limit_bytes must be a positive integer")
        if (
            not math.isfinite(self.runtime_limit_seconds)
            or self.runtime_limit_seconds <= 0
        ):
            raise ValueError("runtime_limit_seconds must be finite and positive")
        if (
            not math.isfinite(self.complex_operations_per_second)
            or self.complex_operations_per_second <= 0
        ):
            raise ValueError(
                "complex_operations_per_second must be finite and positive"
            )
        if (
            not isinstance(self.mps_max_bond_dimension, int)
            or isinstance(self.mps_max_bond_dimension, bool)
            or self.mps_max_bond_dimension < 1
        ):
            raise ValueError("mps_max_bond_dimension must be a positive integer")
        if self.qpu_max_physical_qubits is not None and (
            not isinstance(self.qpu_max_physical_qubits, int)
            or isinstance(self.qpu_max_physical_qubits, bool)
            or self.qpu_max_physical_qubits < 1
        ):
            raise ValueError("qpu_max_physical_qubits must be a positive integer")
        if self.qpu_runtime_limit_seconds is not None and (
            not math.isfinite(self.qpu_runtime_limit_seconds)
            or self.qpu_runtime_limit_seconds <= 0
        ):
            raise ValueError("qpu_runtime_limit_seconds must be finite and positive")


@dataclass(frozen=True)
class ClassicalEstimate:
    memory_limit_bytes: int
    runtime_limit_seconds: float
    complex_operations_per_second: float
    mps_max_bond_dimension_cap: int
    dense_statevector_memory_bytes: int
    dense_statevector_complex_operations: int
    dense_statevector_runtime_seconds: float | None
    dense_statevector_fits_memory: bool
    dense_statevector_within_runtime: bool
    dense_statevector_feasible: bool
    sparse_exact_estimated: bool
    sparse_exact_status: str
    mps_bond_dimension: int
    mps_exact: bool
    mps_memory_bytes: int
    mps_complex_operations: int
    mps_runtime_seconds: float | None
    mps_fits_memory: bool
    mps_within_runtime: bool
    mps_feasible: bool
    selected_exact_method: str | None
    selected_exact_runtime_seconds: float | None
    regime: Literal["exact_dense", "exact_mps", "approximate_mps", "none"]
    assumptions: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class CrossoverPoint:
    resources: LogicalResources
    qubit_count: int
    circuit_depth: int
    gate_count: int
    estimated_t_count: int
    physical_error_rate: float
    synthesis_eps: float
    logical_error_budget: float
    classical: ClassicalEstimate
    qpu_estimate: SpaceTimeEstimate | None
    qpu_runtime_seconds: float | None
    qpu_physical_qubit_count: int | None
    qpu_max_physical_qubits: int | None
    qpu_runtime_limit_seconds: float | None
    qpu_feasible: bool
    qpu_failure_reason: str | None
    regime: CrossoverRegime
    classification_basis: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class SweepSummary:
    workload: str
    profile_name: str
    qubit_values: tuple[int, ...]
    physical_error_rate_values: tuple[float, ...]
    logical_error_budget_values: tuple[float, ...]
    eps_values: tuple[float, ...]
    points: tuple[CrossoverPoint, ...]
    point_order: str
    classical_config: ClassicalConfig
    qec_config: QecConfig

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _validate_resources(resources: LogicalResources) -> None:
    if resources.qubit_count < 1:
        raise ValueError("Logical resource qubit_count must be positive")
    if resources.gate_count < 0 or resources.circuit_depth < 1:
        raise ValueError("Logical resource gate_count and circuit_depth are invalid")
    if resources.one_qubit_gate_count < 0 or resources.two_qubit_gate_count < 0:
        raise ValueError("Logical resource gate counts cannot be negative")


def _runtime_seconds(
    complex_operations: int, operations_per_second: float
) -> float | None:
    if complex_operations == 0:
        return 0.0
    if complex_operations.bit_length() > 1023:
        return None
    exponent = complex_operations.bit_length() - 1 - math.log2(operations_per_second)
    if exponent > 1023:
        return None
    return complex_operations / operations_per_second


def estimate_classical(
    resources: LogicalResources,
    config: ClassicalConfig = ClassicalConfig(),
) -> ClassicalEstimate:
    _validate_resources(resources)
    state_count = 1 << resources.qubit_count
    dense_memory = 16 * state_count
    # A complex128 amplitude uses 16 bytes; each gate updates the full statevector.
    dense_operations = 8 * resources.gate_count * state_count
    dense_fits_memory = dense_memory <= config.memory_limit_bytes
    dense_runtime = (
        _runtime_seconds(dense_operations, config.complex_operations_per_second)
        if dense_fits_memory
        else None
    )
    dense_within_runtime = (
        dense_runtime is not None
        and dense_runtime <= config.runtime_limit_seconds
    )

    exact_bond_limit = 1 << (resources.qubit_count // 2)
    bond_dimension = min(config.mps_max_bond_dimension, exact_bond_limit)
    mps_exact = config.mps_max_bond_dimension >= exact_bond_limit
    mps_memory = 16 * resources.qubit_count * bond_dimension**2
    mps_operations = (
        4 * resources.one_qubit_gate_count * bond_dimension**2
        + 16 * resources.two_qubit_gate_count * bond_dimension**3
    )
    mps_fits_memory = mps_memory <= config.memory_limit_bytes
    mps_runtime = (
        _runtime_seconds(mps_operations, config.complex_operations_per_second)
        if mps_fits_memory
        else None
    )
    mps_within_runtime = (
        mps_runtime is not None and mps_runtime <= config.runtime_limit_seconds
    )
    mps_feasible = mps_fits_memory and mps_within_runtime
    dense_feasible = dense_fits_memory and dense_within_runtime

    exact_options: list[tuple[str, float]] = []
    if dense_feasible and dense_runtime is not None:
        exact_options.append(("dense_statevector", dense_runtime))
    if mps_feasible and mps_exact and mps_runtime is not None:
        exact_options.append(("exact_mps", mps_runtime))
    selected_exact = min(exact_options, key=lambda option: option[1]) if exact_options else None
    if selected_exact is not None:
        regime: Literal["exact_dense", "exact_mps", "approximate_mps", "none"] = (
            "exact_dense" if selected_exact[0] == "dense_statevector" else "exact_mps"
        )
    elif mps_feasible:
        regime = "approximate_mps"
    else:
        regime = "none"

    warnings: tuple[str, ...] = ()
    if not dense_fits_memory:
        warnings += (
            "Dense statevector exceeds the configured memory limit; wall-clock runtime is not reported.",
        )
    elif dense_runtime is None:
        warnings += (
            "Dense statevector runtime exceeds the representable range; no wall-clock value is reported.",
        )
    elif not dense_within_runtime:
        warnings += (
            "Dense statevector runtime is not feasible within the configured limit.",
        )
    if not mps_fits_memory:
        warnings += (
            "MPS estimate exceeds the configured memory limit; wall-clock runtime is not reported.",
        )
    elif mps_runtime is None:
        warnings += (
            "MPS runtime exceeds the representable range; no wall-clock value is reported.",
        )
    if mps_feasible and not mps_exact:
        warnings += (
            "The capped MPS bond dimension is an approximate planning regime; "
            "accuracy is workload-dependent and is not guaranteed.",
        )
    return ClassicalEstimate(
        memory_limit_bytes=config.memory_limit_bytes,
        runtime_limit_seconds=config.runtime_limit_seconds,
        complex_operations_per_second=config.complex_operations_per_second,
        mps_max_bond_dimension_cap=config.mps_max_bond_dimension,
        dense_statevector_memory_bytes=dense_memory,
        dense_statevector_complex_operations=dense_operations,
        dense_statevector_runtime_seconds=dense_runtime,
        dense_statevector_fits_memory=dense_fits_memory,
        dense_statevector_within_runtime=dense_within_runtime,
        dense_statevector_feasible=dense_feasible,
        sparse_exact_estimated=False,
        sparse_exact_status=(
            "Not estimated: sparsity and state-structure metadata are unavailable."
        ),
        mps_bond_dimension=bond_dimension,
        mps_exact=mps_exact,
        mps_memory_bytes=mps_memory,
        mps_complex_operations=mps_operations,
        mps_runtime_seconds=mps_runtime,
        mps_fits_memory=mps_fits_memory,
        mps_within_runtime=mps_within_runtime,
        mps_feasible=mps_feasible,
        selected_exact_method=selected_exact[0] if selected_exact else None,
        selected_exact_runtime_seconds=selected_exact[1] if selected_exact else None,
        regime=regime,
        assumptions=(
            "Dense statevectors use 16 bytes per complex128 amplitude and 8 complex operations per gate per amplitude.",
            "Dense runtime divides the operation estimate by the configured sustained complex-operations-per-second rate.",
            "MPS memory uses 16 * n * chi^2 bytes; MPS operation counts use 4 * one-qubit-gates * chi^2 plus 16 * two-qubit-gates * chi^3.",
            "MPS operation counts omit gate-routing and truncation overhead and are planning proxies.",
            "A general n-qubit pure state has maximum contiguous MPS bond dimension 2^floor(n/2); a lower cap is approximate.",
            "Sparse exact simulation is not estimated without workload sparsity metadata.",
        ),
        warnings=warnings,
    )


def compare_estimates(
    resources: LogicalResources,
    physical_error_rate: float,
    logical_error_budget: float,
    classical_config: ClassicalConfig = ClassicalConfig(),
    qec_estimate: SpaceTimeEstimate | None = None,
    qpu_failure_reason: str | None = None,
) -> CrossoverPoint:
    _validate_resources(resources)
    if not math.isfinite(physical_error_rate) or not 0 < physical_error_rate < 1:
        raise ValueError("physical_error_rate must be finite and between 0 and 1")
    if not math.isfinite(logical_error_budget) or not 0 < logical_error_budget < 1:
        raise ValueError("logical_error_budget must be finite and between 0 and 1")
    if qec_estimate is None and not qpu_failure_reason:
        raise ValueError("A QEC estimate or an explicit QPU failure reason is required")
    classical = estimate_classical(resources, classical_config)
    qpu_runtime = qec_estimate.runtime_seconds if qec_estimate else None
    qpu_physical_qubits = (
        qec_estimate.footprint.physical_qubit_count if qec_estimate else None
    )
    if qec_estimate is not None:
        if qpu_physical_qubits is not None and (
            classical_config.qpu_max_physical_qubits is not None
            and qpu_physical_qubits > classical_config.qpu_max_physical_qubits
        ):
            qpu_failure_reason = "QPU estimate exceeds the configured physical-qubit limit."
        elif qpu_runtime is not None and (
            classical_config.qpu_runtime_limit_seconds is not None
            and qpu_runtime > classical_config.qpu_runtime_limit_seconds
        ):
            qpu_failure_reason = "QPU estimate exceeds the configured runtime limit."
        else:
            qpu_failure_reason = None
    qpu_feasible = qec_estimate is not None and qpu_failure_reason is None

    exact_classical_feasible = classical.selected_exact_method is not None
    approximate_classical_feasible = (
        classical.mps_feasible and not classical.mps_exact
    )
    if qpu_feasible and exact_classical_feasible:
        if qpu_runtime is not None and (
            classical.selected_exact_runtime_seconds is not None
            and qpu_runtime < classical.selected_exact_runtime_seconds
        ):
            regime: CrossoverRegime = "qpu_faster_or_smaller_memory"
        else:
            regime = "classical_feasible"
    elif qpu_feasible and not exact_classical_feasible:
        regime = (
            "crossover_uncertain"
            if approximate_classical_feasible
            else "qpu_faster_or_smaller_memory"
        )
    elif exact_classical_feasible:
        regime = "classical_feasible"
    elif approximate_classical_feasible:
        regime = "crossover_uncertain"
    else:
        regime = "both_infeasible_under_assumptions"
    if regime == "qpu_faster_or_smaller_memory":
        if exact_classical_feasible:
            classification_basis = (
                "The QPU runtime estimate is lower than the fastest feasible exact "
                "classical estimate."
            )
        else:
            classification_basis = (
                "No exact classical model is feasible within its configured limits; "
                "the QPU estimate meets its configured limits."
            )
    elif regime == "classical_feasible":
        classification_basis = (
            "An exact classical model is feasible and is no slower than the QPU "
            "estimate, or the QPU estimate is infeasible."
        )
    elif regime == "crossover_uncertain":
        classification_basis = (
            "A capped approximate MPS model is feasible, but its accuracy is "
            "workload-dependent and not guaranteed."
        )
    else:
        classification_basis = (
            "No exact or approximate classical model and no QPU estimate are "
            "feasible within the configured assumptions."
        )
    return CrossoverPoint(
        resources=resources,
        qubit_count=resources.qubit_count,
        circuit_depth=resources.circuit_depth,
        gate_count=resources.gate_count,
        estimated_t_count=resources.estimated_t_count,
        physical_error_rate=physical_error_rate,
        synthesis_eps=resources.synthesis_eps,
        logical_error_budget=logical_error_budget,
        classical=classical,
        qpu_estimate=qec_estimate,
        qpu_runtime_seconds=qpu_runtime,
        qpu_physical_qubit_count=qpu_physical_qubits,
        qpu_max_physical_qubits=classical_config.qpu_max_physical_qubits,
        qpu_runtime_limit_seconds=classical_config.qpu_runtime_limit_seconds,
        qpu_feasible=qpu_feasible,
        qpu_failure_reason=qpu_failure_reason,
        regime=regime,
        classification_basis=classification_basis,
    )


def _workload_resources(
    workload: str, qubits: int, steps: int, eps: float
) -> LogicalResources:
    if workload == "ising":
        circuit = ising_chain(qubits, steps)
    elif workload == "qft":
        circuit = qft(qubits)
    elif workload == "ghz":
        circuit = ghz(qubits)
    else:
        raise ValueError(f"Unsupported workload: {workload}")
    return count_resources(circuit, eps)


def run_sensitivity_sweep(
    workload: str,
    profile: HardwareProfile,
    qubit_values: tuple[int, ...] | list[int],
    physical_error_rate_values: tuple[float, ...] | list[float],
    eps_values: tuple[float, ...] | list[float],
    steps: int = 1,
    classical_config: ClassicalConfig = ClassicalConfig(),
    qec_config: QecConfig = QecConfig(),
    logical_error_budget_values: tuple[float, ...] | list[float] | None = None,
) -> SweepSummary:
    qubits = tuple(sorted(set(qubit_values)))
    p_values = tuple(sorted(set(physical_error_rate_values)))
    budgets = tuple(
        sorted(
            set(
                logical_error_budget_values
                if logical_error_budget_values is not None
                else (qec_config.logical_error_budget,)
            )
        )
    )
    tolerances = tuple(sorted(set(eps_values)))
    if not qubits or any(
        not isinstance(value, int) or isinstance(value, bool) or value < 1
        for value in qubits
    ):
        raise ValueError("qubit_values must contain positive integers")
    if not p_values or any(
        isinstance(value, bool)
        or not math.isfinite(value)
        or not 0 < value < 1
        for value in p_values
    ):
        raise ValueError(
            "physical_error_rate_values must be finite values between 0 and 1"
        )
    if not budgets or any(
        isinstance(value, bool)
        or not math.isfinite(value)
        or not 0 < value < 1
        for value in budgets
    ):
        raise ValueError(
            "logical_error_budget_values must be finite values between 0 and 1"
        )
    if not tolerances or any(
        isinstance(value, bool)
        or not math.isfinite(value)
        or not 0 < value < 1
        for value in tolerances
    ):
        raise ValueError("eps_values must be finite values between 0 and 1")
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 1:
        raise ValueError("steps must be positive")
    points: list[CrossoverPoint] = []
    for qubit_count in qubits:
        for physical_error_rate in p_values:
            sweep_profile = replace(profile, p_phy=physical_error_rate)
            for logical_error_budget in budgets:
                sweep_qec_config = replace(
                    qec_config, logical_error_budget=logical_error_budget
                )
                for eps in tolerances:
                    resources = _workload_resources(workload, qubit_count, steps, eps)
                    try:
                        qec_estimate = estimate_qec(
                            resources, sweep_profile, sweep_qec_config
                        )
                    except ValueError as exc:
                        point = compare_estimates(
                            resources,
                            physical_error_rate,
                            logical_error_budget,
                            classical_config,
                            qpu_failure_reason=str(exc),
                        )
                    else:
                        point = compare_estimates(
                            resources,
                            physical_error_rate,
                            logical_error_budget,
                            classical_config,
                            qec_estimate=qec_estimate,
                        )
                    points.append(point)
    return SweepSummary(
        workload=workload,
        profile_name=profile.name,
        qubit_values=qubits,
        physical_error_rate_values=p_values,
        logical_error_budget_values=budgets,
        eps_values=tolerances,
        points=tuple(points),
        point_order=(
            "qubit_count, physical_error_rate, logical_error_budget, eps (ascending)"
        ),
        classical_config=classical_config,
        qec_config=qec_config,
    )
