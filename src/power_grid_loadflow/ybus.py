"""Bus admittance matrix (Ybus) construction, pi model with tap/shift.

For a branch f->t with series admittance ys, total charging b and complex
tap ``a`` on the from side, the branch admittance block (MATPOWER
convention) is::

    Yff = (ys + j b/2) / |a|^2      Yft = -ys / conj(a)
    Ytf = -ys / a                   Ytt =  ys + j b/2
"""
from __future__ import annotations

import numpy as np

from .models import Branch, Network


def branch_admittance_block(branch: Branch) -> tuple[complex, complex, complex, complex]:
    """Return (Yff, Yft, Ytf, Ytt) for one branch."""
    ys = branch.series_admittance
    y_shunt_half = 0.5j * branch.b_pu
    a = branch.tap_complex
    y_ff = (ys + y_shunt_half) / (a * a.conjugate())
    y_ft = -ys / a.conjugate()
    y_tf = -ys / a
    y_tt = ys + y_shunt_half
    return y_ff, y_ft, y_tf, y_tt


def build_ybus(network: Network) -> np.ndarray:
    """Dense Ybus (complex, pu) in ``network.buses`` order."""
    n = len(network.buses)
    ybus = np.zeros((n, n), dtype=complex)
    idx = network.index
    for bus in network.buses:
        i = idx[bus.bus_id]
        ybus[i, i] += complex(bus.shunt_g_pu, bus.shunt_b_pu)
    for br in network.branches:
        if not br.in_service:
            continue
        f, t = idx[br.from_bus], idx[br.to_bus]
        y_ff, y_ft, y_tf, y_tt = branch_admittance_block(br)
        ybus[f, f] += y_ff
        ybus[f, t] += y_ft
        ybus[t, f] += y_tf
        ybus[t, t] += y_tt
    return ybus
