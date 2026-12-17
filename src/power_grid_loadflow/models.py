"""Data model for a balanced, positive-sequence AC power network.

All impedances/admittances are per-unit on ``Network.base_mva``; powers on
buses are MW/MVAr; voltage magnitudes are per-unit; angles are degrees at
the API boundary and radians inside the solvers.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from enum import Enum


class BusType(str, Enum):
    SLACK = "slack"   # V and angle fixed; P and Q solved
    PV = "pv"         # P and V fixed; Q and angle solved
    PQ = "pq"         # P and Q fixed; V and angle solved


@dataclass
class Bus:
    bus_id: int
    bus_type: BusType = BusType.PQ
    p_load_mw: float = 0.0
    q_load_mvar: float = 0.0
    p_gen_mw: float = 0.0
    q_gen_mvar: float = 0.0          # specified only for PQ buses with a fixed-Q source
    v_set_pu: float = 1.0            # slack / PV voltage setpoint; PQ initial guess
    angle_set_deg: float = 0.0       # slack angle reference
    v_min_pu: float = 0.95
    v_max_pu: float = 1.05
    q_min_mvar: float | None = None  # optional generator reactive limits (checked, not enforced)
    q_max_mvar: float | None = None
    base_kv: float | None = None
    shunt_g_pu: float = 0.0          # shunt conductance to ground, pu on base_mva
    shunt_b_pu: float = 0.0          # shunt susceptance to ground (+ = capacitive)
    name: str = ""

    def __post_init__(self) -> None:
        self.bus_type = BusType(self.bus_type)
        if self.v_set_pu <= 0:
            raise ValueError(f"bus {self.bus_id}: v_set_pu must be positive")
        if not 0 < self.v_min_pu < self.v_max_pu:
            raise ValueError(f"bus {self.bus_id}: need 0 < v_min_pu < v_max_pu")
        if (self.q_min_mvar is not None and self.q_max_mvar is not None
                and self.q_min_mvar > self.q_max_mvar):
            raise ValueError(f"bus {self.bus_id}: q_min_mvar > q_max_mvar")
        if not self.name:
            self.name = f"Bus {self.bus_id}"

    @property
    def p_specified_mw(self) -> float:
        """Net active-power injection Pg - Pd (meaningful for PV/PQ buses)."""
        return self.p_gen_mw - self.p_load_mw

    @property
    def q_specified_mvar(self) -> float:
        return self.q_gen_mvar - self.q_load_mvar


@dataclass
class Branch:
    """Pi-model branch: series r+jx, total line charging b, optional tap.

    ``tap_ratio`` is the off-nominal turns ratio on the *from* side
    (1.0 = plain line); ``shift_deg`` is a phase-shifter angle on the
    from side. ``rate_mva`` is the apparent-power limit used for loading
    percentages (``None`` = unrated).
    """
    from_bus: int
    to_bus: int
    r_pu: float
    x_pu: float
    b_pu: float = 0.0
    tap_ratio: float = 1.0
    shift_deg: float = 0.0
    rate_mva: float | None = None
    in_service: bool = True
    name: str = ""

    def __post_init__(self) -> None:
        if self.from_bus == self.to_bus:
            raise ValueError("branch endpoints must differ")
        if self.r_pu == 0.0 and self.x_pu == 0.0:
            raise ValueError(f"branch {self.from_bus}-{self.to_bus}: r and x cannot both be zero")
        if self.r_pu < 0:
            raise ValueError(f"branch {self.from_bus}-{self.to_bus}: negative resistance")
        if self.tap_ratio <= 0:
            raise ValueError(f"branch {self.from_bus}-{self.to_bus}: tap_ratio must be positive")
        if self.rate_mva is not None and self.rate_mva <= 0:
            raise ValueError(f"branch {self.from_bus}-{self.to_bus}: rate_mva must be positive")
        if not self.name:
            self.name = f"{self.from_bus}-{self.to_bus}"

    @property
    def series_admittance(self) -> complex:
        return 1.0 / complex(self.r_pu, self.x_pu)

    @property
    def tap_complex(self) -> complex:
        import cmath
        import math
        return self.tap_ratio * cmath.exp(1j * math.radians(self.shift_deg))


@dataclass
class Network:
    name: str
    base_mva: float
    buses: list[Bus]
    branches: list[Branch] = field(default_factory=list)
    description: str = ""

    def __post_init__(self) -> None:
        if self.base_mva <= 0:
            raise ValueError("base_mva must be positive")
        if not self.buses:
            raise ValueError("network needs at least one bus")
        ids = [b.bus_id for b in self.buses]
        if len(set(ids)) != len(ids):
            raise ValueError(f"duplicate bus ids: {ids}")
        slacks = [b for b in self.buses if b.bus_type is BusType.SLACK]
        if len(slacks) != 1:
            raise ValueError(f"network needs exactly one slack bus, got {len(slacks)}")
        known = set(ids)
        for br in self.branches:
            if br.from_bus not in known or br.to_bus not in known:
                raise ValueError(f"branch {br.name} references an unknown bus")

    # -- lookups ---------------------------------------------------------
    @property
    def bus_ids(self) -> list[int]:
        return [b.bus_id for b in self.buses]

    @property
    def index(self) -> dict[int, int]:
        return {b.bus_id: i for i, b in enumerate(self.buses)}

    def bus(self, bus_id: int) -> Bus:
        return self.buses[self.index[bus_id]]

    @property
    def slack_bus(self) -> Bus:
        return next(b for b in self.buses if b.bus_type is BusType.SLACK)

    def buses_of_type(self, bus_type: BusType) -> list[Bus]:
        return [b for b in self.buses if b.bus_type is bus_type]

    @property
    def total_load_mw(self) -> float:
        return sum(b.p_load_mw for b in self.buses)

    @property
    def total_load_mvar(self) -> float:
        return sum(b.q_load_mvar for b in self.buses)

    # -- topology --------------------------------------------------------
    def connected_components(self, *, only_in_service: bool = True) -> list[set[int]]:
        adjacency: dict[int, set[int]] = {b.bus_id: set() for b in self.buses}
        for br in self.branches:
            if only_in_service and not br.in_service:
                continue
            adjacency[br.from_bus].add(br.to_bus)
            adjacency[br.to_bus].add(br.from_bus)
        seen: set[int] = set()
        components: list[set[int]] = []
        for start in adjacency:
            if start in seen:
                continue
            stack, comp = [start], set()
            while stack:
                node = stack.pop()
                if node in comp:
                    continue
                comp.add(node)
                stack.extend(adjacency[node] - comp)
            seen |= comp
            components.append(comp)
        return components

    def is_connected(self) -> bool:
        return len(self.connected_components()) == 1

    def require_connected(self) -> None:
        comps = self.connected_components()
        if len(comps) != 1:
            raise ValueError(
                f"network '{self.name}' is islanded into {len(comps)} components: "
                + "; ".join(str(sorted(c)) for c in comps))

    # -- transformations (return copies; originals are never mutated) ----
    def copy(self) -> "Network":
        return copy.deepcopy(self)

    def with_load_scale(self, factor: float, *, name_suffix: str | None = None) -> "Network":
        if factor < 0:
            raise ValueError("load scale factor cannot be negative")
        net = self.copy()
        for bus in net.buses:
            bus.p_load_mw *= factor
            bus.q_load_mvar *= factor
        net.name = self.name + (name_suffix if name_suffix is not None else f" (load x{factor:g})")
        return net

    def without_branch(self, branch_name: str) -> "Network":
        net = self.copy()
        hits = [br for br in net.branches if br.name == branch_name]
        if not hits:
            raise KeyError(f"no branch named {branch_name!r}")
        for br in hits:
            br.in_service = False
        net.name = f"{self.name} minus {branch_name}"
        return net
