# Phase 8 journeys (earlier journeys stay valid unless superseded)

- id: JRN-150
  steps: Create a new first Rise game.
  expected: The game opens at 06:00, morning. The setup sent clock-1, rise-replies-2, rise-words-1 and rise-needs-4. "Pack food" is in the action list.

- id: JRN-151
  steps: Take an action and speak to Elin in the new Rise game.
  expected: The time moves on. The result shows "Day 1, HH:MM", and the speech shows how long it took. Elin's reply shows under your words, labelled "Steward Elin".

- id: JRN-152
  steps: Open a Rise game made on 3.5.9.9.
  expected: It opens with no clock and no "00:00", and takes another action without error.

- id: JRN-153
  steps: Create a new 1415 game with the quay opening.
  expected: Setup shows the clock action lengths. The game shows the time of day. Results show times.

- id: JRN-154
  superseded: [JRN-120, JRN-137]
  steps: Open People on a Rise game after getting Elin's grain and Oren's deal.
  expected: Elin and Oren and household members are listed, but not your own character. Each shows how and when they were first met and a standing label. Opening Elin shows the standing number, events like "lent you grain, +10", what you know, what you said, and obligations, all word for word with times.

- id: JRN-155
  steps: Open People on a 1415 game.
  expected: Fewer records. Relationship shows the engine's note or "Not recorded". No error.

- id: JRN-156
  steps: Open Chronicle → Places on the Rise game, then open "The commons".
  expected: There is no "Coming soon". The places listed are those the character has records of, with the current one marked. Opening one shows its timeline.

- id: JRN-157
  steps: Tap "Why?" on a result in the story and in the Timeline.
  expected: A panel shows who decided, the engine's reasons as a list, and chance in words, never numbers. A result with no recorded reason shows the engine's note.

- id: JRN-158
  steps: Try an action somewhere it isn't allowed (e.g. feed household away from the stores without a pack).
  expected: The engine's plain refusal reason shows (e.g. "You need to be at the clearing. Nothing changed and no time passed."), not a generic error.

- id: JRN-159
  steps: Open the Household tab on the new Rise game after packing food.
  expected: Stores show items with set-aside parts and why, and the pack shows what's carried. Debts show hours and minutes. Notes appear for health, skills, animals, age and job. There are no ids, underscores or bare seconds, at 360 and 1280 px.

- id: JRN-160
  steps: Open What's New.
  expected: 4.2.0 is listed (with 4.0, 4.1 and 4.1.1 in the archive).

- id: JRN-161
  steps: Read aloud a 4.2.0 result with Elin and Oren lines.
  expected: Their lines are in their own voices. Lines of unknown kinds use the narrator. No error.

- id: JRN-162
  steps: Leave Play idle for 2 minutes and watch the network.
  expected: No new repeated requests.
