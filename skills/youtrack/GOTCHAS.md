# YouTrack gotchas

- **A link search names the other side's role.** `depends on: SHOP-98` finds the issues that depend on
  SHOP-98; what SHOP-98 depends on is `is required for: SHOP-98`. Likewise `subtask of: SHOP-4` lists
  the children of SHOP-4. `youtrack show` already lists both sides, each as a sentence about the issue.
- **A link's `direction` misleads in a raw read.** On `Depend` the outward name is `is required for`, so
  `INWARD` means "depends on".
- **`/api/commands` answers `{}`, applied or not.** A workflow can refuse the change without an error.
  `state`, `close` and `link` read the issue back themselves; after `command`, you do.
- **An issue has one parent.** `subtask of <new parent>` replaces the old one.
- **A command with an unknown tag creates it.** `create --tag` refuses it; `command 'tag …'` does not.
- **A raw read returns only ids** unless its `fields` parameter names what it wants, and at most 42
  items unless `$top` says more.
- **YouTrack's MCP** gives the number of links, not which issues they are, and returns an issue's
  comments even when asked for none.
