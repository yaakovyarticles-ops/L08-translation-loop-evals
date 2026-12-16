"""Blind labelling sheet: 10 rows of results/A.csv (seed 1), no scores. Usage: uv run make_human.py"""
import argparse
import random
import sys
from pathlib import Path

from common import add_root_arg, read_csv, write_csv

N, SEED, MIN_HARD = 10, 1, 4
# The judge score of t1-none-0.0 (pilot loop) was seen before labelling, so it is not blind:
# swapped for another text in the same noise condition.
SWAP = {"t1-none-0.0": "t2-none-0.0"}


def main():
    ap = argparse.ArgumentParser()
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    out = root / "results" / "human.csv"
    if out.exists() and any((r.get("human_kept") or "").strip() for r in read_csv(out)):
        sys.exit(f"{out} already has human labels; refusing to overwrite. Move it away first.")
    rows = read_csv(root / "results" / "A.csv")
    rng = random.Random(SEED)
    hard = [r for r in rows if r["level"] == "0.4"]
    rest = [r for r in rows if r["level"] != "0.4"]
    k = min(MIN_HARD, len(hard), N)
    pick = rng.sample(hard, k)
    pick += rng.sample(rest, min(N - k, len(rest)))
    if len(pick) < N:  # tiny A.csv: top up from remaining 0.4 rows
        left = [r for r in hard if r not in pick]
        pick += rng.sample(left, min(N - len(pick), len(left)))
    by_id, ids = {r["id"]: r for r in rows}, {r["id"] for r in pick}
    pick = [by_id[SWAP[r["id"]]] if SWAP.get(r["id"]) in by_id and SWAP[r["id"]] not in ids else r for r in pick]
    rng.shuffle(pick)
    logp = root / "runs" / "log-A.jsonl"
    import json
    log = {}
    for line in logp.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
            log[r["id"]] = r
        except ValueError:
            pass
    out_rows = [{"id": r["id"], "original": log[r["id"]]["original"], "final": log[r["id"]]["final"],
                 "human_kept": ""} for r in pick]
    write_csv(out, out_rows, ["id", "original", "final", "human_kept"], bom=True)
    print(f"wrote {out}: {len(out_rows)} rows ({sum(r['level'] == '0.4' for r in pick)} at level 0.4). "
          "Fill human_kept with yes/no, then run confusion.py")


if __name__ == "__main__":
    main()
