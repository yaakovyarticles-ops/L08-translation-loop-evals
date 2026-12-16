# /// script
# requires-python = ">=3.9"
# dependencies = ["matplotlib"]
# ///
"""Judge agent and 'cosine >= 0.85' vs human labels -> results/confusion.md + confusion.png."""
import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import add_root_arg, read_csv

THRESH = 0.85


def stats(pred, truth):
    tp = sum(p and t for p, t in zip(pred, truth))
    fp = sum(p and not t for p, t in zip(pred, truth))
    fn = sum(t and not p for p, t in zip(pred, truth))
    tn = sum(not p and not t for p, t in zip(pred, truth))
    d = lambda x, y: x / y if y else float("nan")
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, acc=d(tp + tn, len(truth)), prec=d(tp, tp + fp), rec=d(tp, tp + fn))


def main():
    ap = argparse.ArgumentParser()
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    human = read_csv(root / "results" / "human.csv")
    labels = [(r.get("human_kept") or "").strip().lower() for r in human]
    bad = [h["id"] for h, v in zip(human, labels) if v not in ("yes", "no")]
    if bad:
        sys.exit(f"human.csv: human_kept is missing or not yes/no for {len(bad)} row(s): {', '.join(bad)}. "
                 "Label every row with yes or no, then rerun.")
    auto = {r["id"]: r for r in read_csv(root / "results" / "A.csv")}
    missing = [h["id"] for h in human if h["id"] not in auto]
    if missing:
        sys.exit(f"ids not found in A.csv: {', '.join(missing)}")
    truth = [v == "yes" for v in labels]
    rows = [auto[h["id"]] for h in human]
    res = {"judge agent": stats([r["meaning_preserved"].lower() == "true" for r in rows], truth),
           f"cosine >= {THRESH}": stats([float(r["cosine_sim"]) >= THRESH for r in rows], truth)}
    lines = ["# Confusion matrices vs human labels", "", f"Positive = meaning kept. n = {len(truth)}.", "",
             "| predictor | TP | FP | FN | TN | acc | prec | rec |", "|---|---|---|---|---|---|---|---|"]
    for name, s in res.items():
        lines.append(f"| {name} | {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | "
                     f"{s['acc']:.2f} | {s['prec']:.2f} | {s['rec']:.2f} |")
    best = max(res, key=lambda k: res[k]["acc"])
    tie = res["judge agent"]["acc"] == res[f"cosine >= {THRESH}"]["acc"]
    lines += ["", "Agrees more with the humans: " + ("tie (equal accuracy)" if tie else best) + "."]
    (root / "results" / "confusion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6))
    for ax, (name, s) in zip(axes, res.items()):
        ax.imshow([[s["TP"], s["FN"]], [s["FP"], s["TN"]]], cmap="Blues")
        for i, row in enumerate([[s["TP"], s["FN"]], [s["FP"], s["TN"]]]):
            for j, v in enumerate(row):
                ax.text(j, i, v, ha="center", va="center", fontsize=16, bbox=dict(facecolor="white", edgecolor="none", pad=4))
        ax.set_xticks([0, 1], ["pred yes", "pred no"])
        ax.set_yticks([0, 1], ["human yes", "human no"])
        ax.set_title(f"{name} (acc {s['acc']:.2f})")
    fig.tight_layout()
    fig.savefig(root / "results" / "confusion.png", dpi=130)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
