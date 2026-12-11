"""Install statusline.py into Claude Code: copy the script, set statusLine in settings.json.

Run: python -I setup/install.py [--check] [--python CMD]
--check   list what would change and write nothing; exit 1 if anything would.
--python  the command that runs Python 3; default: the first of python3, python
          that really runs (on Windows python3 can be a Microsoft Store stub).
CLAUDE_HOME overrides ~/.claude.
"""
import argparse
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "statusline.py")


def find_python():
    for cmd in ("python3", "python"):
        try:
            out = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            continue
        if out.returncode == 0 and (out.stdout + out.stderr).startswith("Python 3"):
            return cmd
    return None


def desired_status_line(python, target):
    # Absolute path with forward slashes: works in Git Bash, cmd and sh, no ~ expansion needed.
    path = target.replace("\\", "/")
    exe = f'"{python}"' if " " in python else python
    return {"type": "command", "command": f'{exe} "{path}"', "padding": 0}


class Changed(Exception):
    pass


def read_text(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def write_settings(path, data, original):
    """Write through a temp file and a rename, so a crash never leaves half a file. Abort when
    another writer (Claude Code itself) changed the file since it was read."""
    if read_text(path) != original:
        raise Changed(path)
    fd, tmp = tempfile.mkstemp(prefix="settings.", suffix=".tmp", dir=os.path.dirname(path))
    with open(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    if original is not None:
        shutil.copymode(path, tmp)   # keep a 0600 settings file private
    if read_text(path) != original:
        os.remove(tmp)
        raise Changed(path)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install the Claude Code status line.")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--python")
    args = ap.parse_args(argv)

    home = os.path.abspath(os.environ.get("CLAUDE_HOME") or os.path.expanduser("~/.claude"))
    target = os.path.join(home, "statusline.py")
    settings_path = os.path.join(home, "settings.json")
    python = args.python or find_python()
    if not python:
        print("no Python 3 found: pass --python <command>")
        return 2

    original = read_text(settings_path)
    settings = json.loads(original) if original else {}
    want = desired_status_line(python, target)
    old = settings.get("statusLine")

    changes = []
    if not (os.path.exists(target) and filecmp.cmp(SCRIPT, target, shallow=False)):
        changes.append(f"copy statusline.py -> {target}")
    if old != want:
        verb = "replace" if old else "add"
        changes.append(f"{verb} statusLine in {settings_path}: {want['command']}")
        if old and "statusline.py" not in json.dumps(old):
            changes.append(f"  note: the current status line ({old.get('command')}) is replaced; a backup is kept")

    if not changes:
        print("in sync")
        return 0
    print("\n".join(changes))
    if args.check:
        return 1

    os.makedirs(home, exist_ok=True)
    shutil.copyfile(SCRIPT, target)
    if old != want:
        if original is not None:
            with open(settings_path + ".bak", "w", encoding="utf-8", newline="") as fh:
                fh.write(original)
            print(f"backup: {settings_path}.bak")
        settings["statusLine"] = want
        try:
            write_settings(settings_path, settings, original)
        except Changed:
            print(f"{settings_path} changed while installing; nothing written to it, run again")
            return 3
    print("installed; start a new Claude Code session to see it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
