# WorldLoom 4.0 Pre-Alpha (written 4.0.0 in `VERSION.json`): the first two batches of audit fixes, the WorldLoom name in the Windows app, and the duchy stabilising work

This release joins the work finished by 15 December 2026. The user asked for it
on 15 December 2026 ("Push the first 2 batches and the naming work for 4.0",
then "The duchy work can be finished first and included").

4.0 is still Pre-Alpha. The user set the numbering on 13 December 2026: Alpha
starts at 5.x, and 4.x is the Pre-Alpha line that leads up to it. Each batch of
audit fixes is the next 4.x; a quick fix to a batch is 4.x.x.

Nothing here changes a game already in progress or a first Rise started the old
way. Every new rule is opt-in: a game gets it only when it is started with that
rule's profile. Village runs give the same results as 3.5.9.10.

## Batch 1

- **Standing between people (`rise-standing-1`).** The rule the user adopted on
  13 December 2026: each person the character knows has a standing from -100 to
  100, shown only. It fills the `relationship` part of the people data.
- **Clock times on agreements made in talk.** The grant and Oren's move
  agreement now carry their clock time like other conversation records.
- **A written promise to the apps.** `docs/engine/APP_CONTRACT.md` lists what
  the engine promises the apps, and a test fails if a promised shape changes.
- **Places, scene titles and tabs (`fulcrum-places-1`).** A places list for
  the Places tab, readable scene titles, and the tab rule the user gave on
  13 December 2026 ("A + C + important (+70) relationships"): Personal also
  shows records of anyone whose standing is 70 or more. Place names are the
  developer's wording, kept for the user's review.
- **Settlements run side by side.** The duchy tool can run settlements on
  several processor cores with identical results. A duchy year fell from about
  480 seconds to about 214 on four cores. The target of under one minute is not
  reached; the City holds a third of the people and cannot be split. Not yet
  tried on Windows.
- **Travel for movers (`region-settle-7`, opt-in).** The user's rule of
  13 December 2026: people who move a long way are placed at the new home, pay
  travel supplies, cannot act and have their survival needs frozen for the
  journey time. Households travel at 2 km an hour and a young adult alone at
  4 km an hour (the user's card picks). Founding parties are not covered yet.
- **Rules recorded, not built:** households in dated starts through a retinue
  (the user, 13 December 2026), in `docs/engine/LIVING_WORLD_DESIGN.md`.

## Batch 2

- **First-half-hour check.** A tool plays the opening half hour of the first
  Rise and lists what a new player would trip over. It currently FAILS with 21
  faults; these are the fix list for batch 3 (see "Known limits").
- **Why did that happen? (`fulcrum-reasons-1`).** Results now carry the reason.
  Chance is told in words only, as the user chose on 14 December 2026.
- **Clock in dated starts (`clock-2`, opt-in).** Speech at 2 seconds a word as
  in Rise; actions in three sizes, minor 2, standard 4 and major 6 seconds;
  travel and work keep their real length; the day opens at 06:00 (the user's
  choices, 14 and 15 December 2026).
- **Prewritten replies from Elin and Oren (`rise-replies-2`, opt-in).** The
  user's rule of 15 December 2026 ("For now, the prewritten responses will
  speak for Oren and Elin", then "A + B + C"): a heard-you line, a line on the
  first of six topics, and one pointer to what the player can do. Words only;
  they decide nothing and take no time. The wording of the lines is the
  developer's, kept for the user's review.

## The WorldLoom name and the typed-command screen (Windows local app)

- The local app's screens now say WorldLoom.
- A new screen, `/living-rise`, lets a player type what they attempt in the
  living-duchy Rise and see what the engine decided.
- The host passes on the places, scene titles, tab rule and reasons.

## Duchy stabilising work (all opt-in, for duchy test runs only)

None of these is a default for Rise.

- Landless City families take up trades, hired field work, guard and clerk
  posts (`land-3`; the user, 13 December 2026).
- Town due and market tax, with tax by class to pay for relief
  (`region-settle-8` and `region-settle-10`; the user, 13 and 14 December 2026).
- Settlements start with a year in hand (`start-1`; the user, 13 December 2026).
- Begging, giving and soup kitchens (`poor-1`; the user, 13 December 2026).
- Cloth and leather wear out and town families buy bread and ale
  (`custom-1`; the user, 15 December 2026).
- The miller's toll of 1 part in 16 and ale at 0.6 farthings a litre
  (`custom-2`; the user, 15 December 2026).
- The duchy test now runs in stages of 5, 15, 20 and 25 years
  (the user, 13 December 2026).

## Checks

- Engine suite: 1,388 tests pass (1 skip) in Fulcrum-Engine and 1,372 pass
  (5 skips) in the joined set, which does not carry the engine's tools.
- Village runs, 80 households, seed 7: 7 deaths in one year, 19 in three years,
  216 in the famine year. Unchanged from 3.5.9.10.
- App contract test, side-by-side test, release verification: pass.
- Local app host tests: 306 pass (7 skips).

## Known limits

- **The duchy still fails the 25-year health bar.** In stage 1 (years 1 to 5,
  run before `custom-2`) the poor were short of food on 15.9% of days in year 5
  against a bar of 12%, driven by the City (40.6%); 4 hunger deaths; coin
  steady. Stage 1 is being rerun with `custom-2`. The bar is a health check,
  not a block on releases (the user, 13 December 2026).
- **The first-half-hour check fails with 21 faults**: refusals that give only a
  general message, bare seconds and engine wording in results, the founder
  going hungry at the commons while the camp holds grain, relief grain arriving
  at the camp at once, no stores section in the household sheet, and empty age
  and job fields. Batch 3 takes these.
- A duchy year takes about 214 to 270 seconds on four cores, not under a minute.
- The web and phone apps in `Emergent/` are unchanged in this release. They do
  not yet send `clock_profile` or `reply_profile`, or show places, reasons and
  standing. Work orders for Emergent are prepared separately.
- The Windows installer is not part of this release. The user's rule
  (13 December 2026): it goes out when it is fully working and signed in
  together with the apps and the website.
- The developer's own numbers and wording, flagged in the design documents for
  the user's review: place names, reply lines, which action is which size
  (approved by the user 14 December 2026), and the amounts in `land-3`,
  `custom-1` and `poor-1`.
