# Council: review

## Round 1

### Seat A
Lens: correctness
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1494` | New APPROVE/OVERRIDDEN check reads `v["round"]`, not `v.get("round", 0)`; a hand-edited verdict without a round gives a traceback (same pattern at `:1497`). |
| 2 | nit | `plugins/jb-sdlc-plugin/tests/test_council.py:445` | `assertEqual(self.record().returncode, 0, self.record().stderr)` runs `record` twice. |
| 3 | nit | `plugins/jb-sdlc-plugin/tests/test_council.py:211` | AC2 is tested only after APPROVE, not after OVERRIDDEN (reachable only at round 3, where the cap already refuses k+2). |
Seat verdict: APPROVE

### Seat B
Lens: security/privacy
| # | severity | ref | finding |
|---|---|---|---|
| 1 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1101-1105` | After `track`, old-track seat runs can prove the new track's round 1; documented, gated by `--note`. A `council_reset_at` lower bound would be stricter. |
| 2 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1335-1340` | Archive path is built from fixed parts only; rename before `save` fails closed. |
| 3 | nit | `plugins/jb-sdlc-plugin/scripts/sdlc.py:1490-1499` | No new route to APPROVE or ESCALATED without real rounds. |
| 4 | nit | `git diff main...HEAD -- docs` | No secrets or finance data in committed docs or fixtures. |
Seat verdict: APPROVE
