# Phase 2 journeys

- id: JRN-14
  steps: Open Rise setup, choose "Needs, steward, ford, foraging and Oren's own day and offers".
  expected: The engine's review summary is shown before the Create button is used. Creating it opens Play for a rise-needs-3 game.

- id: JRN-15
  steps: In a rise-needs-3 game, play until hungry, then choose Forage.
  expected: Forage appears as a listed action. Taking it adds an engine result to the feed (1 hour at the clearing).

- id: JRN-16
  steps: Play until a household shortfall, wait for Oren's offer, accept it, then do Oren work.
  expected: Accept/decline appear when the engine offers them. Oren's offer and due time are shown in the engine's words. After working, the engine text shows the deal completed.

- id: JRN-17
  steps: Accept an Oren deal and let 24 in-game hours pass without working it.
  expected: The engine's lapse text is shown. Later offers are refused per the engine text.

- id: JRN-18
  steps: Decline Oren's offer.
  expected: The engine result for the decline appears. No deal is shown as due.

- id: JRN-19
  steps: A Free player takes actions with narration on until 20 narrations are used today, then takes one more action.
  expected: The 21st result shows the engine text with "Daily narration limit reached; showing the recorded result." The action still commits.

- id: JRN-20
  steps: Admin sets the Free cap to 2 in the admin settings, then a Free player narrates 3 times.
  expected: The third shows the limit notice. The settings value persists after reload.

- id: JRN-21
  steps: Global spend reaches the $5 limit (simulated via the admin setting or the recorded cost).
  expected: All users get the engine text plus the limit notice. Play continues.

- id: JRN-22
  steps: The narration provider is forced to fail (timeout/error).
  expected: The feed shows the engine text with "Narration unavailable; the result stands as recorded." Retry re-narrates without a new engine result (the Chronicle count is unchanged).

- id: JRN-23
  steps: Narration that invents a person or number not in the engine text is fed to the grounding check.
  expected: It is discarded, the engine text is shown, and a grounding-failure log entry exists.

- id: JRN-24
  steps: Admin runs the narration evaluation set.
  expected: The report shows 30 cases and a pass rate ≥ 90%.

- id: JRN-25
  steps: Inspect the narration usage log after narrating.
  expected: Each call has its provider, model, tokens and cost recorded.

- id: JRN-26
  steps: Search the backend for npc_turn / jev_decide.
  expected: Not present. App startup and all phase 1 journeys still pass.
