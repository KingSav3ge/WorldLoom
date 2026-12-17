# Phase 6: Household tab
phase-6. See `../overview.md` F-24. Data source: `GET /api/ww/campaigns/{cid}` → `view` (engine playthrough JSON). Rise adds `view.settlement` (rise_campaigns.view): household_name, inventory[{material, quantity, unit, available, reserved_for_work, protected_seed}], seed_reserve, camp{name, residents, present, shelter_places, shelter_shortfall}, projects[{kind, worker, status, worked_seconds, required_seconds}], provision{delivered, demand, deficit}, people (names), receipts (text). Needs exist only as engine text lines (e.g. "Name: hungry and tired …") from receipts/chronicle. The engine roadmap item E1.1 / C7.3 (docs/engine/NEEDS_LIST.md) is not yet published.

## Goal
Players see their household on a Household tab beside the story feed, using only what the engine publishes, with clear placeholders for what isn't published yet. The engine owner gets a precise request for the missing data.

## Functional requirements
- REQ-89 [always] The system shall show a "Household" tab next to the story feed on Play.
- REQ-90 [state] While in a Rise game, the system shall show the household name, the people, and the camp's residents, present count, shelter places and shortfall from `view.settlement`.
- REQ-91 [state] While in a Rise game at the stores, the system shall show each store item's quantity, unit, available, reserved for work and protected seed.
- REQ-92 [unwanted] If the engine reports no inventory (player not at the stores), then the system shall show "Stores are visible when you are at your stores."
- REQ-93 [state] While in a Rise game, the system shall show work in progress (kind, worker, status, progress as worked/required time).
- REQ-94 [state] While in a Rise game, the system shall show the latest provision (delivered, demand, deficit) exactly as the engine reports it.
- REQ-95 [state] While in a Rise game, the system shall show the latest needs lines (hunger/fatigue/debts) word for word from the engine text, with no app-side parsing into states (interpreted).
- REQ-96 [state] While in a 1415 game, the system shall show the character (name, place, activity, elapsed time) and the inspectable inventory.
- REQ-97 [always] The system shall show Health, Stats & skills, Ledger and Animals sections reading "Coming with the next engine update".
- REQ-98 [event] When a new engine result commits, the system shall refresh the Household tab with the updated view.
- REQ-99 [unwanted] If the view fails to load, then the system shall show "Household unavailable right now" while the story feed stays usable.
- REQ-100 [always] The system shall compute no household values (no totals, no need states, no progress beyond showing worked/required as the engine gives them).
- REQ-101 [always] The repo shall contain `docs/ENGINE_REQUEST_HOUSEHOLD.md` (Emergent layout: `/app/plan/ENGINE_REQUEST_HOUSEHOLD.md`) listing the exact fields needed, an example JSON shape, the suggested endpoint and the related NEEDS_LIST ids (E1.1, C7.3), plus the ENGINE-1 and speaker-attribution findings.

## Quality requirements
```
Q-22 Tag: Household.EngineAuthority
     Scale: displayed values not traceable to a view field or engine text
     Meter: code review plus API/UI compare on 1 Rise and 1 1415 game
     Must: 0
     Plan: 0
Q-23 Tag: Household.Freshness
     Scale: seconds from result commit to the tab showing the new values
     Meter: browser, 3 actions
     Must: 5
     Plan: 2
Q-24 Tag: Household.Layout
     Scale: px horizontal overflow at 360px and 1280px
     Meter: screenshot / scrollWidth
     Must: 0
     Plan: 0
```
