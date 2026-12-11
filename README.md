# claude-status-line

A status line for [Claude Code](https://code.claude.com). It shows which folder, git branch,
model and effort a session uses, and tells you when the session has grown too big, measured
in tokens, not in percent of the window. With several sessions open, each one shows where
it works and how big it is.

```text
.../ai-skills/claude-status-line  ⎇ main*  Opus 5.5 🧠 high  ctx 120k  trim soon ⚠
```

Left to right: folder, git branch (`*` means uncommitted changes), model with thinking and
effort, tokens in context, and a hint.

On a 1M window, 120k tokens is 12% of the window. Quality already drops as context grows
(context rot), so a small percent says little. This line picks its colour by tokens:

| Colour | When | Hint |
|---|---|---|
| green | under 100k tokens | |
| orange | 100k tokens or more | `trim soon ⚠` |
| red | Claude Code's auto-compact meter at 80% (about 320k on 1M models, 160k on 200K) | `rotate session ⚠` |

## Contents

- [How it works](#how-it-works)
- [Install](#install)
- [Check it against your sessions](#check-it-against-your-sessions)
- [Adapt it](#adapt-it)
- [Repo layout](#repo-layout)

## How it works

```text
Claude Code  --stdin JSON-->  statusline.py  --one line-->  bottom of the terminal
(after each message)          reads context_window,          colour by tokens,
                              model, effort, git (cached 3s) red at 80% of auto-compact
```

1. Claude Code runs the command after each message and pipes a JSON object to it
   ([statusline docs](https://code.claude.com/docs/en/statusline)).
2. Tokens come from `context_window.total_input_tokens`: input plus cache reads and writes.
3. Only tokens are printed. `used_percentage` (a share of the auto-compact window since
   Claude Code 2.1.336; 400K by default on 1M models) decides red but is not shown, because
   a percent of a window you cannot see is easy to misread.
4. Orange at 100k is a heuristic: no published source names a token count where quality
   starts to drop. Red at 80% comes before auto-compact, so you can rotate the session:
   note what matters and start a new one. Compacting a session this big sends all of it to
   the model again.

The reasons, with sources: [intent/decisions.md](intent/decisions.md).

## Install

Needs: Python 3 (standard library only, tested on 3.12) and Claude Code.

```sh
git clone https://github.com/janeksm/claude-status-line.git
cd claude-status-line
python -I setup/install.py --check   # show what would change
python -I setup/install.py           # copy the script, set statusLine
```

Start a new Claude Code session to see it. On Linux and macOS use `python3`.

Or paste [setup/install-prompt.md](setup/install-prompt.md) into Claude Code: it checks
the machine and installs after your yes.

<details>
<summary><code>setup/install.py</code> options</summary>

- `--check`: list what would change and write nothing; exit 1 if anything would.
- `--python <cmd>`: the command that runs Python 3. Default: the first of `python3`,
  `python` that really runs (on Windows `python3` can be a Microsoft Store stub).
- `CLAUDE_HOME`: overrides `~/.claude`.

</details>

What it writes:

| Path | What |
|---|---|
| `~/.claude/statusline.py` | copy of `statusline.py` |
| `~/.claude/settings.json` | `statusLine` set to `<python> "<absolute path>/statusline.py"`; other keys kept |
| `~/.claude/settings.json.bak` | the settings before the change |

The settings file is written through a temp file and a rename. If Claude Code changes it
during the install, nothing is written and the installer asks you to run it again.

Run it again after you pull this repo.

## Check it against your sessions

`evals/replay.py` reads your Claude Code session logs on this machine
(`~/.claude/projects/*/*.jsonl`, main thread only) and prints totals only: no paths, no text.

```sh
python -I evals/replay.py            # or --since 2026-11-01, --json
```

It prints how big your sessions got (under 100k, 100k-200k, 200k-367k, 367k+), how many
model turns ran at 100k tokens or more, and how often a session compacted.

## Adapt it

- **Thresholds:** `WARN_TOKENS` and `CRIT_PCT` at the top of `statusline.py`.
- **Hints and colours:** `TIER_HINT` and `TIER_COLOR` next to them.
- **Expected output:** add a case to `evals/cases.json` (the JSON Claude Code sends, the
  line you expect, the colour tier) and run the tests.

## Repo layout

| Path | What is in it |
|---|---|
| `statusline.py` | the status line |
| `test_statusline.py` | runs `evals/cases.json` and unit tests |
| `evals/` | `cases.json` (input to expected line), `replay.py` (your sessions against the thresholds) |
| `intent/decisions.md` | why it counts tokens, why these thresholds |
| `setup/` | `install.py`, `test_install.py`, `install-prompt.md`, `hooks/pre-commit` |

Tests: `python -I test_statusline.py` and `python -I setup/test_install.py`. The
pre-commit hook runs both and blocks tokens and home paths:
`git config core.hooksPath setup/hooks`.
