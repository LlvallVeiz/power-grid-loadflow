"""Built-in study networks.

``ieee9`` is the WSCC 9-bus system as tabulated in Anderson & Fouad,
*Power System Control and Stability* (generator voltage setpoints
1.04/1.025/1.025 pu, loads 125/50, 90/30 and 100/35 MW/MVAr at buses
5, 6 and 8). Note that MATPOWER's ``case9`` is a renumbered variant of
the same network with all generator setpoints at 1.0 pu; the numbering
and setpoints here follow Anderson & Fouad so the solution can be
checked against the widely reproduced published table (see
``validation.py`` and ``docs/VALIDATION.md``).
"""
from __future__ import annotations

from .models import Branch, Bus, BusType, Network

# Published branch ratings (MVA) are study assumptions for loading
# percentages, chosen above base-case flows; they are not part of the
# original Anderson & Fouad data set.
_IEEE9_BRANCHES = [
    # from, to,   r,      x,      b,     rate_mva
    (1, 4, 0.0,    0.0576, 0.0,   250.0),   # step-up transformer
    (4, 5, 0.0100, 0.0850, 0.176, 250.0),
    (4, 6, 0.0170, 0.0920, 0.158, 250.0),
    (5, 7, 0.0320, 0.1610, 0.306, 250.0),
    (6, 9, 0.0390, 0.1700, 0.358, 150.0),
    (7, 8, 0.0085, 0.0720, 0.149, 250.0),
    (8, 9, 0.0119, 0.1008, 0.209, 150.0),
    (2, 7, 0.0,    0.0625, 0.0,   250.0),   # step-up transformer
    (3, 9, 0.0,    0.0586, 0.0,   300.0),   # step-up transformer
]


def ieee9() -> Network:
    buses = [
        Bus(1, BusType.SLACK, v_set_pu=1.04, base_kv=16.5, name="Gen 1 (slack)"),
        Bus(2, BusType.PV, p_gen_mw=163.0, v_set_pu=1.025, base_kv=18.0, name="Gen 2"),
        Bus(3, BusType.PV, p_gen_mw=85.0, v_set_pu=1.025, base_kv=13.8, name="Gen 3"),
        Bus(4, BusType.PQ, base_kv=230.0),
        Bus(5, BusType.PQ, p_load_mw=125.0, q_load_mvar=50.0, base_kv=230.0, name="Load A"),
        Bus(6, BusType.PQ, p_load_mw=90.0, q_load_mvar=30.0, base_kv=230.0, name="Load B"),
        Bus(7, BusType.PQ, base_kv=230.0),
        Bus(8, BusType.PQ, p_load_mw=100.0, q_load_mvar=35.0, base_kv=230.0, name="Load C"),
        Bus(9, BusType.PQ, base_kv=230.0),
    ]
    branches = [Branch(f, t, r, x, b, rate_mva=rate)
                for f, t, r, x, b, rate in _IEEE9_BRANCHES]
    return Network("IEEE 9-bus (WSCC)", 100.0, buses, branches,
                   "Anderson & Fouad WSCC 9-bus system, 100 MVA base.")


def three_bus() -> Network:
    """Hand-checkable triangle: slack + PV + PQ, one tapped transformer."""
    buses = [
        Bus(1, BusType.SLACK, v_set_pu=1.02, name="Slack"),
        Bus(2, BusType.PV, p_gen_mw=60.0, v_set_pu=1.01, name="PV generator"),
        Bus(3, BusType.PQ, p_load_mw=110.0, q_load_mvar=40.0, name="Load"),
    ]
    branches = [
        Branch(1, 3, 0.02, 0.06, 0.03, rate_mva=120.0),
        Branch(2, 3, 0.025, 0.075, 0.025, rate_mva=100.0),
        Branch(1, 2, 0.0, 0.04, 0.0, tap_ratio=1.02, rate_mva=90.0, name="1-2 (tap 1.02)"),
    ]
    return Network("Three-bus teaching case", 100.0, buses, branches,
                   "Small slack/PV/PQ triangle with an off-nominal tap.")


def radial_feeder() -> Network:
    """Radial chain showing voltage drop away from the substation."""
    buses = [Bus(1, BusType.SLACK, v_set_pu=1.03, name="Substation")]
    loads = [(2, 18.0, 7.0), (3, 22.0, 9.0), (4, 15.0, 6.0), (5, 12.0, 5.0)]
    buses += [Bus(i, BusType.PQ, p_load_mw=p, q_load_mvar=q) for i, p, q in loads]
    branches = [
        Branch(1, 2, 0.012, 0.030, 0.010, rate_mva=90.0),
        Branch(2, 3, 0.016, 0.040, 0.012, rate_mva=70.0),
        Branch(3, 4, 0.020, 0.048, 0.014, rate_mva=50.0),
        Branch(4, 5, 0.024, 0.055, 0.016, rate_mva=35.0),
    ]
    return Network("Radial feeder", 100.0, buses, branches,
                   "Five-bus radial chain; voltage sags toward the far end.")


def ieee9_stressed(load_factor: float = 1.25) -> Network:
    """IEEE 9-bus with every load scaled up (PV dispatch unchanged)."""
    return ieee9().with_load_scale(load_factor)


SCENARIOS = {
    "ieee9": ieee9,
    "three-bus": three_bus,
    "radial-feeder": radial_feeder,
    "ieee9-stressed": ieee9_stressed,
}


def get_scenario(name: str) -> Network:
    if name not in SCENARIOS:
        raise KeyError(f"unknown scenario {name!r}; choose from {sorted(SCENARIOS)}")
    return SCENARIOS[name]()
