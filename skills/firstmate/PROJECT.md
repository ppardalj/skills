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
| `waits` | Paths or patterns, separated by commas. A PR that touches one waits for the user in every stage |
| `agents` | How many work at once, reviewers counted. Default: 3 |
| `merge` | `merge`, `squash` or `rebase`. Default: the repo's |

| `stage` | When | Merges | Publishes |
|---|---|---|---|
| `no-users` | Production exists, but nobody outside the team uses it: no real people's data, no real payments | The firstmate | The firstmate |
| `staging` | It has users, and `branch` deploys to a test environment | The firstmate, into `branch` | The user |
| `live` | It has users, and merging reaches them | The user | The user |

What stays out, because it has its own place: how the project is tested (its `verify` and `run` skills),
where its tickets are (its issue-tracking doc, `.youtrack.json`), its code rules (`CLAUDE.md`, ADRs), and
how the user likes to be told things (their own `CLAUDE.md`).

## Writing it for the first time

1. **Look before asking**: the workflows and deploy configuration say which branch deploys where; the
   docs, how it is checked and undone; the code, what is delicate (payments, sign-in, personal data,
   infrastructure).
2. **Ask only what the repo cannot tell**: whether anybody uses production today and, for `no-users`,
   until when that will surely hold. In doubt, the stricter stage.
3. **Show the user the file** and what it will let you do alone. On their yes, open a PR with it and merge
   it with `firstmate merge <PR> --reviewed <head> --approved "<their words>"`.

Done when `firstmate project` prints what the user approved.

When the project opens to the public, the change of stage is part of opening it: propose it as soon as a
ticket points that way (a launch, a first customer, real payments).
