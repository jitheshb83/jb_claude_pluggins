# Conformance and PR body reference

Part of the [jb-sdlc-plugin README](../README.md).

## Conformance and the PR body

After the code council, `sdlc.py conformance` writes `conformance.md` in the
feature dir. The script writes it and the hook refuses edits to it. It
holds file names, AC ids, verdicts and cost figures only; its own headings
give the AC-to-test table, the file-to-plan table and `## Gaps`.

Matching is by name, not behaviour. A Changes row matches a file by its exact
path, or a directory ending in `/` with two or more segments; there are no
globs. List one repo-root-relative path per row.

`approve review` refuses when `conformance.md` is missing, the code changed
since it was generated, or Gaps isn't `None`. Fix a gap in the code or the
plan, then regenerate. For files the plan never mentioned, you can waive them
with `sdlc.py conformance --accept "<your words>"`. That covers only the files
unplanned at that moment, never an AC with no test. Your words are stored in the committed `state.json`, so never put private data in them.
`conformance.md` and the PR body show only the file names and "accepted by
user". Features created before 0.6.0 skip this gate.

`sdlc.py pr-body` prints a `## Council and cost` section: the verdict, round,
track and short head of each council, the conformance result, then tokens and
cost per phase from the ledger (`null` where it has no figure). It never
holds prompts, outputs, finance data or your words. `pr-body --write` puts it
into an existing `pr.md`, replacing an older copy (it refuses a missing or blank file: write the
description first), and `approve ship` refuses a `pr.md`
without the current council, conformance and accepted-file lines (the cost
table isn't compared, since it changes with every agent turn) or without any
description text outside the `## Council and cost` section.

`status` adds a `merge` field once a feature has shipped: `awaiting`,
`merged #<n>` when `gh` finds the merged PR, `merged` when the branch is
already contained in the base, or `unknown` when `gh` is unavailable or
`SDLC_NO_GH` is set. Answers from `gh` are cached in the git dir
(`merged #N` for good, `awaiting` for 2 minutes), so a repeated `status`
makes no `gh` call. The phase and gates are unchanged, so `done` still means
"every gate approved".
