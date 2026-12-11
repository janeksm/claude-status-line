#!/usr/bin/env python3
"""Cross-platform Claude Code status line: cwd | git | model | context.

Reads the session JSON from stdin, prints one ANSI-colored line to stdout.
Single file runs unchanged on Windows and Linux/macOS.
"""
import json
import os
import subprocess
import sys
import time

ESC = "\033"
RESET = f"{ESC}[0m"


def color(code, text):
    return f"{ESC}[{code}m{text}{RESET}"


def git_info(cwd, session_id):
    """Return (branch, dirty) for cwd, cached briefly per session to avoid lag."""
    cache = os.path.join(
        os.environ.get("TEMP") or "/tmp",
        f"cc-statusline-git-{session_id}",
    )
    try:
        if time.time() - os.path.getmtime(cache) < 3:
            with open(cache, encoding="utf-8") as fh:
                branch, dirty = fh.read().split("\t")
                return branch or None, dirty == "1"
    except (OSError, ValueError):
        pass

    branch, dirty = None, False
    try:
        branch = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=2,
        ).stdout.strip() or None
        if branch:
            porcelain = subprocess.run(
                ["git", "-C", cwd, "status", "--porcelain"],
                capture_output=True, text=True, timeout=2,
            ).stdout
            dirty = bool(porcelain.strip())
    except (OSError, subprocess.SubprocessError):
        return None, False

    try:
        with open(cache, "w", encoding="utf-8") as fh:
            fh.write(f"{branch or ''}\t{'1' if dirty else '0'}")
    except OSError:
        pass
    return branch, dirty


# Context tiers. WARN_TOKENS is a heuristic: no published source names a token count
# where quality starts to drop (see intent/decisions.md). CRIT_PCT is a share of the
# auto-compact window, which is what Claude Code's used_percentage measures.
WARN_TOKENS = 100_000
CRIT_PCT = 80
TIER_COLOR = {"ok": "32", "warn": "38;5;208", "crit": "38;5;196"}
TIER_HINT = {"ok": "", "warn": "new task? /clear", "crit": "/compact now ⚠"}
INPUT_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
# From this Claude Code version on, used_percentage is a share of the auto-compact window.
COMPACT_PCT_SINCE = (2, 1, 336)


def pct_is_to_compact(version):
    try:
        return tuple(int(p) for p in str(version).split(".")[:3]) >= COMPACT_PCT_SINCE
    except ValueError:
        return False


def parse_input(raw):
    """Claude Code sends UTF-8 JSON; decode bytes so a legacy Windows code page cannot garble paths."""
    try:
        data = json.loads(raw.decode("utf-8", errors="replace"))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def context_tokens(ctx):
    """Tokens in the context window: total_input_tokens, or the input side of
    current_usage on older Claude Code. Zero or missing means unknown (fresh
    session, or just after /compact)."""
    total = ctx.get("total_input_tokens")
    if isinstance(total, (int, float)) and total > 0:
        return int(total)
    usage = ctx.get("current_usage")
    if isinstance(usage, dict):
        total = sum(v for v in (usage.get(k) for k in INPUT_FIELDS) if isinstance(v, (int, float)))
        if total > 0:
            return int(total)
    return None


def tier(tokens, pct):
    if isinstance(pct, (int, float)) and pct >= CRIT_PCT:
        return "crit"
    return "warn" if tokens >= WARN_TOKENS else "ok"


def fmt_tokens(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:g}M"
    if n >= 1_000:
        return f"{n // 1000}k"
    return str(n)


def compact_path(path):
    home = os.path.expanduser("~")
    if path.startswith(home):
        path = "~" + path[len(home):]
    norm = path.replace("\\", "/")
    parts = [p for p in norm.split("/") if p]
    if len(parts) <= 2:
        return norm
    return ".../" + "/".join(parts[-2:])


def render(data, git=None):
    """One status line from Claude Code's stdin JSON. git=(branch, dirty) skips the git call."""
    ws = data.get("workspace") or {}
    cwd = ws.get("current_dir") or data.get("cwd") or os.getcwd()
    ctx = data.get("context_window") or {}

    parts = [color("34", compact_path(cwd))]

    branch, dirty = git if git is not None else git_info(cwd, data.get("session_id") or "default")
    if branch:
        label = branch + ("*" if dirty else "")
        parts.append(color("33" if dirty else "32", f"⎇ {label}"))

    # Model cluster: name + how it runs (thinking, effort) kept together.
    model = (data.get("model") or {}).get("display_name") or "?"
    if (data.get("thinking") or {}).get("enabled"):
        model += " 🧠"
    cluster = color("36", model)
    effort = (data.get("effort") or {}).get("level")
    if effort:
        cluster += " " + color("35", effort)
    parts.append(cluster)

    tokens = context_tokens(ctx)
    if tokens is not None:
        pct = ctx.get("used_percentage")
        size = ctx.get("context_window_size")
        level = tier(tokens, pct)
        label = f"ctx {fmt_tokens(tokens)}"
        if isinstance(size, (int, float)) and size:
            label += f"/{fmt_tokens(int(size))}"
        if isinstance(pct, (int, float)):
            label += (f" · auto-compact {int(pct)}%" if pct_is_to_compact(data.get("version")) else f" · {int(pct)}%")
        c = TIER_COLOR[level]
        parts.append(color(c, label))
        if TIER_HINT[level]:
            parts.append(color(c, TIER_HINT[level]))

    return "  ".join(parts)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    sys.stdout.write(render(parse_input(sys.stdin.buffer.read())))


if __name__ == "__main__":
    main()
