# Phase 8: Engine 4.2.0 settled + Claude batches 1–3 on the web

phase-8. Source: Claude's hand-offs, a read-only copy in `/app/memory/handoffs_emergent/` (README, batch-1, batch-2, batch-3 part A, APP_CONTRACT.md). Standing rules: the app decides nothing, shows the engine's words as given, ignores unknown fields, and treats null as "not recorded" (show nothing or a dash, never zero). No AI on these screens.

Goal: the web app runs cleanly on 4.2.0 and shows everything 4.2.0 publishes: the clock, people with standing, places, reasons, Elin and Oren's replies, plain words, and stores and pack.

## Functional requirements
### 4.2.0 settled
- REQ-170 [always] The system shall run engine 4.2.0 with all backend tests and the sustained-play journey passing.
- REQ-171 [always] The system shall list 4.2.0 (and 4.0, 4.1, 4.1.1) in What's New and the release notes archive.
- REQ-172 [always] The system shall accept every receipt line kind the engine sends and voice lines by speaker (unknown kinds use the narrator).
- REQ-173 [always] The system shall open games created on 3.5.9.9 without errors, showing no clock for them.

### New game defaults (user decisions 2026-12-17)
- REQ-174 [event] When a player creates a first Rise game, the system shall send `clock_profile: clock-1`, `reply_profile: rise-replies-2`, `wording_profile: rise-words-1` and `needs_profile: rise-needs-4`.
- REQ-175 [event] When a player creates a 1415 (dated) game, the system shall send `clock_profile: clock-2` in the character choices.
- REQ-176 [state] While a dated game is being set up with the clock, the system shall show action lengths from `playable_openings[].clock_profiles["clock-2"]`.

### Clock (batch 1 §1, batch 2 §2)
- REQ-177 [state] While a game has a clock, the system shall show the time ("06:00") and part of day on the Play screen.
- REQ-178 [event] When a result arrives, the system shall show when it happened as "Day N, HH:MM" (day 0 shows as Day 1) and, for speech, how long it took.
- REQ-179 [unwanted] If a clock field is null, then the system shall show no time (never "00:00").

### People from the engine (batch 1 §2, batch 3 A4)
- REQ-180 [always] The system shall build the People tab from the engine's `view.people` (`fulcrum-people-1`) and retire the app's own list (`backend/people.py`).
- REQ-181 [always] The system shall list people in the engine's order with name, role, a "Household" mark, a "Here" mark, how and when first met, and standing (number and label) when not null.
- REQ-182 [always] The system shall not list the player's own character on People (user decision: follow the engine).
- REQ-183 [event] When the player opens a person, the system shall show standing, the events that changed it ("lent you grain, +10"), the relationship note once, what you know (word for word, with source, kind and time, "×N, last at" when repeated), what you said to them, and what's between you (obligations).
- REQ-184 [unwanted] If `relationship` is null or a section is unavailable, then the system shall show "Not recorded" or the engine's `note`.
- REQ-185 [always] The system shall keep the People note "WorldLoom shows only what your character has seen or been told." and the empty and error states with Retry.

### Places, scene titles, tabs (batch 1 note)
- REQ-186 [always] The system shall show the Chronicle Places area from the engine and remove its "Coming soon" marker.
- REQ-187 [event] When the player opens a place, the system shall show that place's timeline (`entity_id` passed through).
- REQ-188 [always] The system shall show `view.scene.title` as the scene name and never show `scene.location` as text.
- REQ-189 [state] While a Chronicle tab has no entries, the system shall show the normal empty state.

### Why did that happen? (batch 2 §1)
- REQ-190 [event] When the player taps "Why?" on a result in the story or Timeline, the system shall show a panel with who decided ("Your choice", "The rules of this campaign" or "<name> decided"), the engine's `because` sentences, and `chance.text` when not null.
- REQ-191 [unwanted] If the engine recorded no reason, then the system shall show the engine's `note` (never an empty panel and never an app-written or AI reason).
- REQ-192 [always] The system shall never show numbers, odds or dice for chance.
- REQ-193 [event] When an action is refused, the system shall show the engine's reason with the refusal (interpreted: only if the 4.2.0 host provides it; otherwise list it in plan/ENGINE_REQUESTS_FOR_CLAUDE.md).

### Replies, plain words (batch 2 note, batch 3 note)
- REQ-194 [event] When the player speaks to Elin or Oren, the system shall show the engine's reply text under the player's words, labelled with `speaker_name`.
- REQ-195 [always] The system shall show refused-attempt messages as the engine words them (no generic error), and action descriptions from the engine's `actions_for(state)`.

### Household stores and pack (batch 3 A3, stores note)
- REQ-196 [state] While the household sheet has `stores`, the system shall show the stores (items with `text`, set aside with why, carried packs) and fall back to `view.settlement` when absent.
- REQ-197 [always] The system shall show needs, debts (hours and minutes, never seconds), goods in and out, and sections' notes (health, skills, animals, age, job, coin) as the engine gives them, and "Not with you" when needs is null.
- REQ-198 [always] The system shall show the "Pack food" action when the engine lists it and its results as given.
- REQ-199 [always] The system shall never show ids (`elin`, `founder`) or underscores: use `_text` and name fields.
- REQ-200 [always] The system shall keep the Household tour working with the new sections.
- REQ-201 [always] The system shall keep /api/openapi.json up to date.

## Quality requirements
```
Q-50  Tag: Faithfulness (trust)
      Scale: count of shown values, reasons or lines not present in engine data, or reworded
      Meter: compare UI with the campaign API for 2 Rise games and 1 1415 game
      Must: 0
      Plan: 0
Q-51  Tag: Readability
      Scale: count of raw ids, underscores, bare seconds or "00:00" visible on Play, Household, People, Chronicle
      Meter: browser walk at 360 and 1280 px on a 3-day clock Rise game + an old 3.5.9.9 game
      Must: 0
      Plan: 0
Q-52  Tag: SaveCompatibility (lost my stuff)
      Scale: % of 3.5.9.9-era games that open and continue
      Meter: reopen existing games and take one action
      Must: 100%
      Plan: 100%
Q-53  Tag: Regression
      Scale: backend suite + sustained play on 4.2.0
      Meter: pytest + Run journey
      Must: all pass (concurrent-refresh flake excluded when it passes alone)
      Plan: all pass
Q-54  Tag: Load (phone hotspot)
      Scale: background requests per minute on Play while idle
      Meter: browser network log, 2 min idle
      Must: 0 new polling added
      Plan: 0
```
