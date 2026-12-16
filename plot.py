# /// script
# requires-python = ">=3.9"
# dependencies = ["matplotlib"]
# ///
"""results/<V>.csv -> results/noise-<V>.png (two panels: char noise, word noise)."""
import argparse
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import add_root_arg, read_csv

LINES = [("cosine_sim", "cosine_sim", 1), ("levenshtein_sim", "levenshtein_sim", 1),
         ("judge_score", "judge_score / 5", 5)]


def means(rows, kind):
    """mean per level for one noise kind; the 'none' row is the 0 point."""
    acc = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["noise"] in (kind, "none"):
            lv = 0.0 if r["noise"] == "none" else float(r["level"])
            for col, _, div in LINES:
                acc[lv][col].append(float(r[col]) / div)
    levels = sorted(acc)
    return levels, {col: [sum(acc[lv][col]) / len(acc[lv][col]) for lv in levels] for col, _, _ in LINES}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    rows = read_csv(root / "results" / f"{a.version}.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for ax, kind in zip(axes, ("char", "word")):
        levels, ys = means(rows, kind)
        for col, label, _ in LINES:
            ax.plot([l * 100 for l in levels], ys[col], marker="o", label=label)
        ax.set_title(f"{kind} noise")
        ax.set_xlabel("noise level (%)")
        ax.set_xticks([0, 20, 40])
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("score (0-1, mean over texts)")
    axes[1].legend(loc="lower left")
    fig.suptitle(f"Translation loop quality vs input noise (version {a.version})")
    fig.tight_layout()
    out = root / "results" / f"noise-{a.version}.png"
    fig.savefig(out, dpi=130)
    print("saved", out)


if __name__ == "__main__":
    main()
