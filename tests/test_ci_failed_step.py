"""ci-failure's ci-failed-step against a fake `gh`, without GitHub."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/ci-failure/scripts/ci-failed-step"
JOB_URL = "https://github.com/o/r/actions/runs/7/job/42"

LOG = """2026-11-10T18:00:00.0000000Z ##[group]Run npm ci
2026-11-10T18:00:00.0000000Z npm ci --no-audit
2026-11-10T18:00:00.0000000Z ##[endgroup]
2026-11-10T18:00:01.0000000Z Installing dependencies
2026-11-10T18:00:02.0000000Z ##[group]Run npm run lint
2026-11-10T18:00:02.0000000Z npm run lint
2026-11-10T18:00:02.0000000Z shell: /usr/bin/bash -e {0}
2026-11-10T18:00:02.0000000Z ##[endgroup]
2026-11-10T18:00:03.0000000Z \x1b[33mfirst line\x1b[0m
2026-11-10T18:00:03.0000000Z second\0 line
2026-11-10T18:00:03.0000000Z cart.ts: too complex
2026-11-10T18:00:04.0000000Z ##[error]Process completed with exit code 1.
2026-11-10T18:00:05.0000000Z ##[group]Run actions/upload-artifact@v4
2026-11-10T18:00:05.0000000Z ##[endgroup]
2026-11-10T18:00:05.0000000Z ##[error]a later error
"""

FAKE_GH = """#!/bin/sh
case "$*" in
  *actions/runs/7/jobs*) echo 42 ;;
  *actions/jobs/42/logs*) [ -n "$NO_LOG" ] && { echo "job in progress" >&2; exit 1; }; cat "$LOG_FILE" ;;
  *actions/jobs/42*) echo "ci / tests [completed/failure]: Lint" ;;
  *) echo "unexpected: $*" >&2; exit 3 ;;
esac
"""


class CiFailedStepTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        bin_dir = Path(self.dir.name)
        (bin_dir / "gh").write_text(FAKE_GH)
        (bin_dir / "gh").chmod(0o755)
        log = bin_dir / "log.txt"
        log.write_text(LOG.replace("\\x1b", "\x1b"))
        self.env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "LOG_FILE": str(log)}

    def tearDown(self):
        self.dir.cleanup()

    def run_script(self, *args, **env):
        return subprocess.run([str(SCRIPT), *args], capture_output=True, text=True, env={**self.env, **env})

    def test_prints_the_failed_step_and_its_output_only(self):
        result = self.run_script(JOB_URL)

        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(
            "== ci / tests [completed/failure]: Lint\n"
            "$ npm run lint\n"
            "first line\n"
            "second line\n"
            "cart.ts: too complex\n"
            "##[error]Process completed with exit code 1.\n",
            result.stdout,
        )

    def test_keeps_the_last_lines_of_a_long_output(self):
        result = self.run_script(JOB_URL, CI_FAILED_STEP_LINES="1")

        self.assertIn("… 2 earlier lines (--all shows them)\ncart.ts: too complex\n", result.stdout)
        self.assertNotIn("second line", result.stdout)

    def test_all_prints_the_whole_output(self):
        result = self.run_script(JOB_URL, "--all", CI_FAILED_STEP_LINES="1")

        self.assertIn("first line", result.stdout)

    def test_a_run_url_reads_its_failed_jobs(self):
        result = self.run_script("https://github.com/o/r/actions/runs/7")

        self.assertIn("cart.ts: too complex", result.stdout)

    def test_a_job_still_running_says_so(self):
        result = self.run_script(JOB_URL, NO_LOG="1")

        self.assertIn("No log yet", result.stderr)

    def test_anything_else_prints_the_usage(self):
        result = self.run_script("nonsense")

        self.assertEqual(2, result.returncode)
        self.assertIn("Usage", result.stderr)


if __name__ == "__main__":
    unittest.main()
