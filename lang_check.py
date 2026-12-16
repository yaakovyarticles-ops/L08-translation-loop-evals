"""Script/language sanity check of the logged loops -> results/lang_check.md (no judge scores).

Rule, on letters only (digits, punctuation, spaces and markup ignored):
  he:  hebrew     = Hebrew share >= 90% and zero Arabic letters
       not_hebrew = Hebrew share < 50%
       mixed      = anything else (e.g. some Arabic words, or lots of Latin commentary)
  fr, final: wrong script if Latin share < 90% (commentary heuristic: see COMMENT_RE / length ratio)
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

from common import add_root_arg

COMMENT_RE = re.compile(r"\b(i cannot|i can't|i'm sorry|i apologi[sz]e|here is|here's|note:|translation:|"
                        r"unable to|the text you|you provided|please provide|as an ai)\b|הנה התרגום|הערה:", re.I)


def script_counts(text):
    c = {"hebrew": 0, "arabic": 0, "latin": 0, "other": 0}
    for ch in text:
        if not ch.isalpha():
            continue
        o = ord(ch)
        if 0x590 <= o <= 0x5FF or 0xFB1D <= o <= 0xFB4F:
            c["hebrew"] += 1
        elif 0x600 <= o <= 0x6FF or 0x750 <= o <= 0x77F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
            c["arabic"] += 1
        elif unicodedata.name(ch, "").startswith("LATIN"):
            c["latin"] += 1
        else:
            c["other"] += 1
    return c


def share(c, k):
    t = sum(c.values())
    return c[k] / t if t else 0.0


def classify_he(text):
    c = script_counts(text)
    h = share(c, "hebrew")
    if h >= 0.9 and c["arabic"] == 0:
        return "hebrew"
    return "not_hebrew" if h < 0.5 else "mixed"


def latin_ok(text):
    return share(script_counts(text), "latin") >= 0.9


def commentary(r):
    fin, orig = r["final"], r["original"]
    ratio = len(fin) / max(1, len(orig))
    return bool(COMMENT_RE.search(fin)) or ratio > 1.6 or ratio < 0.5


def load(path):
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("complete"):
                rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    add_root_arg(ap)
    a = ap.parse_args()
    root = Path(a.root)
    out = ["# Language check of the translation loops", "", "Rule (letters only; digits, punctuation, markup ignored):", "",
           "- `he` is **hebrew** if Hebrew letters >= 90% and there are zero Arabic letters; **not_hebrew** if Hebrew < 50%; "
           "**mixed** otherwise.",
           "- `fr` and `final` are flagged as wrong script if Latin letters < 90%.",
           "- `final` is flagged as possible commentary if it matches a refusal/preamble phrase or its length is "
           "outside 0.5x-1.6x of the original (heuristic, check by eye).", ""]
    for v in ("A", "B"):
        rows = load(root / "runs" / f"log-{v}.jsonl")
        if not rows:
            continue
        cls = {r["id"]: classify_he(r["he"]) for r in rows}
        cnt = {k: sum(x == k for x in cls.values()) for k in ("hebrew", "mixed", "not_hebrew")}
        out += [f"## Version {v} ({len(rows)} loops)", "",
                f"- he: hebrew {cnt['hebrew']}, mixed {cnt['mixed']}, not_hebrew {cnt['not_hebrew']}",
                f"- he containing any Arabic letter: {sum(script_counts(r['he'])['arabic'] > 0 for r in rows)}",
                f"- mixed ids: {', '.join(sorted(i for i, k in cls.items() if k == 'mixed')) or 'none'}",
                f"- not_hebrew ids: {', '.join(sorted(i for i, k in cls.items() if k == 'not_hebrew')) or 'none'}",
                f"- fr in wrong script: {', '.join(sorted(r['id'] for r in rows if not latin_ok(r['fr']))) or 'none'}",
                f"- final in wrong script: {', '.join(sorted(r['id'] for r in rows if not latin_ok(r['final']))) or 'none'}",
                f"- final possible commentary: {', '.join(sorted(r['id'] for r in rows if commentary(r))) or 'none'}", ""]
    (root / "results").mkdir(exist_ok=True)
    (root / "results" / "lang_check.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
