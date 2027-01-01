"""Command-line entry point."""

import argparse
import math
from pathlib import Path

from .accounting import count_resources
from .classical import (
    ClassicalConfig,
    compare_estimates,
    run_sensitivity_sweep,
)
from .profiles import load_profile
from .qec import QecConfig, estimate_qec
from .report import (
    comparison_report_data,
    qec_report_data,
    render_comparison_markdown,
    render_json,
    render_markdown,
    render_qec_markdown,
    render_sweep_markdown,
    report_data,
    sweep_report_data,
)
from .workloads import ghz, ising_chain, qft


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="qft-est")
    subparsers = parser.add_subparsers(dest="command", required=True)
    analyze = subparsers.add_parser("analyze", help="analyze a logical workload")
    analyze.add_argument("--workload", choices=("ising", "qft", "ghz"), required=True)
    analyze.add_argument("--qubits", type=int, required=True)
    analyze.add_argument("--steps", type=int, default=1)
    analyze.add_argument("--eps", type=float, default=1e-6)
    analyze.add_argument("--profile", type=Path, required=True)
    analyze.add_argument("--out", type=Path, default=Path("results"))
    qec = subparsers.add_parser("qec", help="estimate QEC footprint and execution cost")
    qec.add_argument("--workload", choices=("ising", "qft", "ghz"), required=True)
    qec.add_argument("--qubits", type=int, required=True)
    qec.add_argument("--steps", type=int, default=1)
    qec.add_argument("--eps", type=float, default=1e-6)
    qec.add_argument("--profile", type=Path, required=True)
    qec.add_argument("--out", type=Path, default=Path("results"))
    qec.add_argument("--error-budget", type=float, default=1e-6)
    qec.add_argument("--threshold", type=float, default=1e-2)
    qec.add_argument("--max-distance", type=int, default=101)
    qec.add_argument("--decoder-latency-us", type=float)
    compare = subparsers.add_parser(
        "compare", help="compare classical simulation and QEC planning costs"
    )
    _add_phase3_arguments(compare, sweep=False)
    sweep = subparsers.add_parser(
        "sweep", help="sweep physical error, synthesis tolerance, and qubit count"
    )
    _add_phase3_arguments(sweep, sweep=True)
    return parser


def _add_phase3_arguments(parser: argparse.ArgumentParser, sweep: bool) -> None:
    parser.add_argument("--workload", choices=("ising", "qft", "ghz"), required=True)
    parser.add_argument(
        "--qubits", type=int, default=8 if sweep else None, required=not sweep
    )
    parser.add_argument("--steps", type=int, default=1)
    parser.add_argument("--eps", type=float, default=1e-6)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--error-budget", type=float, default=1e-6)
    parser.add_argument("--threshold", type=float, default=1e-2)
    parser.add_argument("--max-distance", type=int, default=101)
    parser.add_argument("--classical-memory-gib", type=float, default=16.0)
    parser.add_argument("--classical-runtime-seconds", type=float, default=3600.0)
    parser.add_argument("--complex-ops-per-second", type=float, default=1e9)
    parser.add_argument("--mps-max-bond-dimension", type=int, default=64)
    parser.add_argument("--max-qpu-physical-qubits", type=int)
    parser.add_argument("--qpu-runtime-limit-seconds", type=float)
    if sweep:
        parser.add_argument("--qubit-values", type=int, nargs="+")
        parser.add_argument("--p-phy-values", type=float, nargs="+")
        parser.add_argument("--error-budget-values", type=float, nargs="+")
        parser.add_argument("--eps-values", type=float, nargs="+")


def _build_workload(name: str, qubits: int, steps: int):
    if name == "ising":
        return ising_chain(qubits, steps)
    if name == "qft":
        return qft(qubits)
    return ghz(qubits)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command in ("compare", "sweep"):
            profile = load_profile(args.profile)
            if (
                not math.isfinite(args.classical_memory_gib)
                or args.classical_memory_gib <= 0
            ):
                raise ValueError("--classical-memory-gib must be finite and positive")
            memory_bytes = (
                int(args.classical_memory_gib) * 1024**3
                + int((args.classical_memory_gib % 1) * 1024**3)
            )
            classical_config = ClassicalConfig(
                memory_limit_bytes=memory_bytes,
                runtime_limit_seconds=args.classical_runtime_seconds,
                complex_operations_per_second=args.complex_ops_per_second,
                mps_max_bond_dimension=args.mps_max_bond_dimension,
                qpu_max_physical_qubits=args.max_qpu_physical_qubits,
                qpu_runtime_limit_seconds=args.qpu_runtime_limit_seconds,
            )
            qec_config = QecConfig(
                logical_error_budget=args.error_budget,
                threshold=args.threshold,
                max_distance=args.max_distance,
            )
            if args.command == "compare":
                resources = count_resources(
                    _build_workload(args.workload, args.qubits, args.steps), args.eps
                )
                try:
                    qec_estimate = estimate_qec(resources, profile, qec_config)
                except ValueError as exc:
                    comparison = compare_estimates(
                        resources,
                        profile.p_phy,
                        qec_config.logical_error_budget,
                        classical_config,
                        qpu_failure_reason=str(exc),
                    )
                else:
                    comparison = compare_estimates(
                        resources,
                        profile.p_phy,
                        qec_config.logical_error_budget,
                        classical_config,
                        qec_estimate=qec_estimate,
                    )
                data = comparison_report_data(
                    args.workload, resources, profile, comparison
                )
                markdown = render_comparison_markdown(data)
                stem = f"{args.workload}_{profile.name}_compare"
            else:
                qubit_values = args.qubit_values or [args.qubits]
                p_values = args.p_phy_values or [profile.p_phy]
                eps_values = args.eps_values or [args.eps]
                summary = run_sensitivity_sweep(
                    args.workload,
                    profile,
                    qubit_values,
                    p_values,
                    eps_values,
                    steps=args.steps,
                    classical_config=classical_config,
                    qec_config=qec_config,
                    logical_error_budget_values=args.error_budget_values,
                )
                data = sweep_report_data(summary, profile)
                markdown = render_sweep_markdown(data)
                stem = f"{args.workload}_{profile.name}_sweep"
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / f"{stem}.json").write_text(
                render_json(data), encoding="utf-8"
            )
            (args.out / f"{stem}.md").write_text(markdown, encoding="utf-8")
            return 0

        circuit = _build_workload(args.workload, args.qubits, args.steps)
        resources = count_resources(circuit, args.eps)
        profile = load_profile(args.profile)
        if args.command == "qec":
            estimate = estimate_qec(
                resources,
                profile,
                QecConfig(
                    logical_error_budget=args.error_budget,
                    threshold=args.threshold,
                    max_distance=args.max_distance,
                ),
                decoder_latency_us=args.decoder_latency_us,
            )
    except (ValueError, OSError) as exc:
        _parser().error(str(exc))
    if args.command == "qec":
        data = qec_report_data(args.workload, resources, profile, estimate)
        markdown = render_qec_markdown(data)
        stem = f"{args.workload}_{profile.name}_qec"
    else:
        data = report_data(args.workload, resources, profile)
        markdown = render_markdown(data)
        stem = f"{args.workload}_{profile.name}"
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"{stem}.json").write_text(render_json(data), encoding="utf-8")
    (args.out / f"{stem}.md").write_text(markdown, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
