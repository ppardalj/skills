"""The report skill: cards and retrospectives rendered from JSON through its templates."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/report"
SCRIPT = SKILL / "scripts/report"
TEMPLATES = SKILL / "templates"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                          cwd=cwd)


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def render(self, kind, data, *extra):
        """Renders data (a dict or a fixture name) and returns (process, page text or None)."""
        if isinstance(data, str):
            data = fixture(data)
        src = self.tmp / "data.json"
        src.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "page.html"
        proc = run(kind, src, "--out", out, *extra)
        return proc, (out.read_text(encoding="utf-8") if out.exists() else None)

    def assertRefused(self, proc, *named):
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertTrue(proc.stdout.startswith("error: "), proc.stdout)
        self.assertIn("\nhint: ", proc.stdout)
        for name in named:
            self.assertIn(name, proc.stdout)


class CardRenders(Case):
    def test_question_options_recommendation_and_default(self):
        proc, page = self.render("card", "card.json")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("<h1>¿Avisamos por correo cuando un disco agotado vuelve?</h1>", page)
        self.assertIn('<div class="o r"><b>A</b><div><p><b>Avisar</b> (recomendada)', page)
        self.assertEqual(page.count('class="o r"'), 1)
        self.assertIn("<b>Dejarlo</b>", page)
        self.assertIn("<b>Por qué la A:</b> ya sabemos", page)
        self.assertIn("<b>Si no contestas:</b> la B.", page)

    def test_every_block_renders(self):
        _, page = self.render("card", "card.json")
        self.assertIn("<h2>Lo que pasó en noviembre</h2>", page)
        self.assertIn('<b class="tone-bad">41 de 120</b>', page)
        self.assertIn("<h3>Hoy</h3>", page)
        self.assertIn("<h3>Después</h3>", page)
        self.assertEqual((page.count('class="step bad"'), page.count('class="step ok"')), (1, 1))
        self.assertEqual(page.count('<div class="ar">↓</div>'), 3)
        self.assertIn('<td class="bad">A mano</td>', page)
        self.assertIn("<p>Un bloque <code>html</code> va tal cual.</p>", page)
        self.assertIn('<p class="m"><b>Detalle:</b>&#32;el correo lleva un enlace para <b>no recibir más</b>', page)

    def test_a_quiz_shows_the_right_choice_and_the_why_once_picked(self):
        _, page = self.render("card", "card.json")
        self.assertEqual(page.count('type="radio" name="q0"'), 3)
        self.assertIn('class="c ok"><b>B</b> Los tres', page)
        self.assertIn('<p class="fb bad"><b>No, es la B:</b> el aviso no reserva nada', page)
        self.assertIn('<p class="fb good"><b>Correcto:</b> el aviso no reserva nada', page)

    def test_a_quiz_without_choices_or_with_a_wrong_index_is_refused(self):
        card = fixture("card.json")
        card["quiz"] = [{"q": "¿Qué pasa si…?", "a": "Nada."}]
        self.assertRefused(self.render("card", card)[0], "quiz[0].a")
        for right in (3, -1, True, "1"):
            with self.subTest(right=right):
                card["quiz"] = [{**fixture("card.json")["quiz"][0], "right": right}]
                self.assertRefused(self.render("card", card)[0], "quiz[0].right")
        card["quiz"] = [{**fixture("card.json")["quiz"][0], "choices": ["Sí", "No"]}]
        self.assertRefused(self.render("card", card)[0], "quiz[0].choices")

    def test_prints_the_page_path_as_toon_or_json(self):
        src = self.tmp / "mine.json"
        shutil.copy(FIXTURES / "card.json", src)
        proc = run("card", src)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((self.tmp / "mine.html").exists())
        self.assertIn(f"page: {self.tmp / 'mine.html'}\n", proc.stdout)
        proc = run("card", src, "--json")
        self.assertEqual(json.loads(proc.stdout)["page"], str(self.tmp / "mine.html"))

    def test_values_are_escaped_and_only_html_blocks_pass_raw(self):
        data = fixture("card.json")
        data["question"] = "¿<script>alert(1)</script> & co?"
        data["context"] = [{"html": "<i>raw</i>"}, {"text": "[aquí](https://example.com/1) `x<y`"}]
        _, page = self.render("card", data)
        self.assertIn("¿&lt;script&gt;alert(1)&lt;/script&gt; &amp; co?", page)
        self.assertNotIn("<script>", page)
        self.assertIn("<i>raw</i>", page)
        self.assertIn('<a href="https://example.com/1" target="_blank" rel="noopener">aquí</a>', page)
        self.assertIn("<code>x&lt;y</code>", page)

    def test_a_long_card_is_rendered_with_a_warning(self):
        data = fixture("card.json")
        data["options"][1]["means"] = " ".join(["palabra"] * 80)
        proc, page = self.render("card", data)
        self.assertEqual(proc.returncode, 0)
        self.assertIsNotNone(page)
        self.assertIn("about 60", proc.stderr)
        self.assertRegex(proc.stdout, r"words: \d+")


class RetroRenders(Case):
    def test_counts_the_kinds_used_and_opens_the_first_three(self):
        proc, page = self.render("retro", "retro.json")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(re.findall(r'<b class="tone-\w+">(\d .*?)</b>', page),
                         ["1 arquitectura", "1 barrera", "2 herramientas", "1 instrucción"])
        self.assertEqual(page.count('<details class="item" open>'), 3)
        self.assertEqual(page.count('<details class="item">'), 2)
        self.assertEqual(re.findall(r'<span class="t">(.*?)</span>', page),
                         [item["title"] for item in fixture("retro.json")["items"]])
        self.assertIn("<h2>Tu decisión: ¿qué pongo en marcha?</h2>", page)

    def test_a_kind_without_items_is_not_counted(self):
        data = fixture("retro.json")
        data["items"] = data["items"][:1]
        _, page = self.render("retro", data)
        self.assertNotIn("0 ", "".join(re.findall(r'<b class="tone-\w+">(.*?)</b>', page)))

    def test_only_architecture_may_leave_out_why_nothing_stronger(self):
        _, page = self.render("retro", "retro.json")
        self.assertEqual(page.count("Por qué no algo más fuerte."), 4)
        data = fixture("retro.json")
        del data["items"][1]["why_not_stronger"]
        self.assertRefused(self.render("retro", data)[0], "items[1].why_not_stronger")

    def test_open_first_changes_how_many_are_open(self):
        data = fixture("retro.json")
        data["open_first"] = 0
        _, page = self.render("retro", data)
        self.assertNotIn("<details class=\"item\" open>", page)

    def test_an_unknown_kind_is_refused(self):
        data = fixture("retro.json")
        data["items"][4]["kind"] = "rule"
        proc, page = self.render("retro", data)
        self.assertRefused(proc, "items[4].kind", "guardrail")
        self.assertIsNone(page)


class FiguresSayWhatTheyCount(Case):
    """A figure missing what it counts or what it leaves out is refused, the missing part named."""

    def card_with(self, figure):
        data = fixture("card.json")
        data["context"] = [{"figures": [figure]}]
        return data

    def test_without_excludes(self):
        proc, page = self.render("card", self.card_with({"value": "5.655", "label": "pedidos con tarjeta",
                                                         "counts": "pedidos de diciembre por fecha de compra"}))
        self.assertRefused(proc, "context[0].figures[0].excludes")
        self.assertIsNone(page)

    def test_without_counts(self):
        proc, page = self.render("card", self.card_with({"value": "5.655", "label": "pedidos con tarjeta",
                                                         "excludes": "los cancelados"}))
        self.assertRefused(proc, "context[0].figures[0].counts")
        self.assertIsNone(page)

    def test_blank_counts(self):
        proc, _ = self.render("card", self.card_with({"value": "1", "label": "x", "counts": " ",
                                                      "excludes": "nada"}))
        self.assertRefused(proc, "context[0].figures[0].counts")

    def test_both_are_drawn(self):
        _, page = self.render("card", self.card_with({"value": "5.655", "label": "pedidos con tarjeta",
                                                      "counts": "pedidos de diciembre por fecha de compra",
                                                      "excludes": "los cancelados"}))
        self.assertIn("<b>Cuenta:</b> pedidos de diciembre por fecha de compra. "
                      "<b>Deja fuera:</b> los cancelados.", page)


class BadData(Case):
    def test_a_misspelt_field_is_named(self):
        data = fixture("card.json")
        data["if_no_anwser"] = data.pop("if_no_answer")
        proc, _ = self.render("card", data)
        self.assertRefused(proc, "if_no_anwser", "if_no_answer")

    def test_a_card_needs_exactly_one_recommended_option(self):
        data = fixture("card.json")
        data["options"][0]["recommended"] = False
        self.assertRefused(self.render("card", data)[0], "options", "recommended")
        data["options"][0]["recommended"] = data["options"][1]["recommended"] = True
        self.assertRefused(self.render("card", data)[0], "options", "recommended")

    def test_a_block_with_two_kinds_is_refused(self):
        data = fixture("card.json")
        data["context"] = [{"text": "a", "html": "<b>b</b>"}]
        self.assertRefused(self.render("card", data)[0], "context[0]")

    def test_invalid_json_and_missing_file(self):
        bad = self.tmp / "bad.json"
        bad.write_text("{", encoding="utf-8")
        self.assertRefused(run("card", bad), "bad.json")
        self.assertRefused(run("card", self.tmp / "nope.json"), "nope.json")


class ChangesLiveInTheTemplates(Case):
    """A change to a template reaches every later report of its kind."""

    def test_a_modified_template_folder_shows_the_change(self):
        templates = self.tmp / "templates"
        shutil.copytree(TEMPLATES, templates)
        card = templates / "card.html"
        card.write_text(card.read_text(encoding="utf-8").replace("<h2>Opciones</h2>", "<h2>Elige</h2>"),
                        encoding="utf-8")
        css = templates / "report.css"
        css.write_text(css.read_text(encoding="utf-8") + ".changed{}\n", encoding="utf-8")
        _, before = self.render("card", "card.json")
        _, after = self.render("card", "card.json", "--templates", templates)
        self.assertIn("<h2>Opciones</h2>", before)
        self.assertIn("<h2>Elige</h2>", after)
        self.assertIn(".changed{}", after)

    def test_the_page_carries_the_shared_stylesheet_and_no_style_of_its_own(self):
        _, page = self.render("retro", "retro.json")
        css = (TEMPLATES / "report.css").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"<style>(.*?)</style>", page, re.S), [css])

    def test_the_examples_of_the_reference_render(self):
        reference = (SKILL / "REFERENCE.md").read_text(encoding="utf-8")
        examples = re.findall(r"```json\n(.*?)```", reference, re.S)
        self.assertEqual(len(examples), 3)
        for example in examples:
            data = json.loads(example)
            kind = "retro" if "items" in data else "board" if "columns" in data else "card"
            proc, _ = self.render(kind, data)
            self.assertEqual(proc.returncode, 0, proc.stdout)


class Contract(Case):
    """Help and bad arguments never act; exit codes 0, 1, 2."""

    def assertWroteNothing(self):
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_no_arguments_and_help_print_help_and_write_nothing(self):
        for args in ((), ("-h",), ("--help",), ("card", "--help"), ("retro", "-h")):
            with self.subTest(args):
                proc = run(*args, cwd=self.tmp)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertTrue(proc.stdout.startswith("usage: "), proc.stdout)
                self.assertIn("examples[", proc.stdout)
                self.assertWroteNothing()

    def test_help_as_json(self):
        help_ = json.loads(run("--help", "--json").stdout)
        self.assertEqual(set(help_), {"usage", "commands", "flags", "examples"})
        self.assertEqual([c["name"] for c in help_["commands"]], ["card", "retro", "board"])
        self.assertGreaterEqual(len(help_["examples"]), 2)

    def test_bad_arguments_exit_2_and_write_nothing(self):
        shutil.copy(FIXTURES / "card.json", self.tmp / "c.json")
        for args in (("--no-such-flag-xyz",), ("poster", "c.json"), ("card", "c.json", "--no-such-flag-xyz"),
                     ("card",)):
            with self.subTest(args):
                proc = run(*args, cwd=self.tmp)
                self.assertRefused(proc)
                self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["c.json"])

    def test_a_broken_template_exits_1(self):
        templates = self.tmp / "templates"
        shutil.copytree(TEMPLATES, templates)
        (templates / "card.html").write_text("<h1>$nonexistent</h1>", encoding="utf-8")
        proc, page = self.render("card", "card.json", "--templates", templates)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("nonexistent", proc.stdout)
        self.assertIsNone(page)


class BoardRenders(Case):
    def test_what_waits_comes_first_and_what_advances_is_folded(self):
        proc, page = self.render("board", "board.json")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("waiting: 2", proc.stdout)
        self.assertIn("<h2>Te esperan: 2</h2>", page)
        self.assertEqual((page.count('class="w1"'), page.count('class="w"')), (1, 1))
        self.assertLess(page.index("¿Avisamos"), page.index("El tablero"))
        self.assertIn('<div>El aviso de disco repuesto</div><div class="tone-warn">Espera a: ti</div>', page)
        self.assertIn("<summary>1 sin esperar a nadie</summary>", page)
        self.assertIn("<summary>2 sin esperar a nadie</summary>", page)
        self.assertIn("&lt;acentos&gt;", page)
        self.assertEqual(page.count("Vacío"), 1)

    def test_nothing_waiting_is_said(self):
        _, page = self.render("board", {**fixture("board.json"), "waiting": []})
        self.assertIn("Nada. Todo lo demás avanza sin ti.", page)

    def test_a_wrong_card_is_named(self):
        data = fixture("board.json")
        data["columns"][0]["cards"][0]["waits_on"] = ""
        self.assertRefused(self.render("board", data)[0], "columns[0].cards[0].waits_on")
        self.assertRefused(self.render("board", {**data, "columns": []})[0], "columns")


if __name__ == "__main__":
    unittest.main()
