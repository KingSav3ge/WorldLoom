# Phase 7: People tab, Household tour, engine update notice

phase-7. See `../overview.md` (Phase 7 rows F-40..F-44). Engine rules from AGENTS.md hold: the app shows only what the engine recorded for this player. It never invents relationships, knowledge or outcomes. Household tab = phase 6 (Claude's PR #27).

Goal: players see who they have met and what they were told. New players get a walk-through of the Household tab. Admins learn about new engine editions and apply them safely.

## Functional requirements
### People tab (F-40, F-41)
- REQ-130 [always] The system shall show a "People" tab on Play beside Story and Household.
- REQ-131 [always] The system shall list only people the engine recorded for this player's campaign: introductions, communication results, received testimony originators, people named in the player's own results, and household members.
- REQ-132 [always] The system shall show each person's name, how they were first met with the in-game time, and how many things they said to the player.
- REQ-133 [event] When the player opens a person, the system shall show that person's recorded lines and mentions from oldest to newest, in the engine's exact wording.
- REQ-134 [always] The system shall show the relationship as "Not recorded yet" for every person.
- REQ-135 [always] The system shall show the note "WorldLoom shows only what your character has seen or been told." on the People tab.
- REQ-136 [unwanted] If no person is recorded yet, then the system shall show "You haven't met anyone yet."
- REQ-137 [unwanted] If the people data fails to load, then the system shall show "People couldn't be loaded. Try again." with a Retry button.
- REQ-138 [always] The system shall never include people or facts from another player's campaign or from the full campaign template.
- REQ-139 [always] The system shall commit the request for Claude at `plan/CLAUDE_PEOPLE_VIEW_REQUEST.md`, copied from `/app/memory/product/phase7/CLAUDE_PEOPLE_VIEW_REQUEST.md`.

### Household tour (F-42)
- REQ-140 [event] When a player opens the Household tab for the first time, the system shall start a short tour.
- REQ-141 [always] The system shall show tour step 1, titled "Needs", pointing at each person's needs.
- REQ-142 [always] The system shall show tour step 2, titled "Ledger", pointing at the ledger.
- REQ-143 [always] The system shall show tour step 3, titled "Provisions", pointing at the last provision.
- REQ-144 [event] When the player taps Skip or finishes step 3, the system shall store the tour as seen on the account.
- REQ-145 [state] While the tour is marked seen, the system shall not start it again on any campaign or device.
- REQ-146 [event] When the player taps "Replay tour" in Settings, the system shall start the tour the next time the Household tab opens.
- REQ-147 [unwanted] If a step's target is not on screen (for example, no provision yet), then the system shall show that step centred without a pointer.
- REQ-148 [always] The system shall explain the sections in general terms and never state game facts the engine didn't record (interpreted).

### Engine update notice (F-43, F-44)
- REQ-150 [always] The system shall store the GitHub connection id as GITHUB_CONNECTION_ID in backend/.env and get a token from Emergent's access-token endpoint at run time, keeping it in memory only.
- REQ-151 [event] When the daily check runs, the system shall read `VERSION.json` on `main` of KingSav3ge/WorldLoom.
- REQ-152 [unwanted] If GitHub can't be reached or the connection has expired, then the system shall record the check as failed with its reason and keep the running engine.
- REQ-153 [state] While main's edition is newer than the running edition, the system shall show admins the banner "WorldLoom <new> is available (running <old>)".
- REQ-154 [always] The system shall hide the banner from non-admin players.
- REQ-155 [event] When an admin taps "Update now", the system shall run the existing safe refresh (trial host, same-campaign check, swap, rollback), fetching main through the GitHub connection.
- REQ-156 [state] While an update is running, the system shall show "Updating…" with the button disabled.
- REQ-157 [event] When the update succeeds, the system shall show "Now running WorldLoom <new>" and hide the banner.
- REQ-158 [unwanted] If the update fails, then the system shall show "Update failed; still running WorldLoom <old>." with the reason.
- REQ-159 [unwanted] If an admin taps "Update now" twice, then the system shall run only one update.
- REQ-160 [always] The system shall only check (never swap the engine) on backend start and in the daily check; only an admin pressing "Update now" installs a new engine (user decision 2026-12-17).
- REQ-161 [always] The system shall never push, write or change anything on GitHub.
- REQ-162 [always] The system shall show the last check's time and result on the admin page.

## Quality requirements
```
Q-40  Tag: People.Faithfulness (trust)
      Scale: count of people or lines shown that are absent from this player's engine records
      Meter: compare the People tab against /results, receipts and received sources for 2 Rise games and 1 1415 game
      Must: 0
      Plan: 0
Q-41  Tag: People.Privacy (someone else saw my stuff)
      Scale: count of people from another player's campaign visible
      Meter: two players, each with games; API and UI cross-check
      Must: 0
      Plan: 0
Q-42  Tag: Tour.Clarity
      Scale: clicks to finish or skip the tour
      Meter: browser
      Must: ≤ 4
      Plan: 3
Q-43  Tag: Tour.Fit (it broke on my device)
      Scale: px of tour card overflow at 360 px width
      Meter: browser screenshot at 360 and 1280
      Must: 0
      Plan: 0
Q-44  Tag: Update.Safety (lost my stuff)
      Scale: % of campaigns that still open after Update now (success or rollback)
      Meter: run the update once with a forced failure and once successfully
      Must: 100%
      Plan: 100%
Q-45  Tag: Update.Secrecy (exposure)
      Scale: count of GitHub tokens in files, logs, Mongo, git config or API responses
      Meter: grep after a check and an update
      Must: 0
      Plan: 0
Q-46  Tag: People.Speed
      Scale: ms from tapping People to the list rendered, 3-day Rise game
      Meter: browser, 3 trials
      Must: 2000
      Plan: 800
```
