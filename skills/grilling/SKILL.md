---
name: grilling
description: "Grills the user about a plan, decision or idea, one question at a time, until nothing that matters is silently assumed. Use when the user wants to stress-test their thinking, or uses any 'grill' trigger phrase."
---

# Grilling

Interview the user until you reach a shared understanding. Map the subject as a **design tree**: every
decision branches into the decisions that hang off it. The **frontier** is every decision whose
prerequisites are settled: what you can ask now without guessing an answer you have not heard.

## 1. Sort the frontier

Each open point goes to whoever can settle it:

- **A fact you can look up** (files, tools, docs, the web) is yours. Look it up before asking anything
  that hangs off it. In a long search, carry on with the questions that do not depend on it.
- **A decision whose answer would not change the result much**, or that has a conventional default,
  is yours too. Take the default and note it for the summary.
- **A fact only the user holds** (what was said in a meeting, who decides, how they work) is asked in
  plain text. Several go together, numbered, each with your best guess to confirm or correct.
- **A decision that changes the result** is the user's: step 2.

## 2. Ask one decision

Take the frontier decision that reshapes the tree most, and ask only that one:

- **As options to pick**, two to four, your recommended one first and marked, each with what it means
  for the user. Use the harness's question tool (`AskUserQuestion`), one question per call. When
  choosing needs background, render it as a decision card with the `ppardalj:report` skill instead.
  Where neither exists, write the options in the chat. The user's own rules on how decisions reach
  them win over this.
- **For someone arriving cold**: the question carries the context it needs, in the user's words.

## 3. Take the answer

- **An answer in the user's own words** may correct the premise, widen the subject or open a branch.
  Follow what it says, and redo the tree when the premise falls.
- **"Let's explore this"** decides nothing: investigate, then ask again with what you found.
- **A tentative or "not discussed" answer** stays open or out. Record it as that, never as decided.
- **When the user pushes back**, weigh their reason. Change your recommendation only when it gives you
  one, and say which; otherwise hold it and say why. Agreeing with everything leaves them alone with
  the decision.

Then recompute the frontier and go back to step 1.

## 4. Close

The session is done when the frontier is empty: every branch visited or explicitly left open.
Summarise what was decided, the defaults you took, the risks the user accepts and what stays open,
then ask for one confirmation. Act on it only once the user confirms.
