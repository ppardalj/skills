"""Every skill or agent of this plugin that a text names exists, so a rename or a removal breaks nothing."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReferencesTest(unittest.TestCase):
    def test_every_name_exists(self):
        names = {p.parent.name for p in ROOT.glob("skills/*/SKILL.md")} | {p.stem for p in ROOT.glob("agents/*.md")}
        texts = [ROOT / "README.md", *ROOT.glob("skills/**/*.md"), *ROOT.glob("agents/*.md")]
        found = [(t, n) for t in texts for n in re.findall(r"`ppardalj:([a-z-]+)`", t.read_text(encoding="utf-8"))]
        self.assertTrue(found)
        self.assertEqual([], [(str(t.relative_to(ROOT)), n) for t, n in found if n not in names])


if __name__ == "__main__":
    unittest.main()
