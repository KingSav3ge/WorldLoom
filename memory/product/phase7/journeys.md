# Phase 7 journeys (all earlier journeys stay valid)

- id: JRN-120
  steps: Open a Rise game where the player has met Elin and Oren, then tap the People tab.
  expected: Elin, Oren and the household members are listed, each with how and when they were first met. Relationship reads "Not recorded yet". The note "WorldLoom shows only what your character has seen or been told." is shown.

- id: JRN-121
  steps: On the People tab, open Oren.
  expected: His recorded lines and mentions show oldest to newest, word for word as in the Story feed. Nothing appears that isn't in the engine's records.

- id: JRN-122
  steps: Open the People tab on a brand-new game, before meeting anyone.
  expected: "You haven't met anyone yet." appears, or only household members if the engine records them.

- id: JRN-123
  steps: Open the People tab on a 1415 game after a few turns of speech.
  expected: Only people the player spoke with or heard from are listed. No one from the campaign template that the player hasn't met.

- id: JRN-124
  steps: Player B opens their own People tab, then calls the people API with Player A's campaign id.
  expected: B never sees A's people. The API call is refused (403 or 404).

- id: JRN-125
  steps: Make the people data fail to load (for example, engine host down), then open People.
  expected: "People couldn't be loaded. Try again." with a Retry button. Story still works.

- id: JRN-126
  steps: A new player opens the Household tab for the first time.
  expected: The tour starts: "Needs" → "Ledger" → "Provisions", each pointing at its section. Finishing takes 4 clicks or fewer.

- id: JRN-127
  steps: Tap Skip on step 1. Reopen Household on this game, on another game, and after signing in on another browser.
  expected: The tour does not start again.

- id: JRN-128
  steps: Tap Settings → "Replay tour", then open Household.
  expected: The tour starts again from "Needs".

- id: JRN-129
  steps: Open the tour on a game with no provision yet, at 360 px width.
  expected: The "Provisions" step shows centred without a pointer. No card overflow at 360 px.

- id: JRN-130
  steps: Admin runs the engine check ("Check now" or a test hook) while main's edition equals the running one.
  expected: No banner. The admin page shows the last check time and "Up to date".

- id: JRN-131
  steps: Use the test hook to make main look newer (for example 3.5.9.10) and run the check. Sign in as admin, then as a player.
  expected: The admin sees "WorldLoom 3.5.9.10 is available (running 3.5.9.9)" with Update now. The player sees no banner.

- id: JRN-132
  steps: Admin taps Update now, then quickly taps it again.
  expected: "Updating…" shows with the button disabled, and only one update runs. On success, "Now running WorldLoom <new>" shows and the banner hides. Existing campaigns still open.

- id: JRN-133
  steps: Force the update to fail with a test hook, then tap Update now.
  expected: "Update failed; still running WorldLoom 3.5.9.9." with a reason. Campaigns still open.

- id: JRN-134
  steps: Make the GitHub connection look expired with a test hook, then run the check.
  expected: The admin page shows the check failed, with the reason. No crash, and the engine keeps running.

- id: JRN-135
  steps: After a check and an update, search files, logs, git config, Mongo and API responses for the GitHub token.
  expected: The token is found nowhere.

- id: JRN-136
  steps: Read plan/CLAUDE_PEOPLE_VIEW_REQUEST.md on the Emergent branch.
  expected: The request for Claude is committed.
