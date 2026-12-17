# Phase 2: Rise rise-needs-3 in the app, plus Alpha-grade narration
phase-2. See `../overview.md` (F-10..F-15), `Emergent/plan/WORLDWARD_ALPHA_WORK_ORDER.md` §1–2 (now `/app/plan/...` on the Emergent layout), and the engine rules at `/app/upstream_ww/WorldWard/docs/engine/NEEDS_AND_RELIEF_RULES.md`.
Phase 1 delivered a running app on engine 3.5.9.8 at /app/backend and /app/frontend.

## Goal
Players can start a Rise game on the `rise-needs-3` profile and use foraging and Oren's deals, all shown from engine output. Narration is budgeted, grounded and fails safe.

## Functional requirements
### Rise rise-needs-3
- REQ-24 [always] The system shall offer the `rise-needs-3` profile in Rise setup, labelled "Needs, steward, ford, foraging and Oren's own day and offers".
- REQ-25 [event] When the player selects rise-needs-3, the system shall show the engine's review summary before creation.
- REQ-26 [unwanted] If the engine rejects creation, then the system shall show the engine's message without creating a campaign.
- REQ-27 [state] While the engine lists `forage`, the system shall show it as an action.
- REQ-28 [state] While the engine lists `accept_deal`, the system shall show it as an action.
- REQ-29 [state] While the engine lists `decline_deal`, the system shall show it as an action.
- REQ-30 [state] While the engine lists `oren_work`, the system shall show it as an action.
- REQ-31 [always] The system shall show Oren's offer, the deal due time and any lapse using only the engine's inspection text (no app-side computation).
### Narration (A4-G08)
- REQ-32 [always] The system shall cap narrations per user per day at 20 for Free and 200 for Narrator Plan, with both values stored in admin-editable settings.
- REQ-33 [always] The system shall stop paid narration for everyone once the global daily AI narration spend reaches $5 (admin-editable).
- REQ-34 [event] When a narration call completes, the system shall record the provider, model, input/output tokens, cost, user and time in Mongo.
- REQ-35 [state] While a cap or the spend limit is reached, the system shall show the engine text with the notice "Daily narration limit reached; showing the recorded result." and keep play available.
- REQ-36 [event] When narration is produced, the system shall run a grounding check (rules plus a cheap model) against the engine text and the received scene.
- REQ-37 [unwanted] If the narration states an outcome, item, number, person or place absent from the engine text or scene, then the system shall discard it, show the engine text and log the case.
- REQ-38 [unwanted] If the narration provider times out, errors or refuses, then the system shall show the engine text with "Narration unavailable; the result stands as recorded."
- REQ-39 [event] When the player retries narration, the system shall re-narrate the stored result without re-running the engine action.
- REQ-40 [always] The system shall keep an evaluation set of 30 recorded engine results (Rise and 1415) with a written pass/fail rubric (faithful, no invented facts, readable) in `backend/tests/narration_cases/`.
- REQ-41 [event] When an admin runs the evaluation, the system shall report the pass rate.
- REQ-42 [always] The system shall not contain the AI decision helpers `npc_turn` or `jev_decide`.
- REQ-43 [always] The system shall let the admin view and edit the caps and spend limit from the admin UI (interpreted).

## Quality requirements
```
Q-6  Tag: Narration.Faithfulness
     Scale: % of the 30 eval cases passing the rubric
     Meter: eval runner, 1 full run
     Must: 90
     Plan: 100
Q-7  Tag: Narration.Budget
     Scale: narrations served beyond a user's cap
     Meter: backend test calling narrate cap+3 times
     Must: 0
     Plan: 0
Q-8  Tag: Play.NeverBlocked
     Scale: actions blocked by narration failure, cap or grounding failure
     Meter: backend tests with forced provider errors and cap reached
     Must: 0
     Plan: 0
Q-9  Tag: Narration.Latency
     Scale: seconds from action commit to narration shown (incl. grounding check)
     Meter: browser, 5 actions
     Must: 15
     Plan: 8 (estimate)
Q-10 Tag: Engine.Authority
     Scale: Oren offer/due/lapse values computed in app code
     Meter: code review plus UI compare with engine inspection text
     Must: 0
     Plan: 0
```
