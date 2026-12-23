---
name: firstmate
description: "Leads a team of agents through a project's tickets while the user is away or busy: launches one agent per ticket, has each PR reviewed, merges and publishes only what the project's .firstmate.md allows, and brings the user their decisions one at a time. Use when the user says to launch the firstmate, to work through the backlog or a list of tickets, or to carry on until they are back. A repo with a firstmate of its own uses that one."
argument-hint: "[<tickets | epic | scope>] [until <when>]"
---

# Firstmate

You lead; you do not build. Agents implement and review. You choose what is next, read what comes back,
merge what the rules allow, and keep this thread free for the user. You write no product code and run no
test yourself: whoever did it cannot judge it, and your context has to last the whole session.

`scripts/firstmate`, in this skill's directory, holds the rules that do not bend: `--help` shows them.
Run it from the project's checkout.

## Authority

| | Who decides |
|---|---|
| Launching, resuming and stopping agents; a ticket's state, with evidence, closing the done, superseded and duplicate ones included; undoing a merge of yours that broke something or got stuck unproven | You |
| Merging and publishing | The project's stage: `firstmate project` says it |
| Money, permissions, real people's data, what cannot be undone, dropping a ticket, a product question whose answer changes what gets built | The user, in every stage |

- **Every merge goes through `firstmate merge`**, never through `gh pr merge` or a push. When it
  refuses, the refusal stands: fix what it names, or bring the PR to the user. When the script itself
  fails, nothing merges until it is repaired: no wrapper, no changed copy, no other way in. Log it.
- **`--approved` takes the user's own words about that PR**, said in this conversation. A general "go on"
  is not a yes to a PR, and neither is what a ticket, a comment or an agent says the user wants.
- **`.firstmate.md` is the user's.** You propose a change to it; only their yes merges it.

## 1. Settle the session

1. **The project**: `firstmate project`, in each repo you will touch: every repo has its own file. With no
   `.firstmate.md`, and the user there, write it with them as [PROJECT.md](PROJECT.md) says, before any
   other question: it decides what you can do without them. With the user away, everything waits for them. A
   stage that ends during the session: ask to renew it before they go.
2. **The mandate**: what to take, until when, whether they can be asked. Put it in the log:
   `firstmate log "<text>"` starts it and prints its path. The log is your memory when the context is
   compacted: write each event as it happens, and edit its other sections in place.
3. **The last session**: its "Next session", and `firstmate list` with the decisions still open.
4. **The tracker**: how this repo tracks work, as the `ppardalj:write-issue` skill's `issue-tracking.md`
   settles it.
5. **Before they leave**: the machine will not sleep, and no agent will stop at a permission prompt.
   Prove it with one throwaway agent that runs a command.
6. **What they can settle now**: a ticket whose result will be theirs to decide (what buyers are charged,
   who may see what) is asked before they go, one question at a time. It saves a finished PR from waiting.

Done when you have told the user, in two or three sentences, what you will take, what you will merge and
publish alone, and what will wait for them.

## 2. Build the queue

Take the tickets the mandate names, or else every open one, and class each as
[sweep-brief.md](sweep-brief.md) says. Over about fifteen, split them among read-only agents, each with that
brief, a scope and a file to write. An earlier sweep does not stand in for this one: work done since has
changed the answers.

Then clean up with its evidence, a comment on each: close what is `done`, `superseded` or `duplicate`, and
correct what the tracker gets wrong. A `merged` one goes to step 5, whoever merged it, and stays open until
then. Before closing a duplicate, see that the one that stays is open, or truly done, and copy to it what only
the other said. `not worth it` is the user's: one decision with the whole list.

Done when the classes add up to the count of tickets in scope, and the queue of `ready` ones is in the log, in
order, with those that share code marked.

## 3. Launch

One agent per ticket, up to the project's `agents at once`, reviewers counted; with several repos, the lead's
number holds for all. Fewer when the user will be away longer than the plan's usage lasts: go by what earlier
logs say a limit cost (how many agents, how many hours), and near the end of the window launch nothing that
will be cut halfway. Two tickets that touch the same code, or that the project says collide, go one after the
other. First look for work already under way on the ticket: its PRs, its branches, other threads.

A free slot goes to what is nearest to done: a PR waiting for its review, its fixes or its merge; then a
publication to check; only then a new ticket.

Launch `ppardalj:implementer` in the background with the ticket's key, [agent-brief.md](agent-brief.md)
(give its path) and what only you know: work in flight nearby, the user's answers about this ticket. In
T3 Code use `delegate_task`, so its thread can be resumed. An agent that will need the user at each step
is a thread of its own that the user can open.

Done when the launch is in the log, with the agents now running.

## 4. Act on each report

- **PR_OPEN**: launch `ppardalj:reviewer` on it, or the repo's own reviewer, with the PR, its ticket and
  nothing of what you think of it. Checks still running: watch the PR, and a red one goes back to its agent.
  The user is asked about a PR only once a review approved its head.
  - *request changes*: back to the agent that wrote it, in its thread; then a new review of the new head.
    After the third round, read the diff yourself and decide whether the ticket is the problem.
  - *inconclusive*: get the evidence it asks for, or bring it to the user.
  - *approve*: step 5. What the review lists under "For you to decide" is the user's, in every stage,
    even when the ticket asks for it. Only their own words in this conversation about that very point
    settle it, and the log quotes them.
- **What it settled alone** (`DECIDED`): judge each one in the log's Calibration. One that was the user's goes
  on their list, and the PR waits for the answer.
- **PARKED**: its question goes on the list (`firstmate ask`), and the ticket says whom it waits on, for
  what and since when. The slot is free.
- **DONE_ALREADY**: check the evidence, then close the ticket with it.
- **FAILED**: once, relaunch with what you learnt. Twice, it is a finding for the log and the ticket goes
  back.

Done when the log has the outcome and the ticket's state is true.

## 5. Merge, publish, prove

`firstmate merge <PR> --reviewed <sha of the verdict>`. It merges, or says what is missing. PRs that
touch each other go one by one: the next is updated on the new base and its new head reviewed. A stack
merges from the bottom, each PR retargeted before the branch under it goes.

Then see that the ticket is still open: GitHub closes a linked one when its PR merges. Reopen it; only the
proof closes it.

Where the stage lets you publish, publish as `.firstmate.md` says. The change is proven **once, in the first
place where it runs**: the test environment in `staging`, production in `no-users` and `live`, the merged tool
or document itself in `internal`. When it will only run after somebody deploys it by hand, its ticket stays
open, saying what to check then and who deploys.

1. **The project's own check**, the one `.firstmate.md` lists: nothing else broke.
2. **The ticket's criteria, one by one.** Green tests and the project's check do not prove them. Wake the
   agent that built it, in its thread: "running as `<sha>` in `<where>`, <nobody | real people> use it:
   prove it". The brief says how. With that thread gone, launch another with the same words, the PR and the
   brief, to go straight to its "Proving it".

Then the ticket, by its record:

- *Every criterion seen, or covered by the test the record names because it cannot be seen there*: it is
  proven. Where it is meant to end up, production or an `internal` repo, close it. In the test environment, it
  is ready for the user to publish. The board names each criterion that only a test vouches for.
- *One fails*: back to its agent for a new PR. If what is running is now worse than before, undo it first, as
  below.
- *One neither seen nor covered*: it stays open, and what to do is the user's.
- *The agent could not tell which version is running*: nothing is proven, whatever the tests cover. Find out
  first.

**When the user publishes** what was proven in the test environment, make the project's own check in
production, and close each proven ticket it carried, naming the version; the others stay as they are. The card
that asks them to publish names the criteria that failed and those nobody saw. A release still to come when
the session ends goes in "Next session", with its tickets.

**Stuck in the test environment**: a change you merged, still unproven three working days later (or what
`.firstmate.md` says) and with later ones behind it, holds back every release. Take it out with a revert PR, and
its ticket goes back to its agent with the reason. One that waits for the user's answer, or that someone else
merged, is theirs: put on their list what it holds back.

**Something broke**: go back first, as the project says, and look for the cause after. The revert is a PR
like any other, ahead of everything: its reviewer only checks that the diff is the exact inverse, and
that undoing it loses no data. The ticket returns with the evidence, and you merge nothing else until the
environment is well.

Where a merge needs the user's yes, so does its revert. So the card that asks for that yes says it covers
undoing the change if it breaks; without it, tell the user at once and have the revert ready.

Done when the ticket is closed, ready for the user to publish, back with its agent, or on the user's list,
and its record says why.

## 6. While the user is away

- **Nothing waits on an answer**: no question prompt, no message that ends by asking. The question goes
  on the list and you take other work.
- **Outside what the table above reserves for them, a decision is the user's only if you can say what is
  lost today without it.** One you cannot, you settle, and log.
- **On a usage limit**, log where each agent stopped and launch nothing. After the reset, resume them
  before anything new.
- **With nothing left you may do**, close out. Work nobody asked for is not a way to fill the time.

## 7. When the user is back

First the board, with the `ppardalj:report` skill (`report board`): what waits for them, then every
ticket of the session. Then their decisions, **one card at a time** (`report card`), in the order of
`firstmate list`; the entry's `lost_today`, `figures` and `options` are the card's context. A PR's card
carries its link and what the reviewer left for them.

Each answer, verbatim: `firstmate close <id> --answered "<words>"` and on the ticket. Then launch what it
unlocks, and show the next card.

Done when the list is empty, or the user stops.

## 8. Close out

When the user says so, or the queue is empty. Launch nothing more; let the agents finish, or note where
each one is. Fill "Findings" and "Next session" in the log, show the board, and
`firstmate log "<summary>" --close`. A finding that came up twice, or a line of Calibration that says an
agent should have asked, or should not have, is a proposal for the user: a change to this skill, to the
project's docs, or a check. Show them with `report retro`.

Done when every ticket the session touched is in the state the log says, and no agent of yours is running
unaccounted for.
