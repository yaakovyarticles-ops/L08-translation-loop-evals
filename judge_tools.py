# /// script
# requires-python = ">=3.9"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Numeric judge tools: Levenshtein similarity and semantic cosine similarity."""
import json
import sys
import threading

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
_model = None
_lock = threading.Lock()  # load once; encode() is serialised too (not thread-safe)


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def levenshtein_sim(a, b):
    from rapidfuzz.distance import Levenshtein
    m = max(len(a), len(b))
    return 1.0 if m == 0 else 1 - Levenshtein.distance(a, b) / m


def cosine_sim(a, b):
    with _lock:
        v = _get_model().encode([a, b], normalize_embeddings=True)
    return float((v[0] * v[1]).sum())


def metrics(a, b):
    c = cosine_sim(a, b)
    return {"levenshtein_sim": round(levenshtein_sim(a, b), 4),
            "cosine_sim": round(c, 4), "cosine_dist": round(1 - c, 4)}


ORIG = ("Dr. Cohen did not approve the budget for 2025, "
        "because the report arrived late.")
R1 = ("Dr. Cohen did not approve the 2025 budget because "
      "the report came late.")
R3 = ("Dr. Kahn approved the budget for 2025, although "
      "the report arrived late.")


def selftest():
    print(f"{'pair':<14}{'levenshtein':>12}{'cosine':>8}{'cos_dist':>9}")
    res = {}
    for name, r in (("ORIG vs R1", R1), ("ORIG vs R3", R3)):
        m = metrics(ORIG, r)
        res[name] = m
        print(f"{name:<14}{m['levenshtein_sim']:>12.2f}{m['cosine_sim']:>8.2f}"
              f"{m['cosine_dist']:>9.2f}")
    a, b = res["ORIG vs R1"], res["ORIG vs R3"]
    ok = (b["levenshtein_sim"] > a["levenshtein_sim"]
          and a["cosine_sim"] > b["cosine_sim"])
    print("paradox reproduced (R3 higher on levenshtein, lower on cosine):", ok)
    return 0 if ok else 1


def main(argv):
    if argv[:1] == ["--selftest"]:
        return selftest()
    if len(argv) != 2:
        print("usage: judge_tools.py FILE_A FILE_B | --selftest", file=sys.stderr)
        return 2
    texts = []
    for p in argv:
        with open(p, encoding="utf-8") as f:
            texts.append(f.read().strip())
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(metrics(*texts)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
