"""write-adr's adr-index: the formats it reads, which ADRs it finds and which it lists."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/write-adr/scripts/adr-index"
FRONT = "---\nstatus: {}\ndate: 2031-05-04\nsummary: {}\n---\n\n# {}\n"


class AdrIndexTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()

    def repo(self, name, files):
        root = self.ws / name
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        return root

    def run_script(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                              cwd=cwd or self.ws)

    def rows(self, *args, cwd=None):
        done = self.run_script(*args, cwd=cwd)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [[c.strip() for c in line.strip("|").split(" | ")] for line in done.stdout.splitlines()[2:]]

    def test_reads_the_status_wherever_the_format_keeps_it(self):
        root = self.repo("library", {
            "docs/adrs/001-a.md": FRONT.format("accepted", "Loans keep their fee.", "A loan keeps its fee"),
            "docs/adrs/002-b.md": "# B\n\n**Status:** Accepted — 2031-05-04\n",
            "docs/adrs/003-c.md": "# C\n\n## Status\n\nProposed\n\n## Context\n",
            "docs/adrs/004-d.md": "# D\n\nNo status at all.\n",
        })
        self.assertEqual([r[1:4] for r in self.rows(cwd=root)], [
            ["A loan keeps its fee", "accepted", "Loans keep their fee."],
            ["B", "Accepted — 2031-05-04", ""],
            ["C", "Proposed", ""],
            ["D", "?", ""],
        ])

    def test_out_of_force_only_with_all(self):
        root = self.repo("library", {
            "docs/adrs/001-a.md": FRONT.format("superseded by ADR-002", "x", "A"),
            "docs/adrs/002-b.md": FRONT.format("accepted", "x", "B"),
            "docs/adrs/003-c.md": "# C\n\n## Status\n\nDeprecated\n",
        })
        self.assertEqual([r[1] for r in self.rows(cwd=root)], ["B"])
        self.assertEqual([r[1] for r in self.rows("--all", cwd=root)], ["A", "B", "C"])

    def test_finds_every_folder_and_skips_what_is_not_an_adr(self):
        adr = FRONT.format("accepted", "x", "T")
        root = self.repo("library", {
            ".gitignore": "vendor/\n", ".adr-dir": "architecture\n",
            "docs/adr/0001-a.md": adr, "apps/web/docs/decisions/0002-b.md": adr, "architecture/003-c.md": adr,
            "docs/adr/TEMPLATE.md": adr, "docs/0009-notes.md": adr, "vendor/x/docs/adr/0001-v.md": adr,
        })
        self.assertEqual([Path(r[4]).relative_to(root).as_posix() for r in self.rows(cwd=root)],
                         ["apps/web/docs/decisions/0002-b.md", "architecture/003-c.md", "docs/adr/0001-a.md"])

    def test_a_workspace_covers_its_repos_but_not_their_worktrees(self):
        adr = {"docs/adrs/001-a.md": FRONT.format("accepted", "a | b", "T")}
        self.repo("api", adr)
        self.repo("web", adr)
        worktree = self.ws / "web-feature/docs/adrs"
        worktree.mkdir(parents=True)
        (self.ws / "web-feature/.git").write_text("gitdir: ../web/.git/worktrees/web-feature\n")
        (worktree / "001-a.md").write_text(adr["docs/adrs/001-a.md"])
        self.assertEqual([r[0] for r in self.rows("--workspace", self.ws)], ["api", "web"])
        self.assertEqual([r[0] for r in self.rows("--workspace", self.ws, "web")], ["web"])
        self.assertIn("a \\| b", self.run_script("--workspace", self.ws).stdout)

    def test_a_wrong_call_exits_2(self):
        for args in (("--workspace", self.ws, "nope"), ("web",), ()):
            with self.subTest(args):
                self.assertEqual(self.run_script(*args).returncode, 2)


if __name__ == "__main__":
    unittest.main()
