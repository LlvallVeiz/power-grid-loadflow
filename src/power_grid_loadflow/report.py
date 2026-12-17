"""Markdown / CSV / JSON reports for a solved case."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from .flows import branch_flows
from .metrics import format_headline, headline_metrics
from .results import LoadFlowResult
from .violations import check_violations


def bus_csv(result: LoadFlowResult) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(result.bus_table()[0]))
    writer.writeheader()
    writer.writerows(result.bus_table())
    return buf.getvalue()


def branch_csv(result: LoadFlowResult) -> str:
    rows = [f.as_dict() for f in branch_flows(result)]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def markdown_report(result: LoadFlowResult) -> str:
    metrics = headline_metrics(result)
    lines = [f"# Load-flow report - {result.network.name}", "",
             format_headline(metrics), "",
             "## Buses", "",
             "| Bus | Type | V (pu) | Angle (deg) | Pg (MW) | Qg (MVAr) | Pd (MW) | Qd (MVAr) |",
             "|---:|---|---:|---:|---:|---:|---:|---:|"]
    for row in result.bus_table():
        lines.append(
            f"| {row['bus']} | {row['type']} | {row['v_pu']:.4f} | {row['angle_deg']:.2f} "
            f"| {row['p_gen_mw']:.2f} | {row['q_gen_mvar']:.2f} "
            f"| {row['p_load_mw']:.1f} | {row['q_load_mvar']:.1f} |")
    lines += ["", "## Branches", "",
              "| Branch | P from (MW) | Q from (MVAr) | P to (MW) | Loss (MW) | Loading (%) |",
              "|---|---:|---:|---:|---:|---:|"]
    for flow in branch_flows(result):
        loading = f"{flow.loading_pct:.1f}" if flow.loading_pct is not None else "n/a"
        state = "" if flow.in_service else " (out of service)"
        lines.append(f"| {flow.name}{state} | {flow.p_from_mw:.2f} | {flow.q_from_mvar:.2f} "
                     f"| {flow.p_to_mw:.2f} | {flow.loss_mw:.3f} | {loading} |")
    violations = check_violations(result)
    lines += ["", "## Limit violations", ""]
    lines += [f"- {v.describe()}" for v in violations] or ["- None."]
    lines += ["", f"Total losses: {result.total_losses_mw:.3f} MW "
                  f"({metrics['losses_pct_of_load']:.2f}% of the "
                  f"{result.total_load_mw:.1f} MW load).", ""]
    return "\n".join(lines)


def json_report(result: LoadFlowResult) -> str:
    payload = {"summary": result.summary(), "headline": headline_metrics(result),
               "buses": result.bus_table(),
               "branches": [f.as_dict() for f in branch_flows(result)],
               "violations": [v.describe() for v in check_violations(result)]}
    return json.dumps(payload, indent=2) + "\n"


def write_report(result: LoadFlowResult, path: str | Path) -> Path:
    """Dispatch on suffix: .md, .json, or .csv (bus table)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".md":
        text = markdown_report(result)
    elif path.suffix == ".json":
        text = json_report(result)
    elif path.suffix == ".csv":
        text = bus_csv(result)
    else:
        raise ValueError(f"unsupported report suffix {path.suffix!r}; use .md, .json or .csv")
    path.write_text(text, encoding="utf-8")
    return path
