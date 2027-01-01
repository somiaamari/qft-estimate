"""Surface-code footprint and execution-time estimates."""

import math
from dataclasses import asdict, dataclass

from .accounting import LogicalResources
from .profiles import HardwareProfile

_LOGICAL_ERROR_COEFFICIENT = 0.1
_ROUTING_PATCHES_PER_LOGICAL_QUBIT = 4
_FACTORY_PATCH_COUNT = 15
_FACTORY_OUTPUT_INTERVAL_CODE_CYCLES = 5


@dataclass(frozen=True)
class QecConfig:
    logical_error_budget: float = 1e-6
    threshold: float = 1e-2
    max_distance: int = 101

    def __post_init__(self) -> None:
        if (
            not math.isfinite(self.logical_error_budget)
            or not 0 < self.logical_error_budget < 1
        ):
            raise ValueError("logical_error_budget must be finite and between 0 and 1")
        if not math.isfinite(self.threshold) or not 0 < self.threshold < 1:
            raise ValueError("threshold must be finite and between 0 and 1")
        if (
            not isinstance(self.max_distance, int)
            or isinstance(self.max_distance, bool)
            or self.max_distance < 3
        ):
            raise ValueError("max_distance must be an integer of at least 3")


@dataclass(frozen=True)
class QecFootprint:
    code_distance: int
    logical_qubits: int
    encoded_patch_count: int
    estimated_logical_error_per_patch_per_round: float
    estimated_total_logical_error: float
    target_logical_error_budget: float
    data_qubits: int
    syndrome_ancilla_qubits: int
    routing_ancilla_qubits: int
    magic_state_factory_count: int
    magic_state_factory_qubits: int
    physical_qubit_count: int
    assumptions: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, int | float | tuple[str, ...]]:
        return asdict(self)


@dataclass(frozen=True)
class SpaceTimeEstimate:
    footprint: QecFootprint
    logical_cycles: int
    runtime_seconds: float
    cycle_time_seconds: float
    decoder_latency_seconds_per_round: float | None
    decoder_margin_seconds: float | None
    decoder_keeps_up: bool | None
    assumptions: tuple[str, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _validate_resources(resources: LogicalResources) -> None:
    if resources.qubit_count < 1:
        raise ValueError("Logical resource qubit_count must be positive")
    if resources.circuit_depth < 1:
        raise ValueError("Logical resource circuit_depth must be positive")
    if resources.estimated_t_count < 0:
        raise ValueError("Logical resource estimated_t_count cannot be negative")


def _factory_count(resources: LogicalResources, distance: int, cycles: int) -> int:
    t_count = resources.estimated_t_count
    if t_count == 0:
        return 0
    output_interval = _FACTORY_OUTPUT_INTERVAL_CODE_CYCLES * distance
    return min(t_count, math.ceil(t_count * output_interval / cycles))


def _candidate_error(
    resources: LogicalResources,
    physical_error_rate: float,
    config: QecConfig,
    distance: int,
) -> tuple[int, float]:
    cycles = resources.circuit_depth * distance
    factory_count = _factory_count(resources, distance, cycles)
    routing_patch_count = math.ceil(
        resources.qubit_count / _ROUTING_PATCHES_PER_LOGICAL_QUBIT
    )
    encoded_patch_count = (
        resources.qubit_count
        + routing_patch_count
        + factory_count * _FACTORY_PATCH_COUNT
    )
    # This exponential approximation converts a per-round rate into a run-level probability.
    error_per_round = _LOGICAL_ERROR_COEFFICIENT * (
        physical_error_rate / config.threshold
    ) ** ((distance + 1) / 2)
    exposure = encoded_patch_count * cycles
    total_error = -math.expm1(exposure * math.log1p(-error_per_round))
    return encoded_patch_count, total_error


def select_code_distance(
    resources: LogicalResources,
    physical_error_rate: float,
    config: QecConfig = QecConfig(),
) -> int:
    _validate_resources(resources)
    if not math.isfinite(physical_error_rate) or not 0 < physical_error_rate < 1:
        raise ValueError("physical_error_rate must be finite and between 0 and 1")
    if physical_error_rate >= config.threshold:
        raise ValueError(
            "physical error rate must be below the configured surface-code threshold"
        )
    largest_odd_distance = (
        config.max_distance if config.max_distance % 2 else config.max_distance - 1
    )
    for distance in range(3, largest_odd_distance + 1, 2):
        _, total_error = _candidate_error(
            resources, physical_error_rate, config, distance
        )
        if total_error <= config.logical_error_budget:
            return distance
    raise ValueError(
        "unachievable logical error budget within max_distance "
        f"{config.max_distance}; increase max_distance or relax the budget"
    )


def estimate_qec(
    resources: LogicalResources,
    profile: HardwareProfile,
    config: QecConfig = QecConfig(),
    decoder_latency_us: float | None = None,
) -> SpaceTimeEstimate:
    _validate_resources(resources)
    if not math.isfinite(profile.cycle_time_us) or profile.cycle_time_us <= 0:
        raise ValueError("profile cycle_time_us must be finite and positive")
    if decoder_latency_us is not None and (
        not math.isfinite(decoder_latency_us) or decoder_latency_us < 0
    ):
        raise ValueError("decoder_latency_us must be finite and non-negative")
    distance = select_code_distance(resources, profile.p_phy, config)
    logical_cycles = resources.circuit_depth * distance
    factory_count = _factory_count(resources, distance, logical_cycles)
    routing_patch_count = math.ceil(
        resources.qubit_count / _ROUTING_PATCHES_PER_LOGICAL_QUBIT
    )
    encoded_patch_count, total_error = _candidate_error(
        resources, profile.p_phy, config, distance
    )
    error_per_round = _LOGICAL_ERROR_COEFFICIENT * (
        profile.p_phy / config.threshold
    ) ** ((distance + 1) / 2)
    data_qubits = resources.qubit_count * distance**2
    syndrome_ancilla_qubits = resources.qubit_count * (distance**2 - 1)
    routing_ancilla_qubits = routing_patch_count * (2 * distance**2 - 1)
    factory_qubits = factory_count * _FACTORY_PATCH_COUNT * (2 * distance**2 - 1)
    footprint = QecFootprint(
        code_distance=distance,
        logical_qubits=resources.qubit_count,
        encoded_patch_count=encoded_patch_count,
        estimated_logical_error_per_patch_per_round=error_per_round,
        estimated_total_logical_error=total_error,
        target_logical_error_budget=config.logical_error_budget,
        data_qubits=data_qubits,
        syndrome_ancilla_qubits=syndrome_ancilla_qubits,
        routing_ancilla_qubits=routing_ancilla_qubits,
        magic_state_factory_count=factory_count,
        magic_state_factory_qubits=factory_qubits,
        physical_qubit_count=(
            data_qubits
            + syndrome_ancilla_qubits
            + routing_ancilla_qubits
            + factory_qubits
        ),
        assumptions=(
            "Per-patch logical error per round is approximated as 0.1 * (p_phy / threshold)^((d + 1) / 2).",
            "Each logical patch uses d^2 data qubits and d^2 - 1 syndrome ancillas.",
            "Routing reserves one encoded patch per four workload logical qubits.",
            "Each magic-state factory uses 15 encoded patches and outputs one state every 5d code rounds.",
            "Factory count matches aggregate estimated T-state throughput; states are assumed prewarmed.",
        ),
        warnings=(
            "The 15-patch factory footprint is a throughput proxy; distillation output error is not independently modeled.",
        ),
    )
    cycle_time_seconds = profile.cycle_time_us * 1e-6
    decoder_latency_seconds = (
        decoder_latency_us * 1e-6 if decoder_latency_us is not None else None
    )
    decoder_margin = (
        cycle_time_seconds - decoder_latency_seconds
        if decoder_latency_seconds is not None
        else None
    )
    warnings = (
        ("Decoder latency exceeds the hardware cycle time.",)
        if decoder_margin is not None and decoder_margin < 0
        else ()
    )
    return SpaceTimeEstimate(
        footprint=footprint,
        logical_cycles=logical_cycles,
        runtime_seconds=logical_cycles * cycle_time_seconds,
        cycle_time_seconds=cycle_time_seconds,
        decoder_latency_seconds_per_round=decoder_latency_seconds,
        decoder_margin_seconds=decoder_margin,
        decoder_keeps_up=decoder_margin >= 0 if decoder_margin is not None else None,
        assumptions=(
            "Each logical circuit-depth layer is estimated to require d code rounds.",
            "Runtime is logical_cycles multiplied by the profile syndrome-cycle time.",
        ),
        warnings=warnings,
    )
