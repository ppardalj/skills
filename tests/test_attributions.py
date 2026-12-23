"""Every skill adapted from someone else's ships the licence its ATTRIBUTIONS.md names, notice included."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AttributionsTest(unittest.TestCase):
    def test_every_attribution_ships_its_licence(self):
        found = list(ROOT.glob("skills/*/ATTRIBUTIONS.md"))
        self.assertTrue(found)
        for path in found:
            with self.subTest(path.parent.name):
                text = path.read_text(encoding="utf-8")
                holder = re.search(r"Copyright \(c\) \d{4} [^.\n]+", text).group()
                licence = path.parent / re.search(r"\]\((\.\./\.\./licenses/[^)]+)\)", text).group(1)
                self.assertIn(holder, licence.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
