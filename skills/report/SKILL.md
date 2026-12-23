---
name: report
description: "Renders a decision card, a board of where things stand, a retrospective or a short quiz as an HTML page from a JSON file, always in the same shape. Use when the user must take a decision and needs its context, when showing how several pieces of work stand, when presenting a retrospective's improvements, or when a change deserves a quiz on its consequences."
---

# Report

The same kind of report always has the same shape, so the user knows where to look. You write its
content as JSON; `scripts/report`, in this skill's directory, checks it and draws the page. The
fields of each kind, with an example, are in [REFERENCE.md](REFERENCE.md).

| Report | Command | Shape |
|---|---|---|
| Decision card | `report card <file>.json` | Where we are, the question, the drawn context, two or three options with one recommended, why, what happens without an answer |
| Retrospective | `report retro <file>.json` | The improvements, most severe first, each with its remedy type; then the decision, drawn as on a card |
| Board | `report board <file>.json` | What waits for the user, the first one apart; then a kanban naming whom each stuck card waits on, with what advances alone folded under its count |

All take an optional quiz at the end.

## Steps

1. **Write the JSON** outside the repo (a session or temporary folder), in the language of the user
   and in their words. The labels of the templates are in Spanish.

   Done when someone who arrives cold can choose from the page alone: it says who is affected, with
   a concrete example, and what each option means for them. Internal notation, criterion numbers and
   unexplained ticket keys mean it is not ready.
2. **Render it.** An error names the field to fix. A `words:` above 80 on a card means its own text
   is too long: aim for about 60, and let the drawn context carry the rest.
3. **Look at the page, then show it.** In T3 Code, `html_preview` and then `html_render` with its
   path. Elsewhere open it in the browser (`xdg-open`, `open`, `start ""`).

   Done when the user has the page in front of them. The reply around a card adds nothing: no
   status, no other topic.

## Rules

- **One decision per card**, one card at a time. The next one comes after the answer.
- **Doing nothing**, or dropping the work, is an option whenever it is viable.
- **Every figure says what it counts and what it leaves out.** The script refuses one that does not:
  a number counted by the wrong date or over the wrong population misleads whoever decides on it.
- **The quiz asks for consequences** ("what happens if…?"), with plausible wrong answers. It is
  optional for the user and never blocks the work.
- **A change to how reports look goes into `templates/`**, in this skill's repo, so every later report
  has it. Try it first with `--templates <folder>`. An installed copy of the plugin is overwritten by
  the next update.
