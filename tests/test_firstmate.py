"""The firstmate's script against a local git remote and a fake `gh`, without GitHub."""

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/firstmate/scripts/firstmate"
loader = importlib.machinery.SourceFileLoader("fm", str(SCRIPT))
sys.dont_write_bytecode = True
fm = importlib.util.module_from_spec(importlib.util.spec_from_loader("fm", loader))
loader.exec_module(fm)
HEAD = "a1b2c3d4e5f60718293a4b5c6d7e8f9001122334"
FAKE_GH = """#!/usr/bin/env python3
import json, os, subprocess, sys
home, a = os.environ["GH_HOME"], " ".join(sys.argv[1:])
open(home + "/calls", "a").write(a + "\\n")
gh = json.load(open(home + "/gh.json"))
if a.startswith("pr merge"):
    open(home + "/merged", "w").close()
elif a.startswith("pr view") and a.endswith(".state"):
    print("MERGED" if os.path.exists(home + "/merged") and not gh["queued"] else "OPEN")
elif a.startswith("pr view"):
    print(json.dumps(gh["pr"]))
elif "/files" in a:
    assert "--paginate" in sys.argv
    files = [{"filename": f} if isinstance(f, str) else {"filename": f[1], "previous_filename": f[0]} for f in gh["files"]]
    print(subprocess.run(["jq", "-r", sys.argv[-1]], input=json.dumps(files), capture_output=True, text=True, check=True).stdout, end="")
elif a.startswith("label list"):
    print("\\n".join(["risk:high", "risk:low", "ask"]))
elif a.startswith("repo view"):
    print("SQUASH")
elif "/contents/.firstmate.md?ref=" in a:
    print(gh["rules"])
else:
    sys.exit("unexpected: " + a)
"""


def day(n):
    return (date.today() + timedelta(days=n)).isoformat()


class Case(unittest.TestCase):
    unseen = 0  # files of the PR that GitHub does not list

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.state = self.tmp / "shop", self.tmp / "state"
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin/gh").write_text(FAKE_GH)
        (self.tmp / "bin/gh").chmod(0o755)
        self.env = {"PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(self.tmp), "GH_HOME": str(self.tmp),
                    "FIRSTMATE_DIR": str(self.state), "GIT_CONFIG_NOSYSTEM": "1", "PYTHONIOENCODING": "utf-8",
                    **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "M"), ("EMAIL", "m@x"))}}
        self.git("init", "-q", "--bare", "-b", "main", str(self.tmp / "acme/shop.git"), cwd=self.tmp)
        self.git("clone", "-q", str(self.tmp / "acme/shop.git"), str(self.repo), cwd=self.tmp)
        self.git("commit", "-q", "--allow-empty", "-m", "start")
        self.git("push", "-q", "origin", "HEAD:main")
        self.gh = {"rules": "---\nstage: live\n---", "files": ["src/cart.py"], "queued": False, "pr": {
            "number": 7, "url": "https://github.com/acme/shop/pull/7", "title": "x", "state": "OPEN", "isDraft": False,
            "baseRefName": "main", "headRefName": "feat/x", "headRefOid": HEAD, "mergeable": "MERGEABLE",
            "isCrossRepository": False, "labels": [], "changedFiles": 1, "statusCheckRollup": [{"name": "ci", "status": "COMPLETED", "conclusion": "SUCCESS"}]}}

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=cwd or self.repo, env=self.env, check=True, capture_output=True)

    def write(self, front, prose="Merging deploys.", push=True):
        (self.repo / ".firstmate.md").write_text(f"---\n{front}\n---\n{prose}\n")
        if push:
            self.git("add", "-A")
            self.git("commit", "--allow-empty", "-qm", "rules")
            self.git("push", "-q", "origin", "HEAD:main")

    def fm(self, *args, code=0, stdin=None):
        self.gh["pr"]["changedFiles"] = len(self.gh["files"]) + self.unseen
        (self.tmp / "gh.json").write_text(json.dumps(self.gh))
        r = subprocess.run([str(SCRIPT), *args], cwd=self.repo, env=self.env, input=stdin, capture_output=True, text=True)
        self.assertEqual(code, r.returncode, r.stdout + r.stderr)
        self.err = r.stderr
        return r.stdout

    def calls(self, start):
        path = self.tmp / "calls"
        return [c for c in (path.read_text().splitlines() if path.exists() else []) if c.startswith(start)]


class ProjectTest(Case):
    def allowed(self):
        p = json.loads(self.fm("project", "--json"))
        return p["stage"], p["may_merge"], p["may_publish"]

    def test_without_a_file_everything_waits(self):
        self.assertEqual(("live", False, False), self.allowed())
        self.assertIn("PROJECT.md", self.fm("project"))

    def test_each_stage_allows_its_own(self):
        for front, want in ((f"stage: no-users\nuntil: {day(9)}", ("no-users", True, True)),
                            ("stage: staging\nbranch: dev", ("staging", True, False)),
                            ("stage: internal", ("internal", True, False)),
                            ("stage: live", ("live", False, False))):
            with self.subTest(front):
                self.write(front)
                self.assertEqual(want, self.allowed())

    def test_no_users_holds_through_its_last_day_and_then_ends(self):
        self.write(f"stage: no-users\nuntil: {day(0)}")
        self.assertEqual("no-users", self.allowed()[0])
        self.write(f"stage: no-users\nuntil: {day(-1)}")
        self.assertEqual(("live", False, False), self.allowed())
        self.assertIn("renew the date", self.fm("project"))

    def test_only_what_was_merged_counts(self):
        self.write("stage: live")
        self.write(f"stage: no-users\nuntil: {day(9)}", push=False)
        self.assertEqual("live", self.allowed()[0])
        self.git("commit", "-qam", "not pushed")
        self.assertEqual("live", self.allowed()[0])

    def test_a_tag_with_the_branch_name_changes_nothing(self):
        self.write("stage: live")
        self.write(f"stage: no-users\nuntil: {day(9)}", push=False)
        self.git("commit", "-qam", "loose")
        self.git("tag", "main")
        self.git("push", "-q", "origin", "refs/tags/main")
        self.assertEqual("live", self.allowed()[0])

    def test_a_path_that_protects_nothing_is_said(self):
        self.write("stage: live\nwaits: .firstmate.md, src/pya/")
        self.assertIn("matches no file today with src/pya/:", self.fm("project"))

    def test_a_wrong_file_allows_nothing(self):
        for front in ("stage: party", "stage: no-users", "stage: no-users\nuntil: soon", "stage: staging",
                      "stage: live\nuntil: 2030-01-01", "stage: live\nfoo: 1", "stage: live\nstage: no-users",
                      "stage: live\nagents: 0", "stage: live\nmerge: yolo", "until: 2030-01-01",
                      "stage: live\nchecks: some", 'stage: live\nwaits: "src/pay/"', "stage: live\nwaits: [a/, b/]",
                      "stage: live\nwaits: /src/pay/", "stage: live\nwaits: ./src/pay/", "stage: live\nwaits: a/, , b/",
                      "stage: live\nlead: shop", "stage: live\nneed-labels: a,", 'stage: live\nwait-labels: "ask"',
                      "stage: live\nwait-labels: [ask, risk:high]", "stage: live\nlead: acme/office.git", "stage: internal\nuntil: 2030-01-01"):
            with self.subTest(front):
                self.write(front)
                self.assertIn("error: .firstmate.md", self.fm("project", code=2))
                self.fm("merge", "7", "--reviewed", HEAD, code=2)
        self.assertEqual([], self.calls("pr merge"))

    def test_it_prints_the_rest_of_the_file(self):
        self.write("stage: live  # since May\nwaits: src/pay/, infra/*.tf\nagents: 2", "Never two in the cart.")
        out = self.fm("project")
        self.assertIn("always waits: .firstmate.md, src/pay/, infra/*.tf\nagents at once: 2\n", out)
        self.assertTrue(out.endswith("\n\nNever two in the cart.\n"))


class MergeTest(Case):
    def setUp(self):
        super().setUp()
        self.write(f"stage: no-users\nuntil: {day(9)}\nwaits: src/pay/, *.tf")

    def refused(self, why, *more, reviewed=HEAD):
        self.assertIn(why, self.fm("merge", "7", "--reviewed", reviewed, *more, code=1))
        self.assertEqual([], self.calls("pr merge"))

    def test_it_merges_the_reviewed_commit_and_logs_it(self):
        out = self.fm("merge", "7", "--reviewed", HEAD[:10])
        self.assertEqual([f"pr merge 7 --squash --match-head-commit {HEAD}"], self.calls("pr merge"))
        self.assertEqual([], [c for c in self.calls("") if "DELETE" in c or "--delete-branch" in c])
        self.assertIn("alone, stage no-users", out)
        self.assertNotIn("no check ran", out)
        self.assertIn("merged https://github.com/acme/shop/pull/7", next(self.state.glob("*/sessions/*.md")).read_text())

    def test_what_nobody_can_wave_through(self):
        for field, value, why in (("headRefOid", "f" * 40, "review it again"), ("state", "MERGED", "it is merged"),
                                  ("isDraft", True, "a draft"), ("baseRefName", "feat/other", "it goes into feat/other"),
                                  ("mergeable", "CONFLICTING", "conflicts"), ("mergeable", "UNKNOWN", "not said yet"),
                                  ("statusCheckRollup", [{"name": "ci", "status": "IN_PROGRESS", "conclusion": ""}], "ci: in_progress"),
                                  ("statusCheckRollup", [{"context": "lint", "state": "FAILURE"}], "lint: failure"),
                                  ("statusCheckRollup", [], "no check has passed"), ("statusCheckRollup", None, "no check has passed"),
                                  ("statusCheckRollup", [{"name": "ci", "conclusion": "SKIPPED"}], "no check has passed")):
            with self.subTest(why):
                before, self.gh["pr"][field] = self.gh["pr"][field], value
                self.refused(why)
                if why != "no check has passed":
                    self.refused(why, "--approved", "sí")
                self.gh["pr"][field] = before
        self.refused("review it again", reviewed="a1")

    def test_what_waits_for_the_user_until_they_say_yes(self):
        for files in (["src/pay/card.py"], [".firstmate.md"], ["infra/prod/main.tf"]):
            with self.subTest(files):
                self.gh["files"] = files
                self.refused("always waits for the user: " + files[-1])
        self.gh["files"] = [["src/pay/card.py", "src/card.py"]]
        self.refused("always waits for the user: src/pay/card.py")
        self.gh["files"], self.unseen = ["a.py"], 1
        self.refused("GitHub lists 1 of its 2 files")
        self.unseen = 0
        self.gh["pr"]["isCrossRepository"] = True
        self.refused("from a fork")
        self.fm("merge", "7", "--reviewed", HEAD, "--approved", " ", code=2)
        self.assertIn("approved by the user: 'sí, adelante'", self.fm("merge", "7", "--reviewed", HEAD, "--approved", "sí, adelante"))

    def test_every_usual_way_to_write_a_path_protects_it(self):
        for waits, path in (("**/*.tf", "main.tf"), ("**/*.tf", "a/b/main.tf"), ("**/pay/**", "pay/a.py"), ("src/**/pay.py", "src/pay.py"),
                            ("src/**/pay.py", "src/a/b/pay.py"), ("packages/*/billing/", "packages/a/billing/x.py"),
                            ("packages/*/billing", "packages/a/billing/x.py"), ("pay.py", "src/pay.py"), ("src/pay", "src/pay/a.py")):
            with self.subTest((waits, path)):
                self.assertTrue(fm.touches(path, [waits]))
        for path in ("src/payroll/a.py", "src/repay.py", "a/src/pay/b.txt"):
            with self.subTest(path):
                self.assertFalse(fm.touches(path, ["src/pay/", "pay.py", "infra/*.tf"]))

    def test_labels_make_a_pr_wait(self):
        self.write("stage: internal\nwait-labels: risk:high, ask\nneed-labels: risk:low, risk:high")
        out = self.fm("project")
        self.assertIn("waits with a label: risk:high, ask\nwaits without one of: risk:low, risk:high\n", out)
        self.refused("none of the labels it needs: risk:low, risk:high")
        self.gh["pr"]["labels"] = [{"name": "risk:low"}, {"name": "ask"}]
        self.refused("its label makes it wait for the user: ask")
        self.fm("merge", "7", "--reviewed", HEAD, "--approved", "sí", "--dry-run")
        self.gh["pr"]["labels"] = [{"name": "risk:low"}]
        self.fm("merge", "7", "--reviewed", HEAD)

    def test_a_label_is_known_however_it_is_written_or_nothing_merges(self):
        self.write("stage: internal\nwait-labels: Risk:High")
        self.gh["pr"]["labels"] = [{"name": "risk:high"}]
        self.refused("its label makes it wait for the user: risk:high")
        self.write("stage: internal\nwait-labels: risk:hihg")
        self.refused("a label the repo does not have: risk:hihg")
        self.assertIn("warning: the repo has no label risk:hihg", self.fm("project"))

    def test_the_rules_change_alone_and_only_into_valid_ones(self):
        self.gh["files"] = ["a.py", ".firstmate.md"]
        self.refused("in a PR of its own", "--approved", "sí")
        self.gh["files"], self.gh["rules"] = [".firstmate.md"], "---\nstage: party\n---"
        self.refused("its new file is wrong: .firstmate.md: stage must be", "--approved", "sí")

    def test_the_rules_change_only_where_they_are_read(self):
        self.write("stage: staging\nbranch: dev")
        self.gh["files"], self.gh["pr"]["baseRefName"] = [".firstmate.md"], "dev"
        self.refused(".firstmate.md counts only in main", "--approved", "sí")

    def test_a_wrong_file_can_be_mended_with_the_users_yes(self):
        self.write("stage: party")
        self.gh["files"] = [".firstmate.md"]
        self.fm("merge", "7", "--reviewed", HEAD, code=2)
        self.fm("merge", "7", "--reviewed", HEAD, "--approved", "sí")

    def test_the_first_file_of_a_project_without_ci(self):
        self.git("rm", "-q", ".firstmate.md")
        self.git("commit", "-qm", "none")
        self.git("push", "-q", "origin", "HEAD:main")
        self.gh["files"], self.gh["pr"]["statusCheckRollup"] = [".firstmate.md"], []
        self.refused("no check has passed")
        self.assertIn("no check ran", self.fm("merge", "7", "--reviewed", HEAD, "--approved", "sí"))

    def test_the_release_goes_alone_only_where_it_publishes(self):
        self.write(f"stage: no-users\nuntil: {day(9)}\nbranch: dev")
        self.refused("it goes into main, not dev")
        self.gh["pr"]["headRefName"] = "dev"
        self.assertIn("into main", self.fm("merge", "7", "--reviewed", HEAD, "--dry-run"))

    def test_a_project_without_ci_says_so(self):
        self.write(f"stage: no-users\nuntil: {day(9)}\nchecks: none")
        self.gh["pr"]["statusCheckRollup"] = [{"name": "ci", "conclusion": "FAILURE"}]
        self.refused("ci: failure")
        self.gh["pr"]["statusCheckRollup"] = []
        self.fm("merge", "7", "--reviewed", HEAD)

    def test_the_stage_decides_who_merges(self):
        self.write("stage: live")
        self.refused("the user approves each PR in the stage live")
        self.write(f"stage: no-users\nuntil: {day(-1)}")
        self.refused("no-users ended")
        self.write("stage: staging\nbranch: dev\nmerge: rebase")
        self.refused("it goes into main, not dev")
        self.assertIn("into main", self.fm("merge", "7", "--reviewed", HEAD, "--approved", "sí", "--dry-run"))
        self.gh["pr"]["baseRefName"] = "dev"
        self.fm("merge", "7", "--reviewed", HEAD)
        self.assertIn("--rebase", self.calls("pr merge")[0])

    def test_a_dry_run_merges_nothing_and_a_queued_merge_is_not_a_merge(self):
        self.assertIn("can be merged", self.fm("merge", "7", "--reviewed", HEAD, "--dry-run"))
        self.assertEqual([], self.calls("pr merge"))
        self.gh["queued"] = True
        self.assertIn("not merged yet", self.fm("merge", "7", "--reviewed", HEAD, code=1))


class LogTest(Case):
    def test_a_session_goes_on_until_it_is_closed(self):
        self.fm("log", "launched SHOP-1")
        self.fm("log", "going home", "--close")
        first = list(self.state.glob("*/sessions/*.md"))
        self.assertEqual(1, len(first))
        text = first[0].read_text()
        self.assertEqual("acme-shop", first[0].parents[1].name)
        self.assertLess(text.index("## Next session"), text.index("## Log"))
        self.assertRegex(text, r"## Log\n- [\d-]+ [\d:]+ launched SHOP-1\n- [\d-]+ [\d:]+ CLOSED: going home\n\Z")
        first[0].rename(first[0].with_name("2020-01-01-000000.md"))
        self.fm("log", "back")
        self.assertEqual(2, len(list(self.state.glob("*/sessions/*.md"))))

    def test_the_repos_of_a_project_share_the_lead_s_log_and_list(self):
        self.write("stage: live\nlead: acme/office  # one team")
        self.assertIn("led by acme/office", self.fm("project"))
        self.fm("log", "one")
        self.fm("ask", "-", stdin=json.dumps(DecisionsTest.ENTRY))
        self.assertEqual(["acme-office"], [p.name for p in self.state.iterdir()])
        self.git("remote", "set-url", "origin", "git@github.com:acme/office.git")
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.git("symbolic-ref", "-d", "refs/remotes/origin/HEAD")
        self.assertIn("Mail buyers", self.fm("list"))

    def test_what_was_open_before_the_lead_goes_on_there(self):
        self.fm("log", "one")
        self.fm("ask", "-", stdin=json.dumps(DecisionsTest.ENTRY))
        self.write("stage: live\nlead: Acme/Office")
        self.fm("project")
        (self.state / "acme-office").mkdir()
        (self.state / "acme-office/decisions.jsonl").write_text(json.dumps(
            {"op": "ask", "id": "D1", "at": "2020-01-01T10:00", "entry": {**DecisionsTest.ENTRY, "question": "Older?"}}) + "\n")
        for _ in range(2):
            self.assertEqual(["D1", "D2"], [r.split("\t")[0] for r in self.fm("list").splitlines()])
        self.assertIn("goes on in acme-office", next(self.state.glob("acme-shop/sessions/*.md")).read_text())
        self.fm("close", "D2", "--answered", "sí")
        self.assertEqual(["Older?"], [r.split("\t")[-1] for r in self.fm("list", "--all").splitlines()])

    def test_a_closed_log_from_before_the_lead_is_named_once(self):
        self.fm("log", "check the shop on Monday", "--close")
        self.write("stage: live\nlead: acme/office")
        self.fm("project")
        self.fm("log", "one")
        old = next(self.state.glob("acme-shop/sessions/*.md"))
        self.assertIn(str(old), self.err)
        self.assertEqual(1, old.read_text().count("CLOSED: "))
        self.fm("log", "two")
        self.assertNotIn(str(old), self.err)
        later = old.with_name("2099-01-01-000000.md")
        later.write_text("## Log\n- 2099-01-01 10:00 written while the lead was not known\n")
        self.fm("log", "three")
        self.assertIn(str(later), self.err)
        self.assertIn("CLOSED: ", later.read_text())

    def test_a_folder_with_capitals_goes_on(self):
        self.fm("ask", "-", stdin=json.dumps(DecisionsTest.ENTRY))
        (self.state / "acme-shop").rename(self.state / "Acme-Shop")
        self.git("remote", "set-url", "origin", "git@github.com:Acme/Shop.git")
        self.assertIn("Mail buyers", self.fm("list"))
        self.assertEqual(["acme-shop"], [p.name for p in self.state.iterdir()])
        self.git("remote", "set-url", "origin", str(self.tmp / "acme/shop.git"))
        self.write("stage: live\nlead: Acme/Office")
        self.fm("project")
        (self.state / "acme-shop").rename(self.state / "Acme-Office")
        self.assertIn("Mail buyers", self.fm("list"))

    def test_only_the_front_matter_names_the_lead(self):
        self.write("stage: live", "lead: acme/other")
        self.fm("project")
        self.fm("log", "one")
        self.assertEqual(["acme-shop"], [p.name for p in self.state.iterdir()])

    def test_what_is_written_in_the_other_sections_stays(self):
        self.fm("log", "one")
        path = next(self.state.glob("*/sessions/*.md"))
        path.write_text(path.read_text().replace("## Tickets\n", "## Tickets\nmine\n"))
        self.fm("log", "two")
        self.assertIn("## Tickets\nmine\n", path.read_text())
        self.fm("log", "a\nb", code=2)


class DecisionsTest(Case):
    ENTRY = {"question": "Mail buyers on restock?", "lost_today": "SHOP-1 is stopped", "recommended": "Yes.", "source": "SHOP-1"}

    def ask(self, code=0, **more):
        return self.fm("ask", "-", stdin=json.dumps({**self.ENTRY, **more}), code=code).strip()

    def test_the_urgent_first_and_a_closed_one_leaves(self):
        self.assertEqual(["D1", "D2", "D3"], [self.ask(), self.ask(urgent=True, key="SHOP-2"), self.ask()])
        self.assertEqual(["D2", "D1", "D3"], [r.split("\t")[0] for r in self.fm("list").splitlines()])
        self.fm("close", "D2", "--answered", "sí")
        self.fm("close", "D1", "--dropped", "nobody asked")
        self.assertEqual(["D3"], [d["id"] for d in json.loads(self.fm("list", "--json"))])
        self.fm("close", "D2", "--answered", "sí", code=2)
        self.fm("close", "D9", "--answered", "sí", code=2)
        self.fm("close", "D3", "--answered", " ", code=2)
        self.assertEqual("D4", self.ask())

    def test_all_names_the_project(self):
        self.ask()
        self.assertTrue(self.fm("list", "--all").startswith("acme-shop\tD1\t"))

    def test_an_entry_that_is_not_ready_is_refused(self):
        for more in ({"lost_today": ""}, {"question": "a\nb"}, {"recommended": None}, {"foo": 1}, {"urgent": "yes"},
                     {"options": "A"}, {"figures": [{"value": "3", "label": "orders", "counts": "all"}]}):
            with self.subTest(more):
                self.ask(code=2, **more)
        self.assertIn("no decision waits", self.fm("list"))

    def test_two_agents_at_once_get_two_ids(self):
        (self.tmp / "gh.json").write_text("{}")
        ps = [subprocess.Popen([str(SCRIPT), "ask", "-"], cwd=self.repo, env=self.env, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True) for _ in range(6)]
        got = {p.communicate(json.dumps(self.ENTRY))[0].strip() for p in ps}
        self.assertEqual({f"D{n}" for n in range(1, 7)}, got)


if __name__ == "__main__":
    unittest.main()
