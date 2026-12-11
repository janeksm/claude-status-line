# Decisions

Choices that the code does not show, with the reason.

- **Colour by token count, not by percent.** A 1M window shows a small percent long after
  the session is big. Quality drops as context grows ("context rot"): Anthropic's
  [1M session guide](https://claude.com/blog/using-claude-code-session-management-and-1m-context)
  and the [Chroma report](https://www.trychroma.com/research/context-rot) both say so.
  Neither names a token count where it starts.
- **100k tokens is a heuristic.** No published source gives a threshold. 100k is a starting
  point, not a measured value; change `WARN_TOKENS` if yours differs, and use
  `evals/replay.py` to see how your own sessions sit against it. The hint is
  "new task? /clear", because Anthropic's guide says "when you start a new task, you should
  also start a new session".
- **Red at 80% of the auto-compact window** (about 320k on 1M models by default). Since Claude Code 2.1.336, `used_percentage` is
  measured against the auto-compact window (400K by default on 1M models, compacting near
  367K), not the full window ([statusline docs](https://code.claude.com/docs/en/statusline),
  [model config](https://code.claude.com/docs/en/model-config)). Red there gives time to run
  `/compact <hint>` yourself; the guide notes the model "is at its least intelligent point
  when compacting", and a hint steers what is kept. A fixed 160k red line, as in the first
  version, came too late on 200K windows.
- **"auto-compact N%" only when the version says so.** The input JSON carries `version`.
  From 2.1.336 on, the percent is labeled "auto-compact"; older or unknown versions show a
  plain percent, because there it is a share of the full window. It is a meter of the
  auto-compact window, not distance to compaction: compaction runs near 92% of it (367K of
  400K). With auto-compact turned off, Claude Code measures against the full window again;
  the label cannot tell.
- **Input tokens only.** The count is `total_input_tokens` (input plus cache reads and writes),
  as the docs define it. Older Claude Code lacks it; the input side of `current_usage` is
  the fallback. Output tokens were counted before; they are left out now to match the docs.
- **All zeros means unknown.** After `/compact` the usage is zero until the next call; the
  context part is hidden instead of showing "0".
- **Settings write: temp file, rename, re-check.** A crash cannot leave half a file, and a
  change by Claude Code between read and write aborts the install. A write in the last
  milliseconds before the rename can still be lost; Claude Code has no lock to take.
- **Installer in Python, not sh.** The status line needs Python anyway, and a Python
  installer runs the same on Windows without Git Bash.
- **The installer tests which Python runs.** On Windows `python3` can be the Microsoft Store
  stub, which exits with an error. The settings use an absolute path with forward slashes,
  so no shell has to expand `~`.
- **Git info cached 3 seconds per session.** Claude Code runs the command after each message;
  `git status` on a big repo can take longer than that.
