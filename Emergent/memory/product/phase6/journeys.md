# Phase 6 journeys

- id: JRN-53
  steps: Open a Rise game, click the Household tab.
  expected: Household name, people, camp residents/shelter places and the latest provision are shown, matching view.settlement.

- id: JRN-54
  steps: In Rise, go to your stores, open Household.
  expected: Each store item shows quantity, unit, available, reserved for work and seed, matching the engine.

- id: JRN-55
  steps: In Rise, away from the stores, open Household.
  expected: "Stores are visible when you are at your stores."

- id: JRN-56
  steps: Start building shelter, open Household.
  expected: Work in progress lists the project with worker, status and worked/required time.

- id: JRN-57
  steps: Play until hungry or tired, open Household.
  expected: The engine's needs line is shown word for word.

- id: JRN-58
  steps: Take an action while the Household tab is open.
  expected: The values update within a few seconds without a reload.

- id: JRN-59
  steps: Open a 1415 game, click Household.
  expected: Character name, place, activity, time and inspectable inventory are shown. No Rise sections.

- id: JRN-60
  steps: Look at the Health, Stats & skills, Ledger and Animals sections in either game.
  expected: Each reads "Coming with the next engine update".

- id: JRN-61
  steps: The campaign view request fails.
  expected: "Household unavailable right now" is shown, and the story tab still works.

- id: JRN-62
  steps: Open the engine request doc.
  expected: It lists the needed fields, an example shape, the endpoint, E1.1/C7.3, ENGINE-1 and speaker attribution.
