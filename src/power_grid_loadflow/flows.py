"""Branch power flows, currents, losses and loading percentages."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .models import Network
from .results import LoadFlowResult
from .ybus import branch_admittance_block


@dataclass
class BranchFlow:
    name: str
    from_bus: int
    to_bus: int
    in_service: bool
    p_from_mw: float
    q_from_mvar: float
    p_to_mw: float
    q_to_mvar: float
    loss_mw: float
    loss_mvar: float
    current_from_pu: float
    current_to_pu: float
    rate_mva: float | None

    @property
    def s_from_mva(self) -> float:
        return float(np.hypot(self.p_from_mw, self.q_from_mvar))

    @property
    def s_to_mva(self) -> float:
        return float(np.hypot(self.p_to_mw, self.q_to_mvar))

    @property
    def loading_pct(self) -> float | None:
        if self.rate_mva is None:
            return None
        return 100.0 * max(self.s_from_mva, self.s_to_mva) / self.rate_mva

    def as_dict(self) -> dict:
        return {
            "branch": self.name, "from_bus": self.from_bus, "to_bus": self.to_bus,
            "in_service": self.in_service,
            "p_from_mw": self.p_from_mw, "q_from_mvar": self.q_from_mvar,
            "p_to_mw": self.p_to_mw, "q_to_mvar": self.q_to_mvar,
            "loss_mw": self.loss_mw, "loss_mvar": self.loss_mvar,
            "s_from_mva": self.s_from_mva, "s_to_mva": self.s_to_mva,
            "loading_pct": self.loading_pct, "rate_mva": self.rate_mva,
        }


def branch_flows(result: LoadFlowResult) -> list[BranchFlow]:
    network = result.network
    idx = network.index
    base = network.base_mva
    flows: list[BranchFlow] = []
    for br in network.branches:
        if not br.in_service:
            flows.append(BranchFlow(br.name, br.from_bus, br.to_bus, False,
                                    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, br.rate_mva))
            continue
        v_f = result.voltage[idx[br.from_bus]]
        v_t = result.voltage[idx[br.to_bus]]
        y_ff, y_ft, y_tf, y_tt = branch_admittance_block(br)
        i_f = y_ff * v_f + y_ft * v_t
        i_t = y_tf * v_f + y_tt * v_t
        s_f = v_f * np.conj(i_f) * base
        s_t = v_t * np.conj(i_t) * base
        flows.append(BranchFlow(
            br.name, br.from_bus, br.to_bus, True,
            float(s_f.real), float(s_f.imag), float(s_t.real), float(s_t.imag),
            float(s_f.real + s_t.real), float(s_f.imag + s_t.imag),
            float(abs(i_f)), float(abs(i_t)), br.rate_mva))
    return flows


def total_branch_losses_mw(result: LoadFlowResult) -> float:
    return sum(f.loss_mw for f in branch_flows(result))


def most_loaded_branch(result: LoadFlowResult) -> BranchFlow | None:
    rated = [f for f in branch_flows(result) if f.loading_pct is not None]
    return max(rated, key=lambda f: f.loading_pct) if rated else None
