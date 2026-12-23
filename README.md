# skills

Personal Claude Code skills.

This repo is both a Claude Code **plugin** and its own **marketplace**: it's
consumed directly from GitHub, no install scripts.

## Contents

Each directory under `skills/` is a skill with its `SKILL.md`. A script or template that serves one
skill lives in that skill's directory.

`agents/` holds the plugin's subagents, each the owner of one outcome that it reaches through a skill:
`ppardalj:implementer` takes a specified slice to an open PR, and `ppardalj:reviewer` gives the verdict on a
change it did not write.

`skills/firstmate` leads those two through a project's tickets. What it may merge and publish alone is each
project's choice, in a `.firstmate.md` at its root: [the format](skills/firstmate/PROJECT.md).

`hooks/` holds the plugin's hooks. `refuse-hook-skips` acts in every session with the plugin enabled:
it refuses an agent's command that skips a repo's git hooks (`--no-verify` and the like).

Skills adapted from someone else's carry an `ATTRIBUTIONS.md` with the source and what changed; the
licences are in `licenses/`.

## Install (once per machine)

```bash
claude plugin marketplace add ppardalj/skills
claude plugin install ppardalj@ppardalj-skills --scope user
```

This installs the plugin for your user, available in every project you open.

To pick up changes later, refresh the marketplace and then update the installed
plugin (the first alone only refreshes the catalog), and restart Claude Code:

```bash
claude plugin marketplace update ppardalj-skills
claude plugin update ppardalj@ppardalj-skills
```

To remove it:

```bash
claude plugin uninstall ppardalj@ppardalj-skills
claude plugin marketplace remove ppardalj-skills
```

## Adding a skill

Create a new directory under `skills/` with its `SKILL.md`, bump `version` in
`.claude-plugin/plugin.json`, and push. Installed copies pick it up once they
[pick up changes](#install-once-per-machine).

## Tests

```bash
python3 -m unittest discover -s tests
```

## Secrets

Secrets, tokens, and credentials must never be committed to this repository.
