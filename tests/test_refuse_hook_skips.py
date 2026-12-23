"""hooks/refuse-hook-skips, the PreToolUse hook that keeps an agent from skipping the git hooks."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "hooks" / "refuse-hook-skips"


def run(command, tool="Bash"):
    payload = json.dumps({"tool_name": tool, "tool_input": {"command": command}})
    return subprocess.run([sys.executable, str(SCRIPT)], input=payload, capture_output=True, text=True)


class RefusedTest(unittest.TestCase):
    def refused(self, command, hook):
        done = run(command)
        self.assertEqual(done.returncode, 2, f"{command!r} should be refused: {done.stderr}")
        self.assertIn(hook, done.stderr)
        self.assertEqual(done.stdout, "")
        return done.stderr

    def test_no_verify_on_a_push_skips_pre_push(self):
        message = self.refused("git push --no-verify origin dev", "pre-push")
        self.assertIn("without --no-verify", message)

    def test_no_verify_or_n_on_a_commit_skips_its_hooks(self):
        for command in ('git commit --no-verify -m "x"', 'git commit -nm "x"', "git commit -a -n -m x",
                        "git -C /tmp/repo commit --no-verify -m x"):
            self.refused(command, "commit-msg")

    def test_a_skip_inside_a_compound_command_or_after_a_newline(self):
        self.refused("cd ~/repo && git add -A && git push --no-verify", "pre-push")
        self.refused("git status\ngit push --no-verify", "pre-push")

    def test_merge_rebase_and_pull_skips(self):
        self.refused("git merge --no-verify feature", "pre-merge-commit")
        self.refused("git pull --no-verify origin dev", "pre-merge-commit")

    def test_pointing_the_hooks_elsewhere(self):
        self.refused("git -c core.hooksPath=/dev/null rebase --autosquash origin/dev", "core.hooksPath")
        self.refused("git -c core.hookspath=/dev/null commit -m x", "core.hooksPath")
        self.refused("git config core.hooksPath /dev/null", "core.hooksPath")
        self.refused("git config --local core.hooksPath .nohooks", "core.hooksPath")
        self.refused("git --config-env=core.hooksPath=NOWHERE push", "core.hooksPath")

    def test_pointing_the_hooks_elsewhere_from_the_environment(self):
        self.refused("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/dev/null git push",
                     "GIT_CONFIG")
        self.refused("GIT_CONFIG_PARAMETERS=\"'core.hooksPath=/dev/null'\" git commit -m x", "GIT_CONFIG")

    def test_a_shell_run_inside_the_command(self):
        self.refused("bash -c 'git push --no-verify'", "pre-push")
        self.refused('sh -lc "cd x && git commit -n -m y"', "commit-msg")


class AllowedTest(unittest.TestCase):
    def allowed(self, command, tool="Bash"):
        done = run(command, tool)
        self.assertEqual(done.returncode, 0, f"{command!r} should pass: {done.stderr}")
        self.assertEqual(done.stderr, "")

    def test_ordinary_git(self):
        for command in ("git status", "git push origin dev", 'git commit -m "x"', "git rebase origin/dev",
                        "git push -n origin dev", "git log --grep=no-verify", "git config --get core.hooksPath",
                        "git config core.hooksPath"):
            self.allowed(command)

    def test_the_words_inside_a_message_or_an_argument(self):
        for command in ('git commit -m "never use --no-verify"', 'git commit -m "-n flag"',
                        'git commit -F msg.txt -m "-n"', 'echo "git push --no-verify"',
                        "git commit --message=--no-verify", 'git commit -m "git -c core.hooksPath=x commit"'):
            self.allowed(command)

    def test_the_environment_setting_something_else(self):
        self.allowed("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=x git commit -m x")

    def test_other_tools_and_unreadable_input(self):
        self.allowed("anything", tool="Read")
        done = subprocess.run([sys.executable, str(SCRIPT)], input="not json", capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        done = subprocess.run([sys.executable, str(SCRIPT)], input='{"tool_name": "Bash", "tool_input": '
                              '{"command": "git commit -m \'unterminated"}}', capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)


class WiringTest(unittest.TestCase):
    def test_the_plugin_runs_it_before_every_bash_command(self):
        root = SCRIPT.parents[1]
        entry, = json.loads((root / "hooks/hooks.json").read_text())["hooks"]["PreToolUse"]
        self.assertEqual(entry["matcher"], "Bash")
        done = subprocess.run(entry["hooks"][0]["command"], shell=True, capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_PLUGIN_ROOT": str(root)},
                              input='{"tool_name": "Bash", "tool_input": {"command": "git push --no-verify"}}')
        self.assertEqual(done.returncode, 2, done.stderr)


if __name__ == "__main__":
    unittest.main()
