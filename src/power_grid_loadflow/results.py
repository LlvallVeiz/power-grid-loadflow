"""Solved-state container shared by every solver."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .injections import power_injections_pu
from .models import Network
from .ybus import build_ybus


@dataclass
class LoadFlowResult:
    network: Network
    method: str
    converged: bool
    iterations: int
    voltage: np.ndarray                 # complex phasors, pu, bus order
    mismatch_history_pu: list[float] = field(default_factory=list)
    message: str = ""

    # -- per-bus solved quantities ---------------------------------------
    @property
    def v_mag_pu(self) -> np.ndarray:
        return np.abs(self.voltage)

    @property
    def v_angle_deg(self) -> np.ndarray:
        return np.degrees(np.angle(self.voltage))

    @property
    def injections_mva(self) -> np.ndarray:
        """Net complex injection per bus (MW + j MVAr)."""
        return power_injections_pu(build_ybus(self.network), self.voltage) * self.network.base_mva

    @property
    def p_gen_mw(self) -> np.ndarray:
        """Solved generation = net injection + load (exact at every bus)."""
        loads = np.array([b.p_load_mw for b in self.network.buses])
        return self.injections_mva.real + loads

    @property
    def q_gen_mvar(self) -> np.ndarray:
        loads = np.array([b.q_load_mvar for b in self.network.buses])
        return self.injections_mva.imag + loads

    @property
    def final_mismatch_pu(self) -> float:
        return self.mismatch_history_pu[-1] if self.mismatch_history_pu else float("nan")

    @property
    def total_generation_mw(self) -> float:
        return float(self.p_gen_mw.sum())

    @property
    def total_load_mw(self) -> float:
        return self.network.total_load_mw

    @property
    def total_losses_mw(self) -> float:
        """Generation minus load; equals the sum of branch I^2 r losses."""
        return self.total_generation_mw - self.total_load_mw

    @property
    def min_voltage_pu(self) -> float:
        return float(self.v_mag_pu.min())

    @property
    def max_voltage_pu(self) -> float:
        return float(self.v_mag_pu.max())

    def bus_row(self, bus_id: int) -> dict:
        i = self.network.index[bus_id]
        bus = self.network.buses[i]
        return {
            "bus": bus_id,
            "type": bus.bus_type.value,
            "v_pu": float(self.v_mag_pu[i]),
            "angle_deg": float(self.v_angle_deg[i]),
            "p_gen_mw": float(self.p_gen_mw[i]),
            "q_gen_mvar": float(self.q_gen_mvar[i]),
            "p_load_mw": bus.p_load_mw,
            "q_load_mvar": bus.q_load_mvar,
        }

    def bus_table(self) -> list[dict]:
        return [self.bus_row(b.bus_id) for b in self.network.buses]

    def summary(self) -> dict:
        return {
            "network": self.network.name,
            "method": self.method,
            "converged": self.converged,
            "iterations": self.iterations,
            "final_mismatch_pu": self.final_mismatch_pu,
            "base_mva": self.network.base_mva,
            "total_generation_mw": self.total_generation_mw,
            "total_load_mw": self.total_load_mw,
            "total_load_mvar": self.network.total_load_mvar,
            "total_losses_mw": self.total_losses_mw,
            "min_voltage_pu": self.min_voltage_pu,
            "max_voltage_pu": self.max_voltage_pu,
        }
