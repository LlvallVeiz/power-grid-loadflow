"""Run every built-in scenario, write reports/figures to examples/output,
and regenerate the README preview at assets/preview.png.

Usage:  PYTHONPATH=src python3 examples/run_examples.py
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from power_grid_loadflow.contingency import run_n_minus_1          # noqa: E402
from power_grid_loadflow.io_utils import save_network_json         # noqa: E402
from power_grid_loadflow.metrics import format_headline, headline_metrics  # noqa: E402
from power_grid_loadflow.plots import (save_branch_loading, save_contingency_chart,  # noqa: E402
                                       save_convergence, save_preview,
                                       save_voltage_profile)
from power_grid_loadflow.report import branch_csv, bus_csv, write_report  # noqa: E402
from power_grid_loadflow.scenarios import SCENARIOS, get_scenario, ieee9  # noqa: E402
from power_grid_loadflow.solvers import solve                       # noqa: E402
from power_grid_loadflow.validation import validate_ieee9           # noqa: E402

OUT = ROOT / "examples" / "output"
SCEN_DIR = ROOT / "examples" / "scenarios"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    SCEN_DIR.mkdir(parents=True, exist_ok=True)
    summary_rows = []
    for name in sorted(SCENARIOS):
        network = get_scenario(name)
        save_network_json(network, SCEN_DIR / f"{name}.json")
        result = solve(network, "newton-raphson")
        print(format_headline(headline_metrics(result)))
        write_report(result, OUT / f"{name}-report.md")
        write_report(result, OUT / f"{name}-report.json")
        (OUT / f"{name}-buses.csv").write_text(bus_csv(result), encoding="utf-8")
        (OUT / f"{name}-branches.csv").write_text(branch_csv(result), encoding="utf-8")
        save_voltage_profile(result, OUT / f"{name}-voltage-profile.png")
        save_branch_loading(result, OUT / f"{name}-branch-loading.png")
        summary_rows.append(headline_metrics(result))

    # Solver comparison + N-1 + validation on the IEEE 9-bus case.
    results = [solve(ieee9(), m) for m in ("newton-raphson", "fast-decoupled", "gauss-seidel")]
    for result in results:
        print(f"  solver {result.method}: {result.iterations} iterations, "
              f"final mismatch {result.final_mismatch_pu:.2e} pu")
    save_convergence(results, OUT / "ieee9-solver-convergence.png")

    outcomes = run_n_minus_1(ieee9())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(outcomes[0].as_dict()))
    writer.writeheader()
    writer.writerows(o.as_dict() for o in outcomes)
    (OUT / "ieee9-n-minus-1.csv").write_text(buf.getvalue(), encoding="utf-8")
    save_contingency_chart(outcomes, OUT / "ieee9-n-minus-1.png")
    for outcome in outcomes:
        print(f"  N-1 outage {outcome.outaged_branch}: {outcome.status}"
              + (f", Vmin {outcome.min_voltage_pu:.4f} pu" if outcome.min_voltage_pu else ""))

    report = validate_ieee9()
    (OUT / "ieee9-validation.json").write_text(
        json.dumps(report.as_dict(), indent=2) + "\n", encoding="utf-8")
    print(f"IEEE 9-bus validation vs published table: "
          f"{'PASSED' if report.passed else 'FAILED'}; max errors "
          + ", ".join(f"{k}={v:.4g}" for k, v in report.max_errors.items()))

    (OUT / "summary.json").write_text(json.dumps(summary_rows, indent=2) + "\n",
                                      encoding="utf-8")
    lines = ["# Example run summary", ""]
    lines += [f"- {format_headline(row)}" for row in summary_rows]
    lines += ["", f"IEEE 9-bus validation: {'PASSED' if report.passed else 'FAILED'} "
                  f"(max voltage error {report.max_errors['v_pu']:.4f} pu, "
                  f"max angle error {report.max_errors['angle_deg']:.3f} deg).", ""]
    (OUT / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    preview = save_preview(solve(ieee9(), "newton-raphson"), ROOT / "assets" / "preview.png")
    print(f"preview: {preview}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
