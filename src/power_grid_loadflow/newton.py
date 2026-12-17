"""Newton-Raphson power flow in polar coordinates.

Unknowns: voltage angles at non-slack buses, voltage magnitudes at PQ
buses. Equations: active-power balance at non-slack buses, reactive-power
balance at PQ buses. The Jacobian is assembled analytically from
Ybus = G + jB (Grainger & Stevenson, ch. 9)::

    P_i = sum_k V_i V_k (G_ik cos th_ik + B_ik sin th_ik)
    Q_i = sum_k V_i V_k (G_ik sin th_ik - B_ik cos th_ik)

with sub-blocks H = dP/dth, N = V dP/dV, M = dQ/dth, L = V dQ/dV, so the
correction step solves  J [dth; dV/V] = [dP; dQ].
"""
from __future__ import annotations

import numpy as np

from .injections import equation_masks, flat_start, mismatch_pu
from .models import Network
from .results import LoadFlowResult
from .ybus import build_ybus


def polar_jacobian(network: Network, ybus: np.ndarray, voltage: np.ndarray) -> np.ndarray:
    """Full analytic Jacobian [[H, N], [M, L]] restricted to the equations.

    Rows: P equations (non-slack) then Q equations (PQ).
    Cols: angles (non-slack) then ln V (PQ), i.e. corrections are dV/V.
    """
    p_mask, q_mask = equation_masks(network)
    g, b = ybus.real, ybus.imag
    v_mag = np.abs(voltage)
    theta = np.angle(voltage)
    dth = theta[:, None] - theta[None, :]
    cos_d, sin_d = np.cos(dth), np.sin(dth)
    # Off-diagonal building blocks (diagonals overwritten below).
    p_term = g * cos_d + b * sin_d          # appears in P_i
    q_term = g * sin_d - b * cos_d          # appears in Q_i
    vv = v_mag[:, None] * v_mag[None, :]
    h = vv * (g * sin_d - b * cos_d)        # dP_i/dth_k, i != k
    n = vv * p_term                         # V_k dP_i/dV_k, i != k
    m = -vv * p_term                        # dQ_i/dth_k, i != k
    l = vv * q_term                         # V_k dQ_i/dV_k, i != k
    p_calc = (vv * p_term).sum(axis=1)
    q_calc = (vv * q_term).sum(axis=1)
    diag = np.diag_indices(len(v_mag))
    h[diag] = -q_calc - b[diag] * v_mag**2
    n[diag] = p_calc + g[diag] * v_mag**2
    m[diag] = p_calc - g[diag] * v_mag**2
    l[diag] = q_calc - b[diag] * v_mag**2
    top = np.hstack([h[np.ix_(p_mask, p_mask)], n[np.ix_(p_mask, q_mask)]])
    bottom = np.hstack([m[np.ix_(q_mask, p_mask)], l[np.ix_(q_mask, q_mask)]])
    return np.vstack([top, bottom])


def solve_newton_raphson(network: Network, *, tol_pu: float = 1e-10,
                         max_iter: int = 50) -> LoadFlowResult:
    network.require_connected()
    ybus = build_ybus(network)
    voltage = flat_start(network)
    p_mask, q_mask = equation_masks(network)
    history: list[float] = []
    converged = False
    iterations = 0
    for iterations in range(1, max_iter + 1):
        dp, dq = mismatch_pu(network, ybus, voltage)
        rhs = np.concatenate([dp[p_mask], dq[q_mask]])
        history.append(float(np.max(np.abs(rhs))) if rhs.size else 0.0)
        if history[-1] < tol_pu:
            converged = True
            iterations -= 1  # the check above needed no correction step
            break
        jac = polar_jacobian(network, ybus, voltage)
        try:
            step = np.linalg.solve(jac, rhs)
        except np.linalg.LinAlgError:
            return LoadFlowResult(network, "newton-raphson", False, iterations,
                                  voltage, history, "singular Jacobian")
        n_p = int(p_mask.sum())
        theta = np.angle(voltage)
        v_mag = np.abs(voltage)
        theta[p_mask] += step[:n_p]
        v_mag[q_mask] *= 1.0 + step[n_p:]
        voltage = v_mag * np.exp(1j * theta)
    else:
        dp, dq = mismatch_pu(network, ybus, voltage)
        rhs = np.concatenate([dp[p_mask], dq[q_mask]])
        history.append(float(np.max(np.abs(rhs))) if rhs.size else 0.0)
        converged = history[-1] < tol_pu
    return LoadFlowResult(
        network, "newton-raphson", converged, iterations, voltage, history,
        "converged" if converged else f"no convergence in {max_iter} iterations")
