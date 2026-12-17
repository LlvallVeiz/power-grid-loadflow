"""Matplotlib figures: network diagram, voltage profile, convergence.

Every figure is drawn from a real solved ``LoadFlowResult``; nothing is
hard-coded. The README preview is the two-panel figure from
:func:`save_preview`.
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.cm import ScalarMappable  # noqa: E402
from matplotlib.colors import Normalize  # noqa: E402

from .flows import branch_flows  # noqa: E402
from .metrics import headline_metrics  # noqa: E402
from .models import BusType, Network  # noqa: E402
from .results import LoadFlowResult  # noqa: E402

# Hand-placed one-line-diagram coordinates for the IEEE 9-bus ring.
_IEEE9_XY = {1: (0.0, 2.6), 2: (3.4, 2.6), 3: (6.8, 2.6),
             4: (0.0, 1.2), 7: (3.4, 1.2), 9: (6.8, 1.2),
             5: (0.0, 0.0), 8: (3.4, 0.0), 6: (6.8, 0.0)}


def bus_positions(network: Network) -> dict[int, tuple[float, float]]:
    if set(network.bus_ids) == set(_IEEE9_XY) and len(network.branches) == 9:
        return dict(_IEEE9_XY)
    n = len(network.buses)
    return {bus.bus_id: (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
            for i, bus in enumerate(network.buses)}


def _draw_network(ax, result: LoadFlowResult) -> None:
    network = result.network
    pos = bus_positions(network)
    flows = {f.name: f for f in branch_flows(result)}
    norm = Normalize(vmin=0.97, vmax=1.05)
    cmap = plt.get_cmap("RdYlGn")
    for br in network.branches:
        flow = flows[br.name]
        x = [pos[br.from_bus][0], pos[br.to_bus][0]]
        y = [pos[br.from_bus][1], pos[br.to_bus][1]]
        width = 0.8 + 3.2 * min(flow.s_from_mva, 200.0) / 200.0
        style = "-" if br.in_service else (0, (3, 3))
        ax.plot(x, y, color="#44546a", lw=width, ls=style, zorder=1, alpha=0.85)
        if br.in_service and flow.s_from_mva > 1.0:
            dx, dy = x[1] - x[0], y[1] - y[0]
            length = max((dx * dx + dy * dy) ** 0.5, 1e-9)
            # Offset perpendicular to the branch so crossing labels separate.
            ox, oy = -dy / length * 0.16, dx / length * 0.16
            ax.annotate(f"{abs(flow.p_from_mw):.0f} MW",
                        ((x[0] + x[1]) / 2 + ox, (y[0] + y[1]) / 2 + oy),
                        fontsize=7.5, ha="center", va="center", zorder=3,
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85))
    markers = {BusType.SLACK: "s", BusType.PV: "^", BusType.PQ: "o"}
    for i, bus in enumerate(network.buses):
        v = float(result.v_mag_pu[i])
        ax.scatter(*pos[bus.bus_id], s=430, marker=markers[bus.bus_type],
                   color=cmap(norm(v)), edgecolors="#1a1a2e", linewidths=1.2, zorder=4)
        ax.annotate(str(bus.bus_id), pos[bus.bus_id], fontsize=10, fontweight="bold",
                    ha="center", va="center", zorder=5)
        ax.annotate(f"{v:.3f} pu", (pos[bus.bus_id][0], pos[bus.bus_id][1] - 0.34),
                    fontsize=8, ha="center", va="top", zorder=5)
    ax.set_title("One-line diagram: node colour = voltage, edge label = |P| flow",
                 fontsize=10)
    ax.set_axis_off()
    ax.margins(0.14)
    sm = ScalarMappable(norm=norm, cmap=cmap)
    ax.figure.colorbar(sm, ax=ax, shrink=0.75, label="Bus voltage (pu)")


def _draw_voltage_profile(ax, result: LoadFlowResult) -> None:
    ids = result.network.bus_ids
    v = result.v_mag_pu
    colors = ["#c0392b" if (x < 0.95 or x > 1.05) else "#2471a3" for x in v]
    ax.bar([str(i) for i in ids], v, color=colors, alpha=0.88)
    ax.axhline(1.0, color="#1a1a2e", lw=1)
    ax.axhspan(0.95, 1.05, color="#2471a3", alpha=0.08)
    ax.axhline(0.95, color="#c0392b", ls="--", lw=1)
    ax.axhline(1.05, color="#c0392b", ls="--", lw=1)
    for i, value in enumerate(v):
        ax.annotate(f"{value:.3f}", (i, value + 0.004), fontsize=8, ha="center")
    ax.set_ylim(0.90, 1.09)
    ax.set_xlabel("Bus")
    ax.set_ylabel("Voltage magnitude (pu)")
    ax.set_title("Bus voltage profile (band 0.95-1.05 pu)", fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    ax2 = ax.twinx()
    ax2.plot([str(i) for i in ids], result.v_angle_deg, color="#b9770e",
             marker="D", ms=4, lw=1.4)
    ax2.set_ylabel("Voltage angle (deg)", color="#b9770e")
    ax2.tick_params(axis="y", labelcolor="#b9770e")


def save_preview(result: LoadFlowResult, path: str | Path) -> Path:
    metrics = headline_metrics(result)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2),
                             gridspec_kw={"width_ratios": [1.25, 1]})
    _draw_network(axes[0], result)
    _draw_voltage_profile(axes[1], result)
    fig.suptitle(
        f"{result.network.name} - Newton-Raphson load flow: "
        f"{metrics['iterations']} iterations, losses {metrics['losses_mw']:.2f} MW, "
        f"V {metrics['min_voltage_pu']:.3f}-{metrics['max_voltage_pu']:.3f} pu, "
        f"max branch loading {metrics['max_loading_pct']:.1f}%",
        fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=170)
    plt.close(fig)
    return path


def save_voltage_profile(result: LoadFlowResult, path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.4))
    _draw_voltage_profile(ax, result)
    ax.set_title(f"{result.network.name}: bus voltage profile", fontsize=11)
    fig.tight_layout()
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160); plt.close(fig)
    return path


def save_branch_loading(result: LoadFlowResult, path: str | Path) -> Path:
    flows = [f for f in branch_flows(result) if f.loading_pct is not None]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    values = [f.loading_pct for f in flows]
    ax.bar([f.name for f in flows], values,
           color=["#c0392b" if v > 100 else "#2471a3" for v in values], alpha=0.88)
    ax.axhline(100, color="#c0392b", ls="--", lw=1.2, label="Rating")
    for i, value in enumerate(values):
        ax.annotate(f"{value:.0f}%", (i, value + 1.5), fontsize=8, ha="center")
    ax.set_ylabel("Loading (% of rating)")
    ax.set_xlabel("Branch")
    ax.set_title(f"{result.network.name}: branch loading", fontsize=11)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160); plt.close(fig)
    return path


def save_convergence(results: list[LoadFlowResult], path: str | Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for result in results:
        history = [max(h, 1e-16) for h in result.mismatch_history_pu]
        ax.semilogy(range(len(history)), history, marker="o", ms=3.5,
                    label=f"{result.method} ({result.iterations} iterations)")
    ax.set_xlabel("Iteration (0 = flat start)")
    ax.set_ylabel("Max power mismatch (pu)")
    ax.set_title("Solver convergence on the same network", fontsize=11)
    ax.grid(alpha=0.3, which="both")
    ax.legend()
    fig.tight_layout()
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160); plt.close(fig)
    return path


def save_contingency_chart(outcomes, path: str | Path) -> Path:
    solved = [o for o in outcomes if o.status == "solved"]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    labels = [o.outaged_branch for o in solved]
    ax.bar(labels, [o.min_voltage_pu for o in solved], color="#2471a3", alpha=0.88,
           label="Minimum bus voltage")
    ax.axhline(0.95, color="#c0392b", ls="--", lw=1.2, label="0.95 pu limit")
    for i, outcome in enumerate(solved):
        ax.annotate(f"{outcome.min_voltage_pu:.3f}", (i, outcome.min_voltage_pu + 0.006),
                    fontsize=8, ha="center")
    ax.set_ylim(0.78, 1.03)
    ax.set_xlabel("Outaged branch (N-1)")
    ax.set_ylabel("Minimum bus voltage (pu)")
    ax.set_title("N-1 screening: worst voltage per single-branch outage", fontsize=11)
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160); plt.close(fig)
    return path
