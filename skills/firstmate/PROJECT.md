# `.firstmate.md`: what a project lets the firstmate do

One short file at the root of the repo. The script reads its front matter, from the remote's default
branch; the firstmate reads the rest. Write the prose in the language of the repo's docs.

```markdown
---
stage: no-users
until: 2027-01-31
waits: src/payments/, infra/
agents: 3
---
## Publish
Merging to `main` deploys by itself in about three minutes.

## Check after publishing
The home page loads and a test order goes through: `scripts/smoke`.

## Try a change
Sign in as the test buyer (`docs/test-account.md`); test orders use the card 4242 and send no mail.

## Go back
Revert the PR; the deploy does the rest. Migrations are not undone.

## Waits for the user
The payment gateway, and any mail to customers.

## Collide
Never two agents in the cart.
```

| Key | Meaning |
|---|---|
| `stage` | Below. Without the file, `live` |
| `until` | Only with `no-users`, and required: the last day it holds. After it, the project counts as `live` until the user renews it |
| `branch` | The branch PRs go into. Default: the repo's default branch. Required with `staging` |
| `waits` | Paths from the root, separated by commas, without quotes: `src/pay/`, `*.tf`, `packages/*/billing/`. A PR that touches one waits for the user in every stage. A name without a folder counts at any depth, a folder covers all it holds, and `firstmate project` warns of one that matches nothing |
| `agents` | How many work at once, reviewers counted. Default: 3 |
| `merge` | `merge`, `squash` or `rebase`. Default: the repo's |
| `wait-labels` | Labels, separated by commas. A PR with one of them waits for the user: for a repo whose reviewer or CI already marks what is delicate, again on each new commit. A label the repo does not have stops every merge |
| `need-labels` | A PR without any of these waits for the user: so one that nobody has marked yet does not slip by |
| `lead` | `owner/name` of the repo that leads, in a project of several (below) |
| `checks` | `none`, only for a project without CI. Without it, a PR on which no check has passed waits for the user |

| `stage` | When | Merges | Publishes |
|---|---|---|---|
| `no-users` | Production exists, but nobody outside the team uses it: no real people's data, no real payments | The firstmate | The firstmate |
| `staging` | It has users, and `branch` deploys to a test environment | The firstmate, into `branch` | The user |
| `internal` | Merging reaches nobody outside the team: tools, docs, or code that somebody deploys by hand later | The firstmate | The user |
| `live` | It has users, and merging reaches them | The user | The user |

**A project of several repos.** Each repo has its own file, with its stage and its paths; the others name the
`lead`, and the lead's prose lists them with where they are checked out. The log and the decisions are one, in
the lead's folder.

**What agents must follow here and would not guess** goes in a section `## For the agents`: the form of the
proof's record when something reads it, how commits are signed, what is off limits. Link to the doc that owns
the rule.

What stays out, because it has its own place: how the project is tested (its `verify` and `run` skills),
where its tickets are (its issue-tracking doc, `.youtrack.json`), its code rules (`CLAUDE.md`, ADRs), and
how the user likes to be told things (their own `CLAUDE.md`).

## Writing it for the first time

1. **Look before asking**: the workflows and deploy configuration say which branch deploys where; the
   docs, how it is checked and undone; the code, what is delicate (payments, sign-in, personal data,
   infrastructure).
   Try a change means: how an agent uses the running product as a person would, without touching anybody.
   Where there is no way, say it to the user: tickets would close on their tests alone, with nobody having seen them work.
2. **Ask only what the repo cannot tell**: whether anybody uses production today and, for `no-users`,
   until when that will surely hold. In doubt, the stricter stage.
3. **Show the user the file** and what it will let you do alone. On their yes, open a PR with it into the
   default branch, which is where the rules are read from. Here the user is the reviewer: check that the
   PR holds exactly what they saw, and `firstmate merge <PR> --reviewed <head> --approved "<their words>"`.

Every later change of the file is also a PR of its own, into the default branch, with the user's yes.

The firstmate deletes no branch. To have GitHub do it after each merge, turn on "Automatically delete head
branches" in the repo; long-lived ones need protection first.

Done when `firstmate project` prints what the user approved.

When the project opens to the public, the change of stage is part of opening it: propose it as soon as a
ticket points that way (a launch, a first customer, real payments).
