"""Headline metrics for a solved case (single source for README numbers)."""
from __future__ import annotations

from .flows import branch_flows, most_loaded_branch
from .results import LoadFlowResult
from .violations import check_violations


def headline_metrics(result: LoadFlowResult) -> dict:
    flows = branch_flows(result)
    worst = most_loaded_branch(result)
    slack = result.bus_row(result.network.slack_bus.bus_id)
    return {
        "network": result.network.name,
        "method": result.method,
        "converged": result.converged,
        "iterations": result.iterations,
        "final_mismatch_pu": result.final_mismatch_pu,
        "buses": len(result.network.buses),
        "branches_in_service": sum(1 for f in flows if f.in_service),
        "total_load_mw": result.total_load_mw,
        "total_load_mvar": result.network.total_load_mvar,
        "total_generation_mw": result.total_generation_mw,
        "slack_p_mw": slack["p_gen_mw"],
        "slack_q_mvar": slack["q_gen_mvar"],
        "losses_mw": result.total_losses_mw,
        "losses_pct_of_load": (100.0 * result.total_losses_mw / result.total_load_mw
                               if result.total_load_mw else 0.0),
        "min_voltage_pu": result.min_voltage_pu,
        "max_voltage_pu": result.max_voltage_pu,
        "most_loaded_branch": worst.name if worst else None,
        "max_loading_pct": worst.loading_pct if worst else None,
        "violation_count": len(check_violations(result)),
    }


def format_headline(metrics: dict) -> str:
    return (f"{metrics['network']} | {metrics['method']} | "
            f"{'converged' if metrics['converged'] else 'DID NOT CONVERGE'} in "
            f"{metrics['iterations']} iterations | mismatch "
            f"{metrics['final_mismatch_pu']:.2e} pu | load "
            f"{metrics['total_load_mw']:.1f} MW | slack "
            f"{metrics['slack_p_mw']:.2f} MW | losses {metrics['losses_mw']:.2f} MW "
            f"({metrics['losses_pct_of_load']:.2f}% of load) | V "
            f"{metrics['min_voltage_pu']:.4f}-{metrics['max_voltage_pu']:.4f} pu | "
            f"max loading {metrics['max_loading_pct']:.1f}% on branch "
            f"{metrics['most_loaded_branch']}")
