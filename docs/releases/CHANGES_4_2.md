# WorldLoom 4.2 Pre-Alpha (written 4.2.0 in `VERSION.json`): batches 5 and 6 of the audit fixes

This release joins the work finished on 17 December 2026. The user asked for it
that day ("Go for 4.2", then "Release 4.2 now" on a decision card).

4.2 is still Pre-Alpha. Every new rule is opt-in, and games already in progress
keep their meaning. One fix applies to every game and is named as such. Village
runs give the same results as 4.1.1.

## Batch 5

- **Founding parties follow the travel rule (`region-settle-11`, opt-in).** The
  parties that found a new settlement now travel like other movers: placed at
  the new site, travel supplies deducted, unable to act and needs frozen for
  the journey time, at a family's pace of 2 km an hour (the user's choice of
  17 December 2026).
- **The game stays playable when AI turns run out.** A new data set
  (`fulcrum-reader-status-1`) says whether the AI reader is on, why not, how
  many requests are left and which reader read the last line. A test plays
  every first-Rise and living-Rise action with the AI off. Players are warned
  at 50 and 10 turns left and told at 0 (the user's choice of 17 December
  2026); counting turns per account is Emergent's side.
- **Plan for Emergent (not in the repositories): try before you sign up.** A
  guest plays to the end of game day 3, gets 20 AI turns once, and an unclaimed
  guest game is kept 30 days (the user, 17 December 2026).

## Batch 6

- **People data for the living-duchy Rise.** The living-duchy Rise now has the
  same "who you know" data as the first Rise, built only from what the founder
  has dealt with or had word of, with standing and readable labels. The Windows
  local app shows it as "People you know".
- **Plan for Emergent (not in the repositories): studio devlog and press
  page.** The user approves each post before it goes public; posts show what is
  not working yet, with figures; press contact is a form (17 December 2026).

## The user's two additions of 17 December 2026 (`rise-world-3`, opt-in)

"Yes and yes", 9:38 AM Halifax. `rise-world-3` is `rise-world-2` plus:

- **More plain words.** With no AI, the game's own reader also understands
  move, take, give, trade, make, work and promise (`freetext-3`). Words only;
  no new effects. The word lists are the developer's, kept for review.
- **People remember you between visits.** When the founder comes back to a
  settlement, its people regard the founder as they did at the last visit, and
  the founder them. No number is involved. Nothing fades with time away; that
  reading is the developer's, kept for review.

`rise-world-2` stays the default. The Windows local app starts new living-duchy
games on `rise-world-3`.

## Fix for every game

- Typed words where speech was followed by an everyday action caused an error
  in the plain reader. Fixed.

## Checks

- Engine suite: 1,524 tests pass (1 skip) in Fulcrum-Engine and 1,508 pass
  (7 skips) in the joined set.
- Local app host tests: 344 pass (7 skips).
- Village runs, 80 households, seed 7: 7 / 19 / 216 deaths. Unchanged.
- First-half-hour check: PASS, 0 faults. App contract test and release
  verification: pass.

## Known limits

- Nothing here was tried on a Windows computer or with a live AI key.
- The Windows local app does not yet show the reader status.
- The staged duchy test has passed 15 of 25 years; no new duchy work is in 4.2.
- `Emergent/` (web and phone apps, studio site) is unchanged. Guest play, AI
  turn counting, the devlog and press page, and the earlier sign-in and sync
  work still need Emergent's side. The Windows installer is not included.
