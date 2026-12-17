"""JSON import/export of networks (the format used in examples/scenarios)."""
from __future__ import annotations

import json
from pathlib import Path

from .models import Branch, Bus, BusType, Network

_BUS_FIELDS = ("bus_id", "bus_type", "p_load_mw", "q_load_mvar", "p_gen_mw",
               "q_gen_mvar", "v_set_pu", "angle_set_deg", "v_min_pu", "v_max_pu",
               "q_min_mvar", "q_max_mvar", "base_kv", "shunt_g_pu", "shunt_b_pu", "name")
_BRANCH_FIELDS = ("from_bus", "to_bus", "r_pu", "x_pu", "b_pu", "tap_ratio",
                  "shift_deg", "rate_mva", "in_service", "name")


def network_to_dict(network: Network) -> dict:
    buses = []
    for bus in network.buses:
        row = {f: getattr(bus, f) for f in _BUS_FIELDS}
        row["bus_type"] = bus.bus_type.value
        buses.append(row)
    branches = [{f: getattr(br, f) for f in _BRANCH_FIELDS} for br in network.branches]
    return {"name": network.name, "base_mva": network.base_mva,
            "description": network.description, "buses": buses, "branches": branches}


def network_from_dict(data: dict) -> Network:
    buses = []
    for row in data["buses"]:
        kwargs = {k: v for k, v in row.items() if k in _BUS_FIELDS}
        kwargs["bus_type"] = BusType(kwargs.get("bus_type", "pq"))
        buses.append(Bus(**kwargs))
    branches = [Branch(**{k: v for k, v in row.items() if k in _BRANCH_FIELDS})
                for row in data.get("branches", [])]
    return Network(data.get("name", "Imported network"), float(data["base_mva"]),
                   buses, branches, data.get("description", ""))


def save_network_json(network: Network, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(network_to_dict(network), indent=2) + "\n", encoding="utf-8")
    return path


def load_network_json(path: str | Path) -> Network:
    return network_from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
