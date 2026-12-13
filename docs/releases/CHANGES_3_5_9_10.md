# WorldLoom 3.5.9.10 Pre-Alpha: Emergent's web app, phone app and studio site, people data and a 24-hour clock from the engine

This release joins the work finished by 13 December 2026. The only new rules are
the clock's, which the user chose on 13 December 2026 and which apply only to
games started with the clock. Village runs give the same results as 3.5.9.9. The
user chose the contents on 13 December 2026 ("All but the installer") and then
asked for the clock to be added before release.

## Emergent's work, brought into `Emergent/`

`Emergent/` is a copy of the `Emergent` branch as it stood on 13 December 2026
(commit 1d4dc5a). It was last refreshed on 9 December.

- **Web app:** everything Emergent built since 9 December, including the
  WorldLoom name and icon, the Household and People tabs, the household tour,
  and the admin notice for engine updates.
- **Phone app (`Emergent/mobile/`):** a new phone app. It talks only to the web
  app's server and decides no outcomes. Its requests to the engine are in
  `Emergent/plan/MOBILE_ENGINE_REQUESTS.md`.
- **Studio site (`Emergent/studio-site/`):** the T!DEMARCH Studios landing page
  with a waitlist. It is a separate project with its own server and pages.
- As before, the generated engine copy, test reports and screenshots are left
  out of `Emergent/`.

## People data from the engine (`fulcrum-people-1`)

- A new view lists who a character knows, built only from the records that
  character has received: name, role, whether they are here, how and when they
  first met, what is known, what was said, and obligations (the same debts as
  the household ledger). It covers the first Rise and the dated starts.
- Relationship is empty and marked `available: false` until the user chooses a
  relationship rule.
- New first Rise receipt lines label deeds apart from words. The wording is
  unchanged, and old receipts keep their old labels. Which sentence counts as a
  deed is the developer's labelling, kept for the user's review.
- The local host passes the data through as `view.people` (a five-line change
  in `WorldWard/gameplay_views.py`). `view.settlement.people` is unchanged.
- Interface: `docs/engine/RISE_WORLD_API.md`, "People view".

## The 24-hour clock (`fulcrum-clock-1`, profile `clock-1`)

- One clock for the whole engine gives the day, hour, minute and second, and
  the part of the day (morning, afternoon, evening, night).
- The user's choices of 13 December 2026: the first Rise opens at 06:00, the
  day has four parts, and talk is counted by the second at 2 seconds a word
  (5 words take 10 seconds, 45 words take 1 minute 30).
- While people talk the world carries on, so the game's clock is later after a
  conversation than before it.
- Conversations, receipts, debts, the household sheet and the people data
  carry the time.
- **What the app must do:** send `"clock_profile": "clock-1"` in the setup
  choices when a first Rise game is created (beside `needs_profile`), and show
  the time. Without it a new first Rise game has no time of day.
- Old games keep their meaning. The living duchy always counted from midnight,
  so it has the clock at once. An existing first Rise save cannot gain a clock,
  because the hour it began at was never recorded.
- Only the speaker's own words are timed. That is the developer's reading,
  kept for the user's review.
- Interface: `docs/engine/RISE_WORLD_API.md`, "The 24-hour clock". Rules:
  `docs/engine/LIVING_WORLD_DESIGN.md`, "The 24-hour clock".

## Not in this release

- The sealed-files Windows installer (`project-thread-5wfodd`), by the user's
  choice on 13 December 2026.
- The duchy stabilising work still in progress. The 25-year duchy release bar B
  is still not passed; nothing here changes it.
- A people view for the living-duchy Rise.
- A clock for the dated starts (1415 and the others). Time in the living duchy
  still moves an hour at a time.

## Checks

- Engine: suite 1,230 tests OK (1 skip) in Fulcrum-Engine and OK (4 skips) in
  the joined set; release
  verification; village runs over 1 year, 3 years and a famine year give 7, 19
  and 216 deaths in 80 households (seed 7), the same as 3.5.9.9.
- App: unit suite 291 tests OK (7 skips) against this engine and catalogue.
- Catalog: data unchanged; verification passed.
- Emergent branch: no secrets committed; embedded game copy identical to
  3.5.9.9; billing rule tests 12 OK; sustained-play journey (3 days of Rise and
  20 turns of 1415) 80 steps, no dead ends, stock conserved; the web app and
  studio site front ends build.
- Not tested: Emergent's full server test suite (it needs Emergent's live
  services), the phone app on a phone, and the 25-year duchy run.
