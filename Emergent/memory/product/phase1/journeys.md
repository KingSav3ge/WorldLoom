# Phase 1 journeys

- id: JRN-90
  steps: Open the sign-in page.
  expected: The WorldLoom icon is shown as the logo, the wordmark reads "WORLDLOOM", the version reads "WorldLoom 3.5.9.9 · Fulcrum Engine", the tab title contains "WorldLoom", the tab icon is the WorldLoom icon. No "WorldWard" anywhere on the page.

- id: JRN-91
  steps: Sign in as a player; visit Library, Play, Chronicle, Campaigns, Storybook, Store, Billing, Settings, About, legal pages; open the mobile menu at 375 px.
  expected: Header, menu and footer show "WORLDLOOM"; every page uses "WorldLoom"; the credit line reads "WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine."; zero visible "WorldWard"/"WORLDWARD".

- id: JRN-92
  steps: Open a gift preview link while signed out; open a public shared storybook.
  expected: Both pages say WorldLoom (e.g. "New to WorldLoom?", "Recorded by the Fulcrum Engine · WorldLoom"); no "WorldWard".

- id: JRN-93
  steps: In Play or Chronicle open Share, then the email envelope link.
  expected: The mail draft subject is "Read my WorldLoom story" and its body says WorldLoom.

- id: JRN-94
  steps: Admin opens the email log and the Narration admin page; trigger a test email (e.g. gift reminder run).
  expected: Admin pages say WorldLoom; the logged email's sender name and content say WorldLoom, not WorldWard.

- id: JRN-95
  steps: As a creator (or admin), download a monthly statement as CSV and as PDF.
  expected: Files are named `worldloom-creator-statement-...`; the heading inside reads WorldLoom.

- id: JRN-96
  steps: Call the API status endpoint and open /api/openapi.json.
  expected: App name / API title is "WorldLoom"; edition is 3.5.9.9; all `/api/ww/*` routes still exist with the same paths.

- id: JRN-97
  steps: Check refresh status after backend start.
  expected: The running engine is 3.5.9.9 from KingSav3ge/WorldLoom; the refresh status shows success; What's New shows the 3.5.9.9 notes.

- id: JRN-98
  steps: Create a Rise game with rise-needs-3, play past the first in-game day so at least two provisions are recorded (e.g. wait until day 2 provision).
  expected: Play side panel "Last provision" shows the newest provision time (after 86400 s, e.g. 108000 s or later), not the day-1 value.

- id: JRN-99
  steps: In a Rise game, get Elin's relief and accept and work off an Oren deal; turn on Read aloud for those receipts.
  expected: Elin's lines are spoken in Elin's cast voice (default shimmer), Oren's in Oren's (default onyx), narration lines in the narrator voice (default fable); the on-screen wording is exactly the engine's text.

- id: JRN-100
  steps: Read aloud a result that has no per-line speakers (an older receipt or a 1415 result).
  expected: It is read in the narrator voice; no error.

- id: JRN-101
  steps: Admin turns on the TTS failure test hook, then the player reads an Elin receipt aloud.
  expected: The text stays on screen, one toast appears, play continues; no crash.

- id: JRN-102
  steps: Fetch a Rise campaign through the app API.
  expected: The response contains the engine's household sheet with schema `fulcrum-household-1`; health, skills and animals sections show available: false for the first Rise.

- id: JRN-103
  steps: Create a Rise game and a 1415 game before the engine refresh (or use ones created by the earlier edition), then refresh and reopen them.
  expected: Both open, show their feed identically, and accept a next action.

- id: JRN-104
  steps: Run the sustained-play journey (admin "Run journey").
  expected: All 7 assertions pass on 3.5.9.9; the engine finding about the stale latest provision no longer appears.

- id: JRN-105
  steps: Simulate a failed engine refresh (e.g. bad upstream).
  expected: The app keeps running the last working engine and the Library shows the failure notice.

- id: JRN-106
  steps: Open a Rise game that has played at least one day, switch Play to the Household tab.
  expected: People with their needs and the ledger (debts, goods in/out) are filled; Health, Stats & skills and Animals each show the engine's note or "Not available yet in this campaign." instead of being blank; no "WorldWard"; switching back to Story keeps the feed.
