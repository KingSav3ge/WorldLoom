# Phase 3: Sustained play journey
phase-3. See `../overview.md` F-16 and the work order §3 (`/app/plan/WORLDWARD_ALPHA_WORK_ORDER.md`). Phase 2 delivered rise-needs-3 and Alpha narration (eval 27/30).

## Goal
An automated, re-runnable journey proves that long play through `/api/ww/*` has no dead ends, conserves stock and reloads identically, for both Rise and 1415.

## Functional requirements
- REQ-44 [event] When the journey runs, the system shall create a rise-needs-3 game and play 3 in-game days through `/api/ww/*`.
- REQ-45 [always] The Rise journey shall found the camp, build shelter, handle hunger and fatigue, take relief, forage, and accept and complete one Oren deal.
- REQ-46 [event] When the Rise journey reaches its end, the system shall save, reload and continue the game.
- REQ-47 [event] When the journey runs, the system shall play a 1415 start for 20 turns.
- REQ-48 [always] The journey shall assert that at least one action is available at every step.
- REQ-49 [always] The journey shall assert that stock is conserved, using only engine-reported quantities.
- REQ-50 [always] The journey shall assert that the story feed after reload is identical to the one before.
- REQ-51 [event] When the journey finishes, the system shall write a report to `test_reports/` (pass/fail per assertion, steps, engine version), with the latest kept as `test_reports/sustained_play_latest.json`.
- REQ-52 [event] When the engine refresh swaps in a new engine, the system shall run the journey (or make it runnable with one command plus an admin button) (interpreted).
- REQ-53 [unwanted] If an assertion fails, then the report shall name the step, the action and the engine text where it failed.
- REQ-54 [always] The narration grounding check shall accept time spans that are faithful conversions of engine time (e.g. "an hour" for "1 hour") (interpreted, from the phase 2 eval).

## Quality requirements
```
Q-11 Tag: Play.NoDeadEnds
     Scale: steps with zero available actions
     Meter: journey run, Rise 3 days + 1415 20 turns
     Must: 0
     Plan: 0
Q-12 Tag: Save.Integrity
     Scale: feed entries differing after reload
     Meter: journey run
     Must: 0
     Plan: 0
Q-13 Tag: Journey.Runtime
     Scale: minutes for a full journey run
     Meter: 1 run
     Must: 20
     Plan: 8 (estimate)
Q-14 Tag: Narration.Faithfulness
     Scale: eval pass rate %
     Meter: narration_eval.py, 1 run
     Must: 90
     Plan: 100
```
