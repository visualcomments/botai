# Session Handoff

## Current Objective

- Goal: Реализовать P0–P5 harness engineering для botai
- Current status: P0–P5 complete; unit normalization now keeps the source pair and flags unknown units
- Branch / commit: main / f811fad + uncommitted working-tree changes

## Completed This Session

- [x] Added `make check` and `make harness-audit`
- [x] Added `init.sh`
- [x] Added `features/feature_list.json`
- [x] Added `PROGRESS.md`
- [x] Added `SESSION_HANDOFF.md`
- [x] Added `harness-status`, `session-bootstrap`, and `session-handoff`
- [x] Added offline policy scenarios under `scripts/evals/`
- [x] Added full CLI transfer scenario with isolated temporary workspace
- [x] Added `blockers` report for evidence-backed learning blockers
- [x] Added `context-status` with progressive-disclosure tiers and deterministic character counting
- [x] Added `session-budget` CLI for teaching step budget with warn/exhausted states
- [x] Added design document: `docs/harness-improvements.md`
- [x] Investigated `tests/` — directory exists and tracked in git (35 files)
- [x] Added `scripts/botai_core/units.py` — cm -> m with `source_value`/`source_unit`
- [x] Extended `experiments.record_observation` with an optional `unit`; normalized and source pairs are stored together
- [x] Unknown units get `needs_review`, keep the source number, and are excluded from analysis with a stated count
- [x] Added fixtures `tests/fixtures/units/measurement_cm.json` and `measurement_unknown_unit.json`
- [x] Added `tests/test_units.py` — 29 assertions
- [x] Normalized `Makefile` line endings (mixed CRLF/CR broke `make check`)

## Verification Evidence

| Check | Command | Result | Notes |
|---|---|---|---|
| Python syntax | `python3 -m compileall -q scripts` | passed | |
| Unit tests | `PATH=.botai/runtime/venv/bin:$PATH make test` | passed | Existing suite + `test_units.py` |
| Harness audit | `make harness-audit` | passed | 0 failures |
| Pedagogical evals | `python3 scripts/evals/run.py` | passed | 9 scenarios |
| Unit provenance | `python3 tests/test_units.py` | passed | 29 assertions |
| Full check | `PATH=.botai/runtime/venv/bin:$PATH make check` | passed | exit 0; compile + tests + harness audit |

## Files Changed

- `scripts/botai_core/units.py`
- `scripts/botai_core/experiments.py`
- `scripts/botai_core/__init__.py`
- `tests/test_units.py`
- `tests/fixtures/units/measurement_cm.json`
- `tests/fixtures/units/measurement_unknown_unit.json`
- `Makefile` (test target + line endings)
- `features/feature_list.json`
- `PROGRESS.md`
- `SESSION_HANDOFF.md`

## Decisions Made

- Keep the existing SQLite store authoritative for learning state.
- Keep P0 state files focused on harness operation, not learner answers.
- Do not add network access, new dependencies, or model calls.

## Blockers / Risks

- The `Makefile` had mixed CRLF/CR line endings that made `make check` fail before any change; normalized to LF.
- Core dependencies are not installed system-wide (PEP 668). A local venv exists at `.botai/runtime/venv`; run checks with `PATH=.botai/runtime/venv/bin:$PATH`.
- The `units` table is intentionally narrow (cm -> m). Adding a unit is a data change, not a new code path; an unknown unit stays `needs_review`.

## Next Session Startup

1. Read `AGENTS.md`.
2. Read `features/feature_list.json` and `PROGRESS.md`.
3. Read this handoff.
4. Run `./init.sh`.
5. All registered P0-P5 features are completed — select the next vertical slice.

## Recommended Next Step

Select the next vertical slice. The unit-provenance path is verified offline:
a normalized value and its source pair are stored together, and an unknown
unit is visible as `needs_review` instead of being silently converted.
