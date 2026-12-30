"""Command-line entry point."""

import argparse
from pathlib import Path

from .accounting import count_resources
from .profiles import load_profile
from .report import render_json, render_markdown, report_data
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
    return parser


def _build_workload(name: str, qubits: int, steps: int):
    if name == "ising":
        return ising_chain(qubits, steps)
    if name == "qft":
        return qft(qubits)
    return ghz(qubits)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        circuit = _build_workload(args.workload, args.qubits, args.steps)
        resources = count_resources(circuit, args.eps)
        profile = load_profile(args.profile)
    except (ValueError, OSError) as exc:
        _parser().error(str(exc))
    data = report_data(args.workload, resources, profile)
    args.out.mkdir(parents=True, exist_ok=True)
    stem = f"{args.workload}_{profile.name}"
    (args.out / f"{stem}.json").write_text(render_json(data), encoding="utf-8")
    (args.out / f"{stem}.md").write_text(render_markdown(data), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
