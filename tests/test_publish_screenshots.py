"""pr's publish-screenshots against a local remote that stands in for GitHub."""

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/pr/scripts/publish-screenshots"


class PublishScreenshotsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.repo, self.remote = self.dir / "repo", self.dir / "remote.git"
        self.env = {**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@example.com",
                    "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@example.com"}
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "feat/x", str(self.repo)], check=True)
        self.git("remote", "add", "origin", "git@github.com:o/r.git")
        self.git("config", f"url.{self.remote}.insteadOf", "git@github.com:o/r.git")
        self.git("commit", "-q", "--allow-empty", "-m", "start")
        (self.repo / "staged.txt").write_text("staged")
        self.git("add", "staged.txt")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, check=True, capture_output=True,
                              text=True).stdout.strip()

    def image(self, name, content):
        path = self.dir / name
        path.write_text(content)
        return str(path)

    def publish(self, *args):
        return subprocess.run([str(SCRIPT), *args], cwd=self.repo, env=self.env, capture_output=True, text=True)

    def test_publishes_apart_and_prints_links_to_the_commit(self):
        before = self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")
        done = self.publish(self.image("orders.png", "one"))
        self.assertEqual(done.returncode, 0, done.stderr)
        sha = self.git("rev-parse", "pr-assets/feat/x", cwd=self.remote)
        self.assertEqual(done.stdout, f"![orders](https://github.com/o/r/blob/{sha}/orders.png?raw=true)\n")
        self.assertEqual(self.git("show", f"{sha}:orders.png", cwd=self.remote), "one")
        self.assertEqual((self.git("rev-parse", "HEAD"), self.git("status", "--porcelain")), before)

    def test_a_second_publish_keeps_the_first_images_and_links(self):
        first = re.search(r"blob/(\w+)/", self.publish(self.image("a.png", "old"), self.image("b.png", "b")).stdout)[1]
        done = self.publish(self.image("a.png", "new"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.git("show", f"{first}:a.png", cwd=self.remote), "old")
        self.assertEqual(self.git("show", "pr-assets/feat/x:a.png", cwd=self.remote), "new")
        self.assertEqual(self.git("show", "pr-assets/feat/x:b.png", cwd=self.remote), "b")

    def test_a_bad_image_publishes_nothing(self):
        (self.dir / "sub").mkdir()
        good = self.image("a.png", "a")
        for args in ((good, str(self.dir / "none.png")), (good, self.image("notes.txt", "x")),
                     (good, self.image("sub/a.png", "x"))):
            with self.subTest(args):
                self.assertEqual(self.publish(*args).returncode, 1)
        self.assertEqual(self.git("branch", "--list", cwd=self.remote), "")

    def test_help_and_a_wrong_call_publish_nothing(self):
        self.assertEqual(self.publish("--help").returncode, 0)
        self.assertEqual(self.publish().returncode, 2)
        self.assertEqual(self.git("branch", "--list", cwd=self.remote), "")


if __name__ == "__main__":
    unittest.main()
