# /// script
# requires-python = ">=3.9"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Orchestrator: texts x noise grid -> 3 translators -> judge. Usage: uv run run_loop.py --version A"""
import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import judge_tools
import loop_lib as L
from common import add_root_arg, read_csv, write_csv
from noise import add_noise

GRID = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
SEED = 42
STEPS = [("fr", "English", "French"), ("he", "French", "Hebrew"), ("en", "Hebrew", "English")]
FIELDS = ["id", "text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds"]
FIELDS += [f"{p}_{k}" for p in ("tr", "judge") for k in ("input_tokens", "output_tokens", "cost_usd", "seconds")]
log_lock = threading.Lock()


def load_log(path):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue  # truncated line from a crash
            if r.get("complete"):
                rows[r["id"]] = r
    return rows


def append_log(path, row):
    with log_lock:
        need_nl = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n")
        with open(path, "a", encoding="utf-8") as f:
            f.write(("\n" if need_nl else "") + json.dumps(row, ensure_ascii=False) + "\n")


def run_one(task, prompts):
    tid, name, kind, level, original = task
    noisy = add_noise(original, kind, level, SEED)
    cur, calls, outs = noisy, [], {}
    for code, _src, _dst in STEPS:
        cur, st = L.call(prompts[code], cur, "haiku")
        outs[code] = cur
        calls.append(st)
    m = judge_tools.metrics(original, cur)
    j, jst = L.call(prompts["judge"], L.judge_message(original, cur, m), "sonnet", L.parse_judge)
    agg = lambda cs: {k: round(sum(c[k] for c in cs), 6) for k in cs[0]}
    return {"id": tid, "text": name, "noise": kind, "level": level, "seed": SEED, "original": original,
            "noisy": noisy, "fr": outs["fr"], "he": outs["he"], "final": cur, "judge": j, "metrics": m,
            "translators": agg(calls), "translator_calls": calls, "judge_call": jst, "complete": True}


def csv_row(r):
    t, jc = r["translators"], r["judge_call"]
    row = {"id": r["id"], "text": r["text"], "noise": r["noise"], "level": r["level"],
           "cosine_sim": r["metrics"]["cosine_sim"], "levenshtein_sim": r["metrics"]["levenshtein_sim"],
           "judge_score": r["judge"]["score"], "meaning_preserved": str(r["judge"]["meaning_preserved"]).lower()}
    for k in ("input_tokens", "output_tokens", "cost_usd", "seconds"):
        row[k] = round(t[k] + jc[k], 6)
        row["tr_" + k], row["judge_" + k] = t[k], jc[k]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["A", "B"])
    ap.add_argument("--texts", help="comma list, e.g. t1,t2 (default: all texts/t*.txt)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, help="run at most N new loops (cheap pilot)")
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    V = a.version
    prompts = {c: (root / "versions" / V / f"translator-{c}.md").read_text(encoding="utf-8").strip()
               for c, _, _ in STEPS}
    prompts["judge"] = (root / "versions" / "judge.md").read_text(encoding="utf-8").strip()
    files = sorted((root / "texts").glob("t*.txt"))
    if a.texts:
        want = {t.strip() for t in a.texts.split(",")}
        files = [f for f in files if f.stem in want]
    tasks = [(f"{f.stem}-{k}-{lv}", f.stem, k, lv, f.read_text(encoding="utf-8").strip())
             for f in files for k, lv in GRID]
    (root / "runs").mkdir(exist_ok=True)
    (root / "results").mkdir(exist_ok=True)
    logp, csvp = root / "runs" / f"log-{V}.jsonl", root / "results" / f"{V}.csv"
    done = load_log(logp)
    todo = [t for t in tasks if t[0] not in done]
    if a.limit is not None:
        todo = todo[:a.limit]
    print(f"{len(tasks)} loops in grid, {len(tasks) - len([t for t in tasks if t[0] not in done])} already done, running {len(todo)}")
    failed, auth, n = [], None, 0
    ex = ThreadPoolExecutor(max_workers=max(1, a.workers))
    futs = {ex.submit(run_one, t, prompts): t for t in todo}
    try:
        for fu in as_completed(futs):
            t = futs[fu]
            try:
                r = fu.result()
            except L.AuthError as e:
                auth = str(e)
                ex.shutdown(wait=False, cancel_futures=True)
                break
            except Exception as e:
                failed.append(t[0])
                print(f"[FAILED] {t[0]}: {e}", file=sys.stderr)
                continue
            append_log(logp, r)
            done[r["id"]] = r
            n += 1
            print(f"[{n:>2}/{len(todo)}] {r['text']} {r['noise']} {r['level']} cos {r['metrics']['cosine_sim']:.2f} "
                  f"judge {r['judge']['score']} {'ok' if r['judge']['meaning_preserved'] else 'x'}", flush=True)
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    rows = sorted(done.values(), key=lambda r: (r["text"], r["noise"], r["level"]))
    write_csv(csvp, [csv_row(r) for r in rows], FIELDS)
    new = [done[t[0]] for t in todo if t[0] in done]
    tot = lambda k: sum(r["translators"][k] + r["judge_call"][k] for r in new)
    print(f"saved {csvp} ({len(rows)} rows) · {logp}\nthis run: {len(new)} loops, {tot('input_tokens')} tokens in, "
          f"{tot('output_tokens')} out, ${tot('cost_usd'):.4f}")
    if auth:
        print(f"ABORTED: {auth}. Fix login/limit and rerun the same command; "
              "finished loops are kept and will be skipped.", file=sys.stderr)
        return 3
    if failed:
        print(f"{len(failed)} loops failed (no rows written): {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
