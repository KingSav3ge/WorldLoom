# WorldLoom 4.1 Pre-Alpha (written 4.1.0 in `VERSION.json`): batches 3 and 4 of the audit fixes and the duchy work as it stands

This release joins the work finished by 16 December 2026. The user asked for it
on 16 December 2026: "each iteration should be 2 batches if applicable", then
"Push the duchy work to as is with the changes we've made so far, further duchy
refinement can come with time".

4.1 is still Pre-Alpha. Every new rule is opt-in: a game gets it only when it
is started with that rule's profile, and games already in progress keep their
meaning. Two fixes below apply to every game; they are named as such. Village
runs give the same results as 4.0.

## Batch 3

- **Plain words in the first half hour (`rise-words-1`, opt-in, setup choice
  `wording_profile`).** Refusals give a reason the character could know; times
  read as hours and clock times; engine wording is gone. The wording is the
  developer's, kept for the user's review.
- **Food carried in a pack (`rise-needs-4`, opt-in).** The user's choice of
  16 December 2026 ("Carry food in a pack"): a new action packs up to a day's
  meals from the stores, never the seed, so a member away from the stores can
  eat. The household sheet now shows what the household holds, and says why
  age and job are empty in the first Rise.
- **Households in dated starts through a retinue (`retinue-1`, opt-in).** The
  user's rules of 13 and 16 December 2026: wages match 1415 pay, an evaluation
  with near misses decided by chance, coin, a pass and standing on joining, a
  sheet that shows only what the character sees or is told, and a household
  needs a roof and 30 days' food. The developer's own numbers are marked in
  `data/retinue.json` for the user's review.
- **Readable words beside code values (`view-words-1`).** Household and people
  data carry a `_text` twin for each code field. Views only.
- **Rules recorded for the apps:** one sign-in (email and password with
  forgot-password, plus Google), the Windows app links once and then plays
  offline, and saved games follow the account (the user, 16 December 2026).

## Batch 4

- **The Windows local app plays by the new rules.** New first-Rise games start
  with the plain words, the pack, the prewritten replies and the clock, and the
  screens show the stores and the readable labels. Old saves are unchanged.
- **A saved game can be carried between devices (engine side).** A save packs
  into one checked file and unpacks elsewhere with nothing lost; two copies of
  one game can be told apart; the newest by real date last saved wins and the
  other is kept as a second save, up to 3 (the user, 16 December 2026). The
  apps still have to move the file; that is Emergent's work.
- **"Link this computer" for the Windows app.** Built and switched off. It
  does nothing unless a settings file names an account server, and none exists
  yet.
- **Plans for Emergent** (not in the repositories): the backer claim link and
  the Kickstarter section of the studio site.

## Duchy work as it stands

- **Fix, every game:** a trade in a settlement living in daily summary made
  one hour's goods per working day; it now makes a batch for each hour worked.
- **Fix, every game with a market tax:** the tax is made known before each day.
- **Opt-in, for duchy runs:** carriers buy cloth, leather and ale in towns and
  sell them in villages at 120% (`carrier-7`); bread and ale for families with
  90 days' coin, goods from the cart (`custom-3`) (the user, 16 December 2026).
- **The duchy test now uses bar D**, chosen by the user on 16 December 2026:
  the poor go hungry on under 2% of days. The staged test passes for the first
  15 years; years 16 to 25 are not finished. No duchy rule is a Rise default.

## Checks

- Engine suite: 1,460 tests pass (1 skip) in Fulcrum-Engine and 1,444 pass
  (7 skips) in the joined set, which does not carry the engine's tools.
- Village runs, 80 households, seed 7: 7 deaths in one year, 19 in three years,
  216 in the famine year. Unchanged from 4.0.
- First-half-hour check: PASS, 0 faults (4.0 had 21).
- App contract and side-by-side tests, release verification: pass.
- Local app host tests: 333 pass (7 skips).

## Known limits

- The duchy test has run 15 of its 25 years. In that run the City shrinks and
  the treasuries fall after year 12; the cause is not yet traced.
- "Link this computer": the Windows key-storage code cannot run in the cloud
  and has not been tried on a Windows computer. Keep linking off until it has.
- Nothing here was tried on a Windows computer.
- `Emergent/` (web and phone apps, studio site) is unchanged. Sign-in, the
  phone's Household and People screens, save syncing, the backer link and the
  new setup choices (`wording_profile`, `needs_profile`, `retinue_profile`)
  still need Emergent's side.
- The Windows installer is not part of this release (the user's rule of
  13 December 2026: when it is fully working and signed in with the apps and
  site).
- The developer's wording and numbers kept for the user's review: the plain
  words, the readable labels, the retinue numbers, four build details of the
  pack rule, and the Windows app's choices on linking (no new games while
  unlinked, a re-check every 24 hours, the computer name as the device name).
