# Parallelism: finish faster where work is independent

Parallel subagents cut wall-clock time, but every extra agent pays its own
startup context. Fan out where the jobs are truly independent and big enough
to be worth it. Sequential stays the default.

| Where | What runs in parallel | Condition |
|---|---|---|
| spec / plan | One `sdlc-scout` per code area, spawned in one message | The feature spans separate areas (backend + app, plugin + MCP server) |
| build | One `sdlc-builder` per plan lane, each in its own worktree, then merged | The plan defines disjoint lanes; at most 3 |
| plan / review councils | All `sdlc-seat` agents in one message; on review, alongside `code-review` / `security-review` | Always: seats are independent; the judge waits for them |
| review fixes | One builder per lane of fixes | The fixes fall in disjoint files |

To make parallel spawns actually concurrent, issue them **in a single
message**. Batch the user's decisions from parallel work into one
`AskUserQuestion` (up to 4 questions), not one round-trip each.

## Several independent tasks at once

When the user hands over 2–3 unrelated tasks, give each its own feature
branch and worktree. Each task also gets its own PR.

1. For each task, run
   `git worktree add ../<repo>-<slug> -b feature/<slug> <base>`. Then run
   `sdlc.py new "<title>" --why "<evidence>"` from inside that worktree; it adopts the existing
   branch.
2. Plan each task. Approvals still need the user, so batch them: present
   the plans together and ask in one `AskUserQuestion`, one question per
   task.
3. Spawn one `sdlc-builder` per task in a single message, each told to work
   only under its worktree's absolute path. Review the same way, then hand
   each one off separately. The user confirms each branch's push and PR.

Don't run tasks in parallel if they touch the same files, or if one depends
on another. In those cases, chain them.
