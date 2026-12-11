# Council: plan

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | important | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1331`, `plugins/jb-sdlc-plugin/scripts/sdlc.py:1000-1007`, `plugins/jb-sdlc-plugin/references/council.md:113-114` | `track` pops verdicts but keeps `council-<phase>.md` with rounds 1..n; under AC1 no record is accepted after a switch past round 1 until the file is hand-edited. Handle it and extend `test_track_change_clears_verdict` (`tests/test_council.py:407-414`). |
| 2 | nit | `plugins/jb-sdlc-plugin/tests/test_council.py:125-133` | Renumber the `n=3` round at `:130` so only the must-fix refusal fires. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1481-1484` | Use `v.get("round", 0)` in the new check. |
| 4 | nit | `docs/sdlc/2026-12-11-council-round-numbering-must-start-at-1/plan.md` | AC1 test should assert no `plan` verdict is stored after the refusal. |
| 5 | nit | `plugins/jb-sdlc-plugin/tests/test_council.py:364-373` | The rewritten `escalate()` needs a seed before each record (`scripts/sdlc.py:1103`). |
Seat verdict: REVISE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1331` | `track` clears verdicts; AC1 closes the post-switch path to ESCALATED. Add a test: round 2, `track`, then round 2/3 refused. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1057` | Re-recording round 3 after APPROVE can escalate; not a bypass. Document it in council.md. |
| 3 | nit | `plugins/jb-sdlc-plugin/tests/test_council.py:364-371` | Synthetic fixtures only; no secrets, finance data, subprocess or path handling. |
Seat verdict: APPROVE

### Judge
Judge verdict: REVISE
Must-fix:
- A1, B1 plugins/jb-sdlc-plugin/scripts/sdlc.py:1331 `cmd_track` pops verdicts but leaves `council-<phase>.md` with rounds 1..n; `parse_round` reads the highest round (sdlc.py:1003) and refuses repeats (sdlc.py:1006-1007), so after a switch past round 1 (or a refused round 1 followed by an appended round 2, tests/test_council.py:121-126) no record is accepted. Say how to restart (clear/archive in `cmd_track` or a documented restart), update references/council.md:113-114, and extend `test_track_change_clears_verdict` (tests/test_council.py:407-414).
Dropped (uncited):
- none

## Round 2 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1330-1331` | Must-fix resolved. Read the old track before `s["track"] = a.track`, as `s.get("track", "full")` like `cmd_council` (`:1467`), so no `council-plan.None.md`. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1101-1105` | After a switch, old-track seat runs since plan.md's last change can prove the fresh round 1 (pre-existing); worth one line in council.md. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1446` | Confirmed only `cmd_council` reads the council file; `council diff` exits on no verdict (`:1455`). |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1323-1331` | A track switch now cleanly restarts an escalated council; not a bypass (full re-opens all approvals, lite needs `--note`, history keeps the escalation). Say so in the plan and council.md. |
| 2 | nit | `plugins/jb-sdlc-plugin/hooks/gate.py:200-202` | `Path.replace` over an older archive (lite→full→lite→full) silently loses possibly uncommitted rounds; use a numbered name or refuse to overwrite. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:30` | Check the stored track is in `TRACKS` before building the archive name. |
Seat verdict: APPROVE

## Round 3 (delta)

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1323-1325` | The back-and-forth test needs `--note` on `track lite`, archives the full file as `council-plan.full.1.md`, and must record a lite round again before the second `track full` for `.lite.2` to appear. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1320` | Use the defaulted old track in the "already on" guard too; say what happens to an invalid stored track. |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1320` | The guard reads the raw track while the archive uses the `full` default; harmless, but make it consistent. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1101-1105` | council.md should say plainly that old-track seat runs can prove the new track's round 1, which still needs the new track's seat count. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:30` | Refuse an invalid old track before popping verdicts or renaming anything. |
Seat verdict: APPROVE
