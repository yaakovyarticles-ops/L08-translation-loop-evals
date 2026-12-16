"""Shared helpers: data root (override with --root or env L08_ROOT) and CSV I/O."""
import csv
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def add_root_arg(ap):
    ap.add_argument("--root", default=os.environ.get("L08_ROOT", str(HERE)),
                    help="data root holding texts/, runs/, results/, versions/")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields, bom=False):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
