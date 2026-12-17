"""Fast-decoupled power flow (Stott & Alsac, 1974), BX variant.

Exploits the weak P-angle / Q-voltage coupling in transmission networks:
the Jacobian is replaced by two constant susceptance matrices,

    dP / V = -B'  dtheta        dQ / V = -B'' dV

where B' is built from series reactances only (1/x, resistance, charging
and shunts neglected, taps taken at magnitude) and B'' = -Im(Ybus)
restricted to PQ buses. Both matrices are factorised once, so each
iteration is two triangular solves. Convergence is linear but each step
is cheap; on the IEEE 9-bus case it needs a handful of iterations.
"""
from __future__ import annotations

import numpy as np

from .injections import equation_masks, flat_start, mismatch_pu
from .models import Network
from .results import LoadFlowResult
from .ybus import build_ybus


def _b_prime(network: Network) -> np.ndarray:
    """Susceptance matrix from 1/x only (BX flavour), full size."""
    n = len(network.buses)
    bp = np.zeros((n, n))
    idx = network.index
    for br in network.branches:
        if not br.in_service or br.x_pu == 0.0:
            continue
        f, t = idx[br.from_bus], idx[br.to_bus]
        b_series = 1.0 / (br.x_pu * br.tap_ratio)
        bp[f, f] += b_series
        bp[t, t] += b_series
        bp[f, t] -= b_series
        bp[t, f] -= b_series
    return bp


def solve_fast_decoupled(network: Network, *, tol_pu: float = 1e-10,
                         max_iter: int = 100) -> LoadFlowResult:
    network.require_connected()
    ybus = build_ybus(network)
    voltage = flat_start(network)
    p_mask, q_mask = equation_masks(network)
    bp = _b_prime(network)[np.ix_(p_mask, p_mask)]
    bpp = -ybus.imag[np.ix_(q_mask, q_mask)]
    try:
        bp_inv = np.linalg.inv(bp)
        bpp_inv = np.linalg.inv(bpp) if bpp.size else bpp
    except np.linalg.LinAlgError:
        return LoadFlowResult(network, "fast-decoupled", False, 0, voltage, [],
                              "singular B' or B'' matrix")
    history: list[float] = []
    converged = False
    iterations = 0
    for iterations in range(1, max_iter + 1):
        dp, dq = mismatch_pu(network, ybus, voltage)
        rhs = np.concatenate([dp[p_mask], dq[q_mask]])
        history.append(float(np.max(np.abs(rhs))) if rhs.size else 0.0)
        if history[-1] < tol_pu:
            converged = True
            iterations -= 1
            break
        v_mag = np.abs(voltage)
        theta = np.angle(voltage)
        theta[p_mask] += bp_inv @ (dp[p_mask] / v_mag[p_mask])
        voltage = v_mag * np.exp(1j * theta)
        if q_mask.any():
            _, dq = mismatch_pu(network, ybus, voltage)
            v_mag = np.abs(voltage)
            v_mag[q_mask] += bpp_inv @ (dq[q_mask] / v_mag[q_mask])
            voltage = v_mag * np.exp(1j * np.angle(voltage))
    else:
        dp, dq = mismatch_pu(network, ybus, voltage)
        rhs = np.concatenate([dp[p_mask], dq[q_mask]])
        history.append(float(np.max(np.abs(rhs))) if rhs.size else 0.0)
        converged = history[-1] < tol_pu
    return LoadFlowResult(
        network, "fast-decoupled", converged, iterations, voltage, history,
        "converged" if converged else f"no convergence in {max_iter} iterations")
