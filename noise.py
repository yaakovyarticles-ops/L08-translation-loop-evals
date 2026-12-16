# /// script
# requires-python = ">=3.9"
# ///
"""Reproducible noise injection: char noise (typos) and word noise (random words)."""
import argparse
import random
import re
import sys

ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
NEIGHBOURS = {}
for r, row in enumerate(ROWS):
    for c, ch in enumerate(row):
        near = []
        if c > 0:
            near.append(row[c - 1])
        if c < len(row) - 1:
            near.append(row[c + 1])
        for dr in (-1, 1):
            if 0 <= r + dr < len(ROWS):
                other = ROWS[r + dr]
                near += [other[i] for i in (c - 1, c) if 0 <= i < len(other)]
        NEIGHBOURS[ch] = near

WORDS = ("banana spaceship violin umbrella volcano penguin lantern bicycle "
         "cactus thunder marble compass pyramid saxophone glacier pancake "
         "lighthouse trombone walrus kettle").split()
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")


def _pick(rng, n, level):
    k = min(n, int(round(level * n)))
    return set(rng.sample(range(n), k)) if k else set()


def char_noise(text, level, seed):
    if level <= 0:
        return text
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, ch in enumerate(chars) if ch.isascii() and ch.isalpha()]
    chosen = sorted(letters[i] for i in _pick(rng, len(letters), level))
    deleted, used = set(), set()
    for i in chosen:
        if i in used:
            continue
        op = rng.choice(["replace", "delete", "swap"])
        nxt = i + 1
        can_swap = (nxt < len(chars) and chars[nxt].isascii()
                    and chars[nxt].isalpha() and nxt not in used)
        if op == "swap" and not can_swap:
            op = "replace"
        if op == "replace":
            low = chars[i].lower()
            sub = rng.choice(NEIGHBOURS[low])
            chars[i] = sub.upper() if chars[i].isupper() else sub
        elif op == "delete":
            deleted.add(i)
        else:
            chars[i], chars[nxt] = chars[nxt], chars[i]
            used.add(nxt)
    return "".join(ch for i, ch in enumerate(chars) if i not in deleted)


def word_noise(text, level, seed):
    if level <= 0:
        return text
    rng = random.Random(seed)
    matches = list(WORD_RE.finditer(text))
    chosen = _pick(rng, len(matches), level)
    out, last = [], 0
    for idx, m in enumerate(matches):
        out.append(text[last:m.start()])
        out.append(rng.choice(WORDS) if idx in chosen else m.group())
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def add_noise(text, kind, level, seed):
    if kind == "none" or level <= 0:
        return text
    return (char_noise if kind == "char" else word_noise)(text, level, seed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--type", choices=["char", "word"], required=True)
    ap.add_argument("--level", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    with open(a.file, encoding="utf-8") as f:
        text = f.read()
    sys.stdout.reconfigure(encoding="utf-8")
    print(add_noise(text.strip(), a.type, a.level, a.seed))


if __name__ == "__main__":
    main()
