"""Shared figure style and result bookkeeping for the simulation scripts."""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "sim", "results")
os.makedirs(RESULTS, exist_ok=True)

C = dict(blue="#2a6f97", orange="#e07a1f", green="#3a8f5c", red="#c0392b",
         grey="#6b6b6b", purple="#7b5ea7", light="#d9e6ef", gold="#c9a227")

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 200, "font.size": 9,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.25, "axes.titleweight": "bold",
    "axes.titlesize": 10, "legend.frameon": False, "font.family": "DejaVu Sans",
})


def save(fig, name):
    path = os.path.join(RESULTS, name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("  wrote", os.path.relpath(path, ROOT))
    return path


def record(section, data):
    """Merge a dict of headline results into sim/results/summary.json."""
    path = os.path.join(RESULTS, "summary.json")
    allr = {}
    if os.path.exists(path):
        with open(path) as f:
            allr = json.load(f)
    allr[section] = data
    with open(path, "w") as f:
        json.dump(allr, f, indent=2, default=float)
