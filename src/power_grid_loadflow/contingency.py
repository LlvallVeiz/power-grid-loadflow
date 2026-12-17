"""N-1 contingency screening: outage of each in-service branch in turn."""
from __future__ import annotations

from dataclasses import dataclass

from .flows import branch_flows
from .models import Network
from .solvers import solve
from .violations import check_violations


@dataclass
class ContingencyOutcome:
    outaged_branch: str
    status: str                    # solved | islanded | diverged
    converged: bool
    min_voltage_pu: float | None = None
    max_voltage_pu: float | None = None
    max_loading_pct: float | None = None
    losses_mw: float | None = None
    violation_count: int = 0
    worst_violation: str = ""

    @property
    def severity(self) -> float:
        """Ranking score: islanded/diverged worst, then violations/loading."""
        if self.status == "islanded":
            return 1e6
        if self.status == "diverged":
            return 1e5
        score = 100.0 * self.violation_count
        if self.max_loading_pct is not None:
            score += self.max_loading_pct
        if self.min_voltage_pu is not None:
            score += 1000.0 * max(0.0, 0.95 - self.min_voltage_pu)
        return score

    def as_dict(self) -> dict:
        return {**self.__dict__, "severity": self.severity}


def run_n_minus_1(network: Network, *, method: str = "newton-raphson") -> list[ContingencyOutcome]:
    """Screen every single-branch outage, worst first. The base network
    and its branches are never mutated."""
    outcomes: list[ContingencyOutcome] = []
    for branch in network.branches:
        if not branch.in_service:
            continue
        case = network.without_branch(branch.name)
        if not case.is_connected():
            outcomes.append(ContingencyOutcome(branch.name, "islanded", False))
            continue
        result = solve(case, method)
        if not result.converged:
            outcomes.append(ContingencyOutcome(branch.name, "diverged", False))
            continue
        flows = branch_flows(result)
        loadings = [f.loading_pct for f in flows if f.loading_pct is not None]
        violations = check_violations(result)
        outcomes.append(ContingencyOutcome(
            outaged_branch=branch.name, status="solved", converged=True,
            min_voltage_pu=result.min_voltage_pu,
            max_voltage_pu=result.max_voltage_pu,
            max_loading_pct=max(loadings) if loadings else None,
            losses_mw=result.total_losses_mw,
            violation_count=len(violations),
            worst_violation=violations[0].describe() if violations else ""))
    return sorted(outcomes, key=lambda o: o.severity, reverse=True)
