"""The youtrack skill's command against a local server that plays YouTrack's REST API, over an
invented record shop. Nothing reaches a real YouTrack."""

import copy
import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/youtrack/scripts/youtrack"
TOKEN = "perm:invented"
STATES = [("Open", False), ("In Progress", False), ("Parked", False), ("Done", True), ("Won't Do", True)]
LINK_TYPES = [("relates to", ""), ("is required for", "depends on"), ("is duplicated by", "duplicates"),
              ("parent for", "subtask of")]


def issue(key, summary, state="Open", **more):
    return {"idReadable": key, "summary": summary, "description": "", "created": 1766390000000, "resolved": None,
            "tags": [], "links": [], "comments": [],
            "customFields": [{"name": "State", "value": {"name": state}},
                             {"name": "Priority", "value": {"name": "Normal"}}], **more}


class Shop:
    """The instance: its issues, and every request it got."""

    def __init__(self):
        self.issues = {"SHOP-1": issue("SHOP-1", "Buyers see when a record is back"),
                       "SHOP-4": issue("SHOP-4", "Restocks")}
        self.states = list(STATES)
        self.searches, self.counts, self.assist_errors = {}, {}, {}
        self.workflow_refuses = False
        self.requests = []
        shop = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, method):
                url = urllib.parse.urlsplit(self.path)
                size = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(size)) if size else None
                auth = self.headers.get("Authorization")
                shop.requests.append({"method": method, "path": url.path, "body": body, "auth": auth})
                if url.path == "/api/issues/MOVED-1":
                    self.send_response(302)
                    self.send_header("Location", shop.url + "/api/issues/SHOP-1")
                    self.end_headers()
                    return
                status, out = shop.route(method, url.path, dict(urllib.parse.parse_qsl(url.query)), body)
                if auth != "Bearer " + TOKEN:
                    status, out = 401, {"error": "Unauthorized"}
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(out).encode())

            def do_GET(self):
                self.answer("GET")

            def do_POST(self):
                self.answer("POST")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def writes(self):
        return [r for r in self.requests if r["method"] == "POST" and not r["path"].endswith(("/assist", "/count"))]

    def state_values(self):
        return [{"name": n, "isResolved": r} for n, r in self.states] + [
            {"name": "Ancient", "isResolved": False, "archived": True}]

    def route(self, method, path, params, body):
        key = re.fullmatch(r"/api/issues/([A-Z]+-\d+)(/comments)?", path)
        if key and key[1] not in self.issues:
            return 404, {"error": "Not Found"}
        if key and method == "GET":
            raw = copy.deepcopy(self.issues[key[1]])
            raw["customFields"][0]["projectCustomField"] = {"$type": "StateProjectCustomField",
                                                           "bundle": {"values": self.state_values()}}
            return 200, raw
        if key and key[2]:
            self.issues[key[1]]["comments"].append({"text": body["text"], "created": 1})
            return 200, {"id": "4-1"}
        if path == "/api/issues" and method == "GET":
            return 200, [self.issues[k] for k in self.searches.get(params["query"], [])][:int(params["$top"])]
        if path == "/api/issues":
            self.issues["SHOP-9"] = issue("SHOP-9", body["summary"])
            return 200, {"idReadable": "SHOP-9"}
        if path == "/api/issuesGetter/count":
            return 200, {"count": self.counts.get(body["query"], -1)}
        if path == "/api/issueLinkTypes":
            return 200, [{"sourceToTarget": out, "targetToSource": back} for out, back in LINK_TYPES]
        if path == "/api/tags":
            return 200, [{"name": "later"}, {"name": "Needs-Decision"}]
        if path == "/api/admin/projects":
            return 200, [{"shortName": "SHOP"}, {"shortName": "WEB"}]
        if path == "/api/admin/projects/SHOP":
            def f(name, kind, values=None):
                return {"field": {"name": name, "fieldType": {"valueType": kind}}, "bundle": values and {"values": values}}
            return 200, {"id": "0-1", "customFields": [
                f("State", "state", self.state_values()), f("Type", "enum", [{"name": "Bug"}, {"name": "User Story"}]),
                f("Notes", "text"), f("Assignee", "user")]}
        if path == "/api/commands/assist":
            q = body["query"]
            error = self.assist_errors.get(q)
            return 200, {"commands": [{"description": error or "Do <b>%s</b>" % q, "error": bool(error),
                                       "delete": q.startswith("delete")}]}
        if path == "/api/commands":
            if not self.workflow_refuses:
                for ref in body["issues"]:
                    self.apply(self.issues[ref["idReadable"]], body["query"])
            return 200, {}
        return 404, {"error": "Not Found"}

    def apply(self, raw, query):
        state = re.search(r"State (Open|In Progress|Parked|Done|Won't Do)", query)
        if state:
            raw["customFields"][0]["value"] = {"name": state[1]}
        for out, back in LINK_TYPES:
            for label, direction in ((out, "OUTWARD"), (back, "INWARD")):
                for other in re.findall(label + r" (SHOP-\d+)", query) if label else []:
                    raw["links"].append({"direction": direction, "issues": [{"idReadable": other}],
                                         "linkType": {"sourceToTarget": out, "targetToSource": back}})
        raw["tags"] += [{"name": t} for t in re.findall(r"tag (\S+)", query)]


class YouTrackTest(unittest.TestCase):
    def setUp(self):
        self.shop = Shop()
        self.addCleanup(self.shop.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name) / "home"
        self.repo = Path(folder.name) / "repo"
        (self.repo / "src").mkdir(parents=True)
        self.token_file = self.home / ".config/youtrack/127.0.0.1.env"
        self.token_file.parent.mkdir(parents=True)
        self.token_file.write_text("# mine\nexport YOUTRACK_TOKEN='%s'\n" % TOKEN)
        self.configure(url=self.shop.url, projects=["SHOP"])

    def configure(self, **config):
        (self.repo / ".youtrack.json").write_text(json.dumps(config))

    def run_yt(self, *args, stdin=None, **env):
        return subprocess.run([str(SCRIPT), *args], cwd=self.repo / "src", input=stdin, capture_output=True, text=True,
                              timeout=30, env={"PATH": os.environ["PATH"], "HOME": str(self.home), "TZ": "UTC",
                                               "PYTHONIOENCODING": "utf-8", **env})

    def ok(self, *args, **kw):
        result = self.run_yt(*args, "--json", **kw)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def fails(self, code, *args, **kw):
        result = self.run_yt(*args, "--json", **kw)
        self.assertEqual(code, result.returncode, result.stdout + result.stderr)
        self.assertNotIn(TOKEN, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def refuses(self, *args, **kw):
        """A wrong call: exit 2, and nothing written."""
        out = self.fails(2, *args, **kw)
        self.assertEqual([], self.shop.writes())
        return out

    # which instance, which token

    def test_the_config_of_a_parent_folder_and_the_token_of_its_host_are_used(self):
        self.ok("show", "SHOP-1")
        self.assertEqual("Bearer " + TOKEN, self.shop.requests[0]["auth"])

    def test_the_environment_wins_when_it_gives_the_url_too(self):
        self.configure(url="https://other.example")
        self.token_file.unlink()
        self.ok("show", "SHOP-1", YOUTRACK_URL=self.shop.url, YOUTRACK_TOKEN=TOKEN)

    def test_the_environment_token_never_goes_to_the_url_of_a_repo(self):
        self.token_file.unlink()
        out = self.fails(1, "show", "SHOP-1", YOUTRACK_TOKEN=TOKEN)
        self.assertIn(str(self.token_file), out["hint"])
        self.assertEqual([], self.shop.requests)

    def test_a_redirect_never_carries_the_token(self):
        self.fails(1, "show", "MOVED-1")
        self.assertEqual(["Bearer " + TOKEN, None], [r["auth"] for r in self.shop.requests])

    def test_a_refused_token_names_its_file_and_is_not_printed(self):
        self.token_file.write_text("YOUTRACK_TOKEN=perm:wrong\n")
        out = self.fails(1, "show", "SHOP-1")
        self.assertIn(str(self.token_file), out["hint"])
        self.assertNotIn("perm:wrong", json.dumps(out))

    def test_without_an_instance_it_says_how_to_name_one(self):
        (self.repo / ".youtrack.json").unlink()
        self.assertIn(".youtrack.json", self.refuses("show", "SHOP-1")["hint"])

    def test_a_config_that_is_not_right_is_refused(self):
        for config in ({"token": "x"}, {"url": self.shop.url, "projects": "SHOP"},
                       {"url": "http://shop.example"}, {"url": "https://me:pw@shop.example"}, {"url": "shop"}):
            with self.subTest(config):
                self.configure(**config)
                self.refuses("show", "SHOP-1")
        self.assertEqual([], self.shop.requests)

    def test_help_and_a_bad_call_reach_nothing(self):
        self.assertEqual(0, self.run_yt("--help").returncode)
        self.assertEqual(0, self.run_yt("close", "--help").returncode)
        self.refuses("create", "--no-such-flag")
        self.assertEqual([], self.shop.requests)

    # reading

    def test_show_gives_fields_links_as_sentences_and_the_last_comments(self):
        self.shop.issues["SHOP-1"].update(
            links=[{"direction": "INWARD", "issues": [{"idReadable": "SHOP-4", "summary": "Restocks"}],
                    "linkType": {"sourceToTarget": "is required for", "targetToSource": "depends on"}}],
            comments=[{"text": "c%d" % n, "created": n, "deleted": n == 7} for n in range(8)])
        out = self.ok("show", "SHOP-1", "--comments", "2")
        self.assertEqual({"State": "Open", "Priority": "Normal"}, out["issue"]["fields"])
        self.assertEqual([{"type": "depends on", "key": "SHOP-4", "resolved": False, "summary": "Restocks"}],
                         out["issue"]["links"])
        self.assertEqual((7, ["c5", "c6"]), (out["comments_total"], [c["text"] for c in out["comments"]]))
        self.assertIn("--full", out["hint"])

    def test_show_cuts_long_texts_unless_full(self):
        self.shop.issues["SHOP-1"]["description"] = "x" * 4000
        short, full = self.ok("show", "SHOP-1"), self.ok("show", "SHOP-1", "--full")
        self.assertEqual((1501, 4000), (len(short["issue"]["description"]), short["issue"]["description size"]))
        self.assertEqual(4000, len(full["issue"]["description"]))
        self.assertNotIn("hint", full)

    def test_an_unknown_issue_fails(self):
        self.assertIn("SHOP-99", self.fails(1, "show", "SHOP-99")["error"])

    def test_search_shows_the_fields_asked_for_and_all_there_is(self):
        self.shop.searches["tag: later"] = ["SHOP-1"]
        out = self.ok("search", "tag: later", "--fields", "priority")
        self.assertEqual([{"key": "SHOP-1", "summary": "Buyers see when a record is back", "priority": "Normal"}],
                         out["issues"])
        self.assertEqual(1, out["total"])
        self.assertNotIn("hint", out)

    def test_a_cut_search_says_the_total_and_how_to_see_the_rest(self):
        self.shop.searches["#Unresolved"] = ["SHOP-1", "SHOP-4"]
        self.shop.counts["#Unresolved"] = 41
        out = self.ok("search", "#Unresolved", "--limit", "1")
        self.assertEqual((41, 1), (out["total"], out["shown"]))
        self.assertIn("--limit 41", out["hint"])

    def test_a_search_that_matches_nothing_says_so(self):
        self.assertEqual("nothing matched", self.ok("search", "tag: none")["note"])

    def test_alone_it_shows_the_views_or_the_open_issues(self):
        self.shop.searches["project: SHOP #Unresolved"] = ["SHOP-1", "SHOP-4"]
        self.assertEqual(2, self.ok()["open"]["total"])
        self.shop.searches["tag: needs-decision"] = ["SHOP-4"]
        self.configure(url=self.shop.url, views={"waiting": "tag: needs-decision"})
        out = self.ok()
        self.assertEqual((["waiting"], "SHOP-4"), (list(out), out["waiting"]["issues"][0]["key"]))

    def test_fields_lists_the_values_in_use(self):
        fields = {f["name"]: f["takes"] for f in self.ok("fields", "SHOP")["fields"]}
        self.assertEqual("Open, In Progress, Parked, Done, Won't Do", fields["State"])
        self.assertEqual(("any text", "any user"), (fields["Notes"], fields["Assignee"]))
        self.assertIn("SHOP, WEB", self.refuses("fields", "NOPE")["hint"])

    def test_get_reads_any_path_and_writes_nothing(self):
        for path in ("issueLinkTypes?fields=x", "/api/issueLinkTypes"):
            self.assertEqual(4, len(self.ok("get", path)))
        self.assertEqual([], self.shop.writes())

    def test_toon_holds_nested_objects_tables_and_quotes(self):
        self.shop.issues["SHOP-1"]["comments"] = [{"text": "a: b\nc", "created": 1, "author": {"login": "marta"}}]
        out = self.run_yt("show", "SHOP-1").stdout
        self.assertIn("issue:\n  key: SHOP-1\n", out)
        self.assertIn("  fields:\n    State: Open\n", out)
        self.assertIn("  tags: []\n", out)
        self.assertIn('comments[1\t]{created\tauthor\tsize\ttext}:\n  "1970-01-01 00:00"\tmarta\t6\t"a: b\\nc"\n', out)

    # changing

    def test_comment_takes_a_text_or_stdin_but_not_nothing(self):
        self.refuses("comment", "SHOP-1", " ")
        self.refuses("comment", "SHOP-1", "a", "--file", "b")
        self.ok("comment", "SHOP-1", "Hi")
        self.ok("comment", "SHOP-1", "--file", "-", stdin="From a file")
        self.assertEqual(["Hi", "From a file"], [c["text"] for c in self.shop.issues["SHOP-1"]["comments"]])

    def test_state_moves_with_its_comment(self):
        out = self.ok("state", "SHOP-1", "in-progress", "--comment", "Started.")
        self.assertEqual({"key": "SHOP-1", "state": "In Progress", "was": "Open", "changed": True}, out)
        self.assertEqual({"query": "State In Progress", "issues": [{"idReadable": "SHOP-1"}], "comment": "Started."},
                         self.shop.writes()[0]["body"])

    def test_a_state_it_already_has_changes_nothing(self):
        self.assertFalse(self.ok("state", "SHOP-1", "open")["changed"])
        self.assertEqual([], self.shop.writes())

    def test_a_state_outside_the_project_or_archived_is_refused(self):
        self.assertIn("Parked", self.refuses("state", "SHOP-1", "Finished")["hint"])
        self.refuses("state", "SHOP-1", "Ancient")

    def test_the_discard_state_sends_to_close(self):
        self.assertIn("youtrack close SHOP-1", self.refuses("state", "SHOP-1", "wont do")["hint"])

    def test_a_move_a_workflow_undoes_is_a_failure(self):
        self.shop.workflow_refuses = True
        self.assertIn("SHOP-1 is Open", self.fails(1, "state", "SHOP-1", "Done")["error"])
        self.assertIn("did not link", self.fails(1, "link", "SHOP-1", "relates to", "SHOP-4")["error"])

    def test_a_command_youtrack_rejects_is_not_run(self):
        self.shop.assist_errors["State Done"] = "Tests are missing"
        self.assertIn("Tests are missing", self.fails(1, "state", "SHOP-1", "Done")["error"])
        self.assertEqual([], self.shop.writes())

    def test_close_writes_the_reason_first(self):
        self.ok("close", "SHOP-1", "--reason", "not-worth-it", "--why", "Two a year.", "--reopen-when", "one a month")
        body = self.shop.writes()[0]["body"]
        self.assertEqual("State Won't Do", body["query"])
        self.assertEqual("Won't Do: not worth it\n\nTwo a year.\n\nReopen when: one a month", body["comment"])

    def test_close_as_duplicate_links_the_other(self):
        self.ok("close", "SHOP-1", "--reason", "duplicate", "--duplicate-of", "SHOP-4", "--why", "Same.")
        self.assertEqual("State Won't Do duplicates SHOP-4", self.shop.writes()[0]["body"]["query"])

    def test_close_refuses_what_leaves_the_reason_incomplete(self):
        for args in (["--why", "x"], ["--reason", "boring", "--why", "x"], ["--reason", "superseded", "--why", " "],
                     ["--reason", "not worth it", "--why", "x"], ["--reason", "duplicate", "--why", "x"],
                     ["--reason", "superseded", "--why", "x", "--duplicate-of", "SHOP-4"],
                     ["--reason", "duplicate", "--why", "x", "--duplicate-of", "SHOP-1"]):
            with self.subTest(args):
                self.refuses("close", "SHOP-1", *args)

    def test_close_twice_changes_nothing(self):
        self.shop.issues["SHOP-1"] = issue("SHOP-1", "x", state="Won't Do")
        self.assertFalse(self.ok("close", "SHOP-1", "--reason", "superseded", "--why", "x")["changed"])
        self.assertEqual([], self.shop.writes())

    def test_close_asks_which_state_when_it_cannot_tell(self):
        self.shop.states = [("Open", False), ("Parked", True), ("Done", True)]
        args = ["close", "SHOP-1", "--reason", "superseded", "--why", "x"]
        self.assertIn("Parked, Done", self.refuses(*args)["hint"])
        self.refuses(*args, "--state", "Open")
        self.configure(url=self.shop.url, discard_state="Parked")
        self.assertEqual("Parked", self.ok(*args)["state"])

    def test_create_sets_fields_texts_parent_and_tags(self):
        out = self.ok("create", "SHOP", "Buyers get a mail", "--description", "Why.", "--field", "type=user story",
                      "--field", "Assignee=marta", "--field-file", "Notes=-", "--parent", "SHOP-4",
                      "--tag", "needs-decision", stdin="Queue it.")
        created, command = [w["body"] for w in self.shop.writes()]
        self.assertEqual({"project": {"id": "0-1"}, "summary": "Buyers get a mail", "description": "Why.",
                          "customFields": [{"name": "Notes", "$type": "TextIssueCustomField",
                                            "value": {"text": "Queue it."}}]}, created)
        self.assertEqual("Type User Story Assignee marta subtask of SHOP-4 tag Needs-Decision", command["query"])
        self.assertEqual(("SHOP-9", [{"type": "subtask of", "key": "SHOP-4"}]), (out["created"], out["links"]))

    def test_create_checks_everything_before_creating(self):
        for args in (["--field", "Type=Poem"], ["--field", "Colour=red"], ["--field", "Type"], ["--tag", "latter"],
                     ["--field-file", "Notes=/no/such/file"]):
            with self.subTest(args):
                self.refuses("create", "SHOP", "x", *args)
        self.refuses("create", "NOPE", "x")
        self.refuses("create", "SHOP", " ")
        self.fails(1, "create", "SHOP", "x", "--parent", "SHOP-99")
        self.assertEqual([], self.shop.writes())

    def test_create_left_half_done_names_the_issue(self):
        self.shop.assist_errors["Type Bug"] = "locked"
        out = self.fails(1, "create", "SHOP", "x", "--field", "Type=Bug")
        self.assertEqual("SHOP-9", out["key"])
        self.assertIn("do not create it again", out["hint"])

    def test_link_reads_as_a_sentence_and_runs_once(self):
        self.assertTrue(self.ok("link", "SHOP-1", "depends-on", "SHOP-4")["changed"])
        self.assertFalse(self.ok("link", "SHOP-1", "depends on", "SHOP-4")["changed"])
        self.assertEqual(["depends on SHOP-4"], [w["body"]["query"] for w in self.shop.writes()])
        self.assertIn("relates to", self.fails(2, "link", "SHOP-1", "loves", "SHOP-4")["hint"])
        self.fails(2, "link", "SHOP-1", "relates to", "SHOP-1")

    def test_command_runs_on_every_issue_and_a_dry_run_on_none(self):
        out = self.ok("command", "tag later", "SHOP-1", "SHOP-4", "--dry-run")
        self.assertEqual((False, ["Do tag later"]), (out["ran"], out["would"]))
        self.assertEqual([], self.shop.writes())
        self.assertTrue(self.ok("command", "tag later", "SHOP-1", "SHOP-4", "--comment", "Not now.")["ran"])
        self.assertEqual([[{"name": "later"}]] * 2, [self.shop.issues[k]["tags"] for k in ("SHOP-1", "SHOP-4")])
        self.assertEqual("Not now.", self.shop.writes()[0]["body"]["comment"])

    def test_a_command_that_deletes_issues_is_refused(self):
        self.refuses("command", "delete", "SHOP-1")


if __name__ == "__main__":
    unittest.main()
