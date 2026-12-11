"""Replay your own Claude Code transcripts through the status line tiers.

Reads ~/.claude/projects/*/*.jsonl (main thread only, subagents skipped) and prints
aggregate counts: how big sessions got, how many model turns ran at 100k+ tokens,
and how often Claude Code compacted. Prints numbers only, no paths or text.

Run: python -I evals/replay.py [--since YYYY-MM-DD] [--json]
"""
import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from statusline import WARN_TOKENS, context_tokens  # noqa: E402

BUCKETS = [(0, "<100k"), (100_000, "100k-200k"), (200_000, "200k-367k"), (367_000, "367k+")]


def bucket(n):
    label = BUCKETS[0][1]
    for floor, name in BUCKETS:
        if n >= floor:
            label = name
    return label


def scan(path, since):
    peak, turns, warm, compacts, first, last = 0, 0, 0, 0, None, None
    seen = set()  # one API response is written as one record per content block
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("isSidechain"):
                continue
            ts = rec.get("timestamp") or ""
            if since and ts and ts[:10] < since:
                continue
            if ts:
                first = min(first or ts[:10], ts[:10])
                last = max(last or ts[:10], ts[:10])
            if rec.get("type") == "system" and rec.get("subtype") == "compact_boundary":
                compacts += 1
            msg = rec.get("message") if rec.get("type") == "assistant" else None
            usage = msg.get("usage") if isinstance(msg, dict) else None
            if not isinstance(usage, dict):
                continue
            mid = msg.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            tokens = context_tokens({"current_usage": usage})
            if tokens is None:
                continue
            turns += 1
            warm += tokens >= WARN_TOKENS
            peak = max(peak, tokens)
    return {"peak": peak, "turns": turns, "warm": warm, "compacts": compacts, "first": first, "last": last}


def safe_scan(path, since):
    """None on a read error, so no path reaches a traceback."""
    try:
        return scan(path, since)
    except OSError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="only records on or after this date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = os.path.join(os.environ.get("CLAUDE_HOME") or os.path.expanduser("~/.claude"), "projects")
    scanned = [safe_scan(p, args.since) for p in glob.glob(os.path.join(root, "*", "*.jsonl"))]
    unreadable = sum(s is None for s in scanned)
    sessions = [s for s in scanned if s and s["turns"]]
    dist = {name: 0 for _, name in BUCKETS}
    for s in sessions:
        dist[bucket(s["peak"])] += 1
    turns = sum(s["turns"] for s in sessions)
    warm = sum(s["warm"] for s in sessions)
    firsts = sorted(s["first"] for s in sessions if s["first"])
    lasts = sorted(s["last"] for s in sessions if s["last"])
    out = {
        "sessions": len(sessions),
        "date_range": [firsts[0], lasts[-1]] if firsts else None,
        "peak_context": dist,
        "sessions_past_100k": sum(s["peak"] >= WARN_TOKENS for s in sessions),
        "model_turns": turns,
        "model_turns_at_100k_plus": warm,
        "share_turns_at_100k_plus": round(warm / turns, 3) if turns else 0,
        "sessions_with_auto_or_manual_compact": sum(s["compacts"] > 0 for s in sessions),
        "compacts": sum(s["compacts"] for s in sessions),
        "unreadable_files": unreadable,
    }
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for k, v in out.items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
