---
name: ci-failure
description: "Shows only what the failed step of a GitHub Actions run wrote, instead of the whole log. Use when a PR check or a workflow run is red and you need to know why."
---

# CI failure

`scripts/ci-failed-step`, in this skill's directory, prints the failed step's name, its command and
the last 60 lines it wrote, without timestamps, colours or the other steps.

```sh
ci-failed-step <run URL>   # every failed job of the run
ci-failed-step <job URL>   # one job, even while the rest of the run goes on
ci-failed-step <job id>    # a job of the current directory's repo
```

`gh pr checks <PR>` gives the job URLs. When the cause is further up, add `--all` for the step's whole
output. It needs `gh`, signed in with access to the repo.
