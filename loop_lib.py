"""Calling the claude CLI (one fresh process per call) and parsing judge replies."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

AUTH_RE = re.compile(r"oauth|authenticat|not logged in|/login|invalid api key|"
                     r"credit balance|unauthorized|\b401\b|session expired", re.I)
LIMIT_RE = re.compile(r"usage limit|limit reached|hit your .{0,40}limit|rate.?limit|resets? (at|in) |\b429\b", re.I)
RETRIES = 3          # transient errors: retried up to 3 times
TIMEOUT = 240
BOOLS = ("meaning_preserved", "names_ok", "numbers_ok", "negation_ok", "invented")


class AuthError(Exception):
    pass


class LimitError(AuthError):
    """Usage/rate limit message from the CLI: abort, never record it as a result."""


class CallError(Exception):
    pass


def _once(system, text, model):
    exe = shutil.which("claude")
    if not exe:
        raise CallError("claude executable not found on PATH")
    cmd = [exe, "-p", "--model", model, "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence",
           "--system-prompt", system, "--output-format", "json"]
    with tempfile.TemporaryDirectory(prefix="l08-neutral-") as cwd:  # no project/user context
        t0 = time.time()
        try:
            p = subprocess.run(cmd, input=text, capture_output=True, text=True,
                               encoding="utf-8", cwd=cwd, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            raise CallError("timeout")
        sec = time.time() - t0
    raw = (p.stdout or "") + "\n" + (p.stderr or "")
    try:
        d = json.loads(p.stdout)
    except (ValueError, TypeError):
        d = None
    failed = p.returncode != 0 or not isinstance(d, dict) or d.get("is_error")
    if failed:
        msg = (d.get("result") if isinstance(d, dict) else None) or raw.strip()[:300]
        if LIMIT_RE.search(str(msg)):
            raise LimitError("usage/rate limit: " + str(msg)[:200])
        if AUTH_RE.search(str(msg)) or AUTH_RE.search(raw):
            raise AuthError(str(msg)[:300])
        raise CallError(f"rc={p.returncode} is_error={isinstance(d, dict) and d.get('is_error')}: {str(msg)[:200]}")
    out = d.get("result")
    if not isinstance(out, str) or not out.strip():
        raise CallError("empty result")
    if d.get("api_error_status") == 429 or (len(out) < 300 and LIMIT_RE.search(out)):
        raise LimitError("usage/rate limit: " + out.strip()[:200])
    u = d.get("usage") or {}
    tin = sum(int(u.get(k) or 0) for k in
              ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return out.strip(), {"input_tokens": tin, "output_tokens": int(u.get("output_tokens") or 0),
                         "cost_usd": float(d.get("total_cost_usd") or 0), "seconds": round(sec, 3)}


def call(system, text, model, check=None):
    """Return (output, stats). check(output) may raise ValueError -> treated as transient."""
    last = None
    for attempt in range(RETRIES + 1):
        if attempt:
            time.sleep(float(os.environ.get("L08_BACKOFF", "2")) * 2 ** (attempt - 1))
        try:
            out, st = _once(system, text, model)
            return (check(out) if check else out), st
        except (CallError, ValueError) as e:
            last = e
    raise CallError(f"gave up after {RETRIES + 1} attempts: {last}")


def parse_judge(reply):
    """Extract the first {...} JSON object from the reply and validate it."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", reply):
        try:
            obj, _ = dec.raw_decode(reply[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict):
            break
    else:
        raise ValueError("no JSON object in judge reply")
    s = obj.get("score")
    if isinstance(s, bool) or not isinstance(s, (int, float)) or s != int(s) or not 1 <= s <= 5:
        raise ValueError(f"bad score: {s!r}")
    for k in BOOLS:
        if not isinstance(obj.get(k), bool):
            raise ValueError(f"field {k} missing or not boolean")
    obj["score"] = int(s)
    return obj


def judge_message(original, final, m):
    return ("ORIGINAL:\n" + original + "\n\nFINAL:\n" + final + "\n\n"
            "NOTE: judge_tools.py was ALREADY run on these two texts; do not run it "
            "again (you have no tools). Its JSON output:\n" + json.dumps(m) +
            "\n\nNow apply the rubric and reply with the JSON object only.")
