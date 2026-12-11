# Decisions

Choices that the code does not show, with the reason.

- **Colour by token count, not by percent.** A 1M window shows a small percent long after
  the session is big. Quality drops as context grows ("context rot"): Anthropic's
  [1M session guide](https://claude.com/blog/using-claude-code-session-management-and-1m-context)
  and the [Chroma report](https://www.trychroma.com/research/context-rot) both say so.
  Neither names a token count where it starts.
- **100k tokens is a heuristic.** No published source gives a threshold. 100k is a starting
  point, not a measured value; change `WARN_TOKENS` if yours differs, and use
  `evals/replay.py` to see how your own sessions sit against it. Anthropic's guide says "when you start a new task, you should
  also start a new session", which is the usual way to trim.
- **Red at 80% of the auto-compact window** (about 320k on 1M models by default, 160k on
  200K). Claude Code's `used_percentage` measures against that window since 2.1.336 (400K by
  default on 1M models, compacting near 367K; [statusline docs](https://code.claude.com/docs/en/statusline),
  [model config](https://code.claude.com/docs/en/model-config)). The first version's fixed
  160k red line fits 200K windows but fires about 200k tokens before compaction on 1M. 80% of
  the meter scales with the window and comes before auto-compact, so there is time to
  rotate the session instead. The guide notes the model "is at its least intelligent point
  when compacting".
- **No percent on screen.** Claude Code's `used_percentage` is a share of the auto-compact
  window (since 2.1.336), not of the full window, and compaction runs near 92% of it (367K of
  400K). Two labels for it ("to compact", "auto-compact 30%") both misled readers. The line
  shows tokens; the percent only decides red.
- **Hints:** "trim soon ⚠" is kept from the first version. Red was "compact now ⚠"; it is
  now "rotate session ⚠", because compacting a session near 320k sends all of it to the
  model again, while a new session starts from zero.
- **Input tokens only.** The count is `total_input_tokens` (input plus cache reads and writes),
  as the docs define it. Older Claude Code lacks it; the input side of `current_usage` is
  the fallback. Output tokens were counted before; they are left out now to match the docs.
- **All zeros means unknown.** After `/compact` the usage is zero until the next call; the
  context part is hidden instead of showing "0".
- **Settings write: temp file, rename, re-check.** A crash cannot leave half a file, and a
  change by Claude Code between read and write aborts the install. A write in the last
  milliseconds before the rename can still be lost; Claude Code has no lock to take.
- **Known limits (from review).** A `$` or backtick in the install path is expanded by the
  shell, because the command quotes the path with double quotes. With auto-compact turned
  off, `used_percentage` is a share of the full window, so red comes at 80% of that window.
- **Installer in Python, not sh.** The status line needs Python anyway, and a Python
  installer runs the same on Windows without Git Bash.
- **The installer tests which Python runs.** On Windows `python3` can be the Microsoft Store
  stub, which exits with an error. The settings use an absolute path with forward slashes,
  so no shell has to expand `~`.
- **Git info cached 3 seconds per session.** Claude Code runs the command after each message;
  `git status` on a big repo can take longer than that.
