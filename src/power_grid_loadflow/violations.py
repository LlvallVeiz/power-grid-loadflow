"""Operating-limit checks on a solved state (report-only; no redispatch)."""
from __future__ import annotations

from dataclasses import dataclass

from .flows import branch_flows
from .models import BusType
from .results import LoadFlowResult


@dataclass
class Violation:
    kind: str            # voltage-low | voltage-high | branch-overload | q-limit
    element: str
    value: float
    limit: float
    unit: str

    @property
    def severity(self) -> float:
        """Relative exceedance, for ranking (0 = exactly at the limit)."""
        return abs(self.value - self.limit) / abs(self.limit) if self.limit else abs(self.value)

    def describe(self) -> str:
        return (f"{self.kind}: {self.element} = {self.value:.4g} {self.unit} "
                f"(limit {self.limit:.4g} {self.unit})")


def check_violations(result: LoadFlowResult, *, v_min_pu: float | None = None,
                     v_max_pu: float | None = None,
                     loading_limit_pct: float = 100.0) -> list[Violation]:
    """Voltage band defaults to each bus's own v_min/v_max when not given."""
    violations: list[Violation] = []
    for i, bus in enumerate(result.network.buses):
        v = float(result.v_mag_pu[i])
        lo = bus.v_min_pu if v_min_pu is None else v_min_pu
        hi = bus.v_max_pu if v_max_pu is None else v_max_pu
        if v < lo:
            violations.append(Violation("voltage-low", bus.name, v, lo, "pu"))
        elif v > hi:
            violations.append(Violation("voltage-high", bus.name, v, hi, "pu"))
        if bus.bus_type in (BusType.SLACK, BusType.PV):
            q = float(result.q_gen_mvar[i])
            if bus.q_max_mvar is not None and q > bus.q_max_mvar:
                violations.append(Violation("q-limit", bus.name, q, bus.q_max_mvar, "MVAr"))
            if bus.q_min_mvar is not None and q < bus.q_min_mvar:
                violations.append(Violation("q-limit", bus.name, q, bus.q_min_mvar, "MVAr"))
    for flow in branch_flows(result):
        if flow.loading_pct is not None and flow.loading_pct > loading_limit_pct:
            violations.append(Violation("branch-overload", f"branch {flow.name}",
                                        flow.loading_pct, loading_limit_pct, "%"))
    return sorted(violations, key=lambda v: v.severity, reverse=True)
