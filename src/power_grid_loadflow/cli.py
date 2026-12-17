"""Command-line interface: solve / contingency / validate / scenarios / export."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .contingency import run_n_minus_1
from .io_utils import load_network_json, save_network_json
from .metrics import format_headline, headline_metrics
from .report import markdown_report, write_report
from .scenarios import SCENARIOS, get_scenario
from .solvers import SOLVERS, solve
from .validation import validate_ieee9


def _network_from_args(args):
    if getattr(args, "input", None):
        return load_network_json(args.input)
    return get_scenario(args.scenario)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="power-grid-loadflow",
        description="AC load flow (Newton-Raphson / Gauss-Seidel / fast-decoupled) "
                    "for small transmission networks.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_solve = sub.add_parser("solve", help="solve one network and print/write a report")
    p_solve.add_argument("--scenario", default="ieee9", choices=sorted(SCENARIOS))
    p_solve.add_argument("--input", help="JSON network file (overrides --scenario)")
    p_solve.add_argument("--method", default="newton-raphson",
                         choices=sorted(SOLVERS) + ["nr", "gs", "fd"])
    p_solve.add_argument("--load-scale", type=float, default=1.0)
    p_solve.add_argument("--output", help="report path (.md/.json/.csv); default: stdout")
    p_solve.add_argument("--preview", help="also write the two-panel preview PNG here")

    p_cont = sub.add_parser("contingency", help="N-1 single-branch outage screening")
    p_cont.add_argument("--scenario", default="ieee9", choices=sorted(SCENARIOS))
    p_cont.add_argument("--input")
    p_cont.add_argument("--method", default="newton-raphson",
                        choices=sorted(SOLVERS) + ["nr", "gs", "fd"])

    p_val = sub.add_parser("validate", help="check IEEE 9-bus against the published table")
    p_val.add_argument("--method", default="newton-raphson",
                       choices=sorted(SOLVERS) + ["nr", "gs", "fd"])

    sub.add_parser("scenarios", help="list built-in scenarios")

    p_exp = sub.add_parser("export", help="export a built-in scenario as JSON")
    p_exp.add_argument("--scenario", default="ieee9", choices=sorted(SCENARIOS))
    p_exp.add_argument("--output", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "scenarios":
        for name, factory in sorted(SCENARIOS.items()):
            net = factory()
            print(f"{name}: {net.name} - {len(net.buses)} buses, "
                  f"{len(net.branches)} branches, load {net.total_load_mw:.0f} MW")
        return 0
    if args.command == "export":
        path = save_network_json(get_scenario(args.scenario), args.output)
        print(f"wrote {path}")
        return 0
    if args.command == "validate":
        report = validate_ieee9(args.method)
        print(format_headline(headline_metrics(report.result)))
        print(f"max errors vs published table: "
              + ", ".join(f"{k}={v:.4g}" for k, v in report.max_errors.items()))
        print("VALIDATION " + ("PASSED" if report.passed else "FAILED"))
        return 0 if report.passed else 1
    if args.command == "contingency":
        network = _network_from_args(args)
        print(f"N-1 screening: {network.name} ({args.method})")
        for outcome in run_n_minus_1(network, method=args.method):
            if outcome.status == "solved":
                print(f"  outage {outcome.outaged_branch}: Vmin "
                      f"{outcome.min_voltage_pu:.4f} pu, max loading "
                      f"{outcome.max_loading_pct:.1f}%, losses "
                      f"{outcome.losses_mw:.2f} MW, violations "
                      f"{outcome.violation_count}"
                      + (f" ({outcome.worst_violation})" if outcome.worst_violation else ""))
            else:
                print(f"  outage {outcome.outaged_branch}: {outcome.status}")
        return 0
    # solve
    network = _network_from_args(args)
    if args.load_scale != 1.0:
        network = network.with_load_scale(args.load_scale)
    result = solve(network, args.method)
    print(format_headline(headline_metrics(result)))
    if args.output:
        print(f"wrote {write_report(result, args.output)}")
    else:
        print()
        print(markdown_report(result))
    if args.preview:
        from .plots import save_preview
        print(f"wrote {save_preview(result, args.preview)}")
    return 0 if result.converged else 1


if __name__ == "__main__":
    sys.exit(main())
