"""Paired one-sided permutation test (sign flips): is version B better than A? -> results/ab.md"""
import argparse
import math
import random
import sys
from pathlib import Path

from common import add_root_arg, read_csv

FLIPS, SEED, ALPHA = 10000, 0, 0.05


def perm_p(diffs, flips=FLIPS, seed=SEED):
    """One-sided p for mean(diff) > 0 with the +1 correction."""
    rng = random.Random(seed)
    n = len(diffs)
    obs = sum(diffs)
    hits = 0
    for _ in range(flips):
        s = sum(d if rng.getrandbits(1) else -d for d in diffs)
        if s >= obs - 1e-9:
            hits += 1
    return (hits + 1) / (flips + 1)


def effect_size(diffs):
    n = len(diffs)
    mean = sum(diffs) / n
    sd = math.sqrt(sum((d - mean) ** 2 for d in diffs) / (n - 1)) if n > 1 else 0.0
    return None if sd < 1e-9 else mean / sd


def analyse(a_rows, b_rows, col):
    key = lambda r: (r["text"], r["noise"], float(r["level"]))
    A, B = {key(r): float(r[col]) for r in a_rows}, {key(r): float(r[col]) for r in b_rows}
    ks = sorted(set(A) & set(B))
    if not ks:
        sys.exit("A.csv and B.csv share no (text, noise, level) pairs")
    diffs = [B[k] - A[k] for k in ks]
    n = len(ks)
    return {"col": col, "n": n, "mean_a": sum(A[k] for k in ks) / n, "mean_b": sum(B[k] for k in ks) / n,
            "diff": sum(diffs) / n, "p": perm_p(diffs), "es": effect_size(diffs),
            "unpaired": sorted(set(A) ^ set(B))}


def clause(name, r):
    if r["p"] < ALPHA:
        return f"on {name} we reject H0 (p = {r['p']:.3f} < 0.05), B scored higher than A by {r['diff']:+.2f} on average"
    return (f"on {name} improvement not shown (p = {r['p']:.3f} >= 0.05; "
            "this does not mean B is worse, only that the data do not show it is better)")


def main():
    ap = argparse.ArgumentParser()
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    ra, rb = read_csv(root / "results" / "A.csv"), read_csv(root / "results" / "B.csv")
    res = {c: analyse(ra, rb, c) for c in ("judge_score", "cosine_sim")}
    n = res["judge_score"]["n"]
    lines = ["# A/B test", "", "H0: version B is not better than version A (one-sided; H1: B > A).", "",
             f"pairs: {n} (matched by text, noise, level); paired permutation test, {FLIPS} sign flips, seed {SEED}, "
             "p = (hits + 1) / (flips + 1)", ""]
    for c, r in res.items():
        es = "n/a (sd of differences = 0)" if r["es"] is None else f"{r['es']:.2f}"
        lines.append(f"- {c}: mean A {r['mean_a']:.3f}, mean B {r['mean_b']:.3f}, diff {r['diff']:+.3f}, "
                     f"p = {r['p']:.4f}, effect size (mean diff / sd diff) = {es}")
    un = res["judge_score"]["unpaired"]
    if un:
        lines.insert(6, "unpaired (failed in one version, excluded): " + ", ".join(f"{t}-{k}-{l}" for t, k, l in un))
    j, c = res["judge_score"], res["cosine_sim"]
    lines += ["", f"Conclusion: {clause('the judge score', j)}; {clause('cosine_sim', c)}."]
    text = "\n".join(lines) + "\n"
    (root / "results" / "ab.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
