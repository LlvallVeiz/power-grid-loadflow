"""Gauss-Seidel power flow (the classic textbook comparator).

Each sweep updates one bus at a time from the nodal equation
``V_i = ((P_i - j Q_i) / conj(V_i) - sum_{k != i} Y_ik V_k) / Y_ii``.
PV buses first recompute Q_i from the current voltages, then the updated
phasor is rescaled to the voltage setpoint. An acceleration factor
``alpha`` (typically 1.0-1.6) can be applied to PQ updates.
Convergence is linear and far slower than Newton-Raphson, which is
exactly why it is kept here as a teaching baseline.
"""
from __future__ import annotations

import numpy as np

from .injections import equation_masks, flat_start, mismatch_pu, specified_injections_pu
from .models import BusType, Network
from .results import LoadFlowResult
from .ybus import build_ybus


def solve_gauss_seidel(network: Network, *, tol_pu: float = 1e-10,
                       max_iter: int = 5000, acceleration: float = 1.0) -> LoadFlowResult:
    if not 0 < acceleration < 2:
        raise ValueError("acceleration factor must be in (0, 2)")
    network.require_connected()
    ybus = build_ybus(network)
    voltage = flat_start(network)
    p_spec, q_spec = specified_injections_pu(network)
    p_mask, q_mask = equation_masks(network)
    history: list[float] = []
    converged = False
    iterations = 0
    for iterations in range(1, max_iter + 1):
        for i, bus in enumerate(network.buses):
            if bus.bus_type is BusType.SLACK:
                continue
            p_i = p_spec[i]
            if bus.bus_type is BusType.PV:
                # Q from current voltages, then hold |V| at the setpoint.
                s_i = voltage[i] * np.conj(ybus[i] @ voltage)
                q_i = s_i.imag
            else:
                q_i = q_spec[i]
            rest = ybus[i] @ voltage - ybus[i, i] * voltage[i]
            v_new = ((p_i - 1j * q_i) / np.conj(voltage[i]) - rest) / ybus[i, i]
            if bus.bus_type is BusType.PV:
                v_new = bus.v_set_pu * v_new / abs(v_new)
                voltage[i] = v_new
            else:
                voltage[i] = voltage[i] + acceleration * (v_new - voltage[i])
        dp, dq = mismatch_pu(network, ybus, voltage)
        rhs = np.concatenate([dp[p_mask], dq[q_mask]])
        history.append(float(np.max(np.abs(rhs))) if rhs.size else 0.0)
        if history[-1] < tol_pu:
            converged = True
            break
    return LoadFlowResult(
        network, "gauss-seidel", converged, iterations, voltage, history,
        "converged" if converged else f"no convergence in {max_iter} sweeps")
