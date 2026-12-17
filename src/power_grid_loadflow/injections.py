"""Power-injection equations S = V .* conj(Ybus @ V) and specified powers."""
from __future__ import annotations

import numpy as np

from .models import BusType, Network


def specified_injections_pu(network: Network) -> tuple[np.ndarray, np.ndarray]:
    """(P_spec, Q_spec) net injections in pu, in bus order."""
    p = np.array([b.p_specified_mw for b in network.buses], dtype=float) / network.base_mva
    q = np.array([b.q_specified_mvar for b in network.buses], dtype=float) / network.base_mva
    return p, q


def bus_currents(ybus: np.ndarray, voltage: np.ndarray) -> np.ndarray:
    return ybus @ voltage


def power_injections_pu(ybus: np.ndarray, voltage: np.ndarray) -> np.ndarray:
    """Complex net injection at every bus, pu (positive = into the network)."""
    return voltage * np.conj(bus_currents(ybus, voltage))


def flat_start(network: Network) -> np.ndarray:
    """Flat-start voltage phasors: setpoints at slack/PV, 1.0 pu at PQ."""
    v = np.empty(len(network.buses), dtype=complex)
    for i, bus in enumerate(network.buses):
        mag = bus.v_set_pu if bus.bus_type in (BusType.SLACK, BusType.PV) else 1.0
        ang = np.radians(bus.angle_set_deg) if bus.bus_type is BusType.SLACK else 0.0
        v[i] = mag * np.exp(1j * ang)
    return v


def mismatch_pu(network: Network, ybus: np.ndarray, voltage: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(dP, dQ) = specified - calculated, pu, full-length vectors.

    Only dP at non-slack buses and dQ at PQ buses are equations of the
    power-flow problem; the other entries are returned for reporting.
    """
    s_calc = power_injections_pu(ybus, voltage)
    p_spec, q_spec = specified_injections_pu(network)
    return p_spec - s_calc.real, q_spec - s_calc.imag


def equation_masks(network: Network) -> tuple[np.ndarray, np.ndarray]:
    """Boolean masks: buses with a P equation (non-slack), with a Q equation (PQ)."""
    p_mask = np.array([b.bus_type is not BusType.SLACK for b in network.buses])
    q_mask = np.array([b.bus_type is BusType.PQ for b in network.buses])
    return p_mask, q_mask
