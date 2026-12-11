"""Tests for setup/install.py against a temp CLAUDE_HOME. Run: python -I setup/test_install.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import install  # noqa: E402


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = install.main(["--python", "python", *argv])
    return code, out.getvalue()


class Install(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        os.environ["CLAUDE_HOME"] = self.home
        self.settings = os.path.join(self.home, "settings.json")

    def tearDown(self):
        os.environ.pop("CLAUDE_HOME", None)
        self.tmp.cleanup()

    def read(self):
        with open(self.settings, encoding="utf-8") as fh:
            return json.load(fh)

    def test_fresh_install_then_in_sync(self):
        self.assertEqual(run()[0], 0)
        self.assertTrue(os.path.exists(os.path.join(self.home, "statusline.py")))
        cmd = self.read()["statusLine"]["command"]
        self.assertTrue(cmd.startswith("python ") and cmd.endswith('statusline.py"'))
        self.assertNotIn("\\", cmd)
        self.assertEqual(run("--check"), (0, "in sync\n"))

    def test_check_writes_nothing(self):
        code, out = run("--check")
        self.assertEqual(code, 1)
        self.assertIn("copy statusline.py", out)
        self.assertEqual(os.listdir(self.home), [])

    def test_keeps_other_settings_and_backs_up(self):
        with open(self.settings, "w", encoding="utf-8") as fh:
            json.dump({"model": "opus", "statusLine": {"type": "command", "command": "other.sh"}}, fh)
        code, out = run()
        self.assertEqual(code, 0)
        self.assertIn("is replaced", out)
        self.assertEqual(self.read()["model"], "opus")
        with open(self.settings + ".bak", encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["statusLine"]["command"], "other.sh")

    def test_relative_home_becomes_absolute(self):
        rel = os.path.relpath(self.home)
        os.environ["CLAUDE_HOME"] = rel
        self.assertEqual(run()[0], 0)
        cmd = self.read()["statusLine"]["command"]
        self.assertIn(os.path.abspath(self.home).replace(os.sep, "/"), cmd)

    def test_python_path_with_space_is_quoted(self):
        cmd = install.desired_status_line("C:/Program Files/Python/python.exe", "/x/statusline.py")["command"]
        self.assertEqual(cmd, '"C:/Program Files/Python/python.exe" "/x/statusline.py"')

    def test_aborts_when_settings_change_during_install(self):
        with open(self.settings, "w", encoding="utf-8") as fh:
            json.dump({"model": "opus"}, fh)
        real = install.write_settings

        def racing(path, data, original):
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"model": "sonnet"}, fh)   # another writer got there first
            return real(path, data, original)

        install.write_settings = racing
        try:
            code, out = run()
        finally:
            install.write_settings = real
        self.assertEqual(code, 3)
        self.assertIn("changed while installing", out)
        self.assertEqual(self.read(), {"model": "sonnet"})

    def test_detects_a_working_python(self):
        self.assertIn(install.find_python(), ("python3", "python"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
