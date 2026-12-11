# Install prompt for Claude Code

Paste everything below the line into a Claude Code session on the machine where you want
the status line. The agent checks the machine, shows what would change, and installs after
your yes.

---

Install the status line from the claude-status-line repo. Read its README.md and
setup/install.py first. Ask me where the repo is cloned if you cannot find it.

1. Find the Python command that runs: `python3 --version`, then `python --version`
   (on Windows `python3` can be a Store stub).
2. Run `<python> -I test_statusline.py` and `<python> -I setup/test_install.py` in the repo.
3. Run `<python> -I setup/install.py --check` and show me its output. If it replaces a
   status line that is not this one, say so.
4. After my yes: run `<python> -I setup/install.py`, then `--check` again (expect "in sync").
5. Tell me to start a new session to see it.

Edit nothing outside the repo yourself; install.py does the writes and keeps
`settings.json.bak`. Do not commit or push.
