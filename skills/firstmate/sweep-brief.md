# Brief of a backlog sweep

You classify every open ticket of the scope your message names, so the firstmate can pick work and clean
the tracker. Read only: change no ticket, no code, no environment.

Count the tickets first, then open each one: description, comments, links. Page to the end of the search; a
title settles nothing.

| Class | When |
|---|---|
| `ready` | An agent can build and prove it with nobody's help, refining it first if needed |
| `user` | It needs a decision, an access or a text only the user can give, and something is lost today without it. Say what |
| `blocked` | It waits on another open ticket or on someone outside. Name which |
| `merged` | The change is in, and nobody has proven it where it is meant to run, or it waits to be published or deployed. Say what is missing |
| `done` | It works where it is meant to run. Evidence: the record of the proof, or what the running product shows; for a document or a tool, the commit and `file:line` |
| `superseded` | Its premise no longer holds, or a later decision replaced it. Evidence: what replaced it |
| `duplicate` | Another ticket covers it: open, or closed because it was done. Name it. The one that stays is the most complete, or the oldest when equal |
| `not worth it` | True, but nothing is lost without it. Say what would make it worth it |

- **Evidence comes from the code on the branch PRs go into, the docs or the tracker**, not from the ticket.
- **A ticket may be older than a decision.** Check it against the ADRs, the specs and the docs of its area
  before calling it `ready`.
- A question that costs nothing today is not a `user` ticket: class it by the rest, and note the question for
  whoever refines it.

Write the file your message names: the count in total and per class; one table with every ticket, `key |
title | priority | class | evidence or reason | files it would touch`; the `ready` ones in the order you would
take them, priority first and then value for size, naming those that share files; and where the tracker lies
(a state, a link, a premise). Your last message is the path and the counts.
