# WorldWard 3.5.9.8 Pre-Alpha: everyday play, the duchy's stabilising rules, and a Windows installer

This release joins all finished engine work since 3.5.9.7, the Windows installer,
and the edition in all four repositories. The app and the Catalog change only
their edition (and the app's component pins).

**Not passed: the 25-year duchy release bar.** The duchy still wears down late in
a 25-year run (hungry hamlets, dwindling herds, empty treasuries), so it does not
meet release bar B, which the user chose on 8 December 2026. The user asked to
release anyway on 11 December 2026. The fixes wait for the user's rule decisions.
The newest rules (livestock-2 and livestock-3, land-1, plots-3) are opt-in and
are off unless a game chooses them.

## Rise: everyday play (`rise-world-2`, provisional; new games use it)

- **Everyday free text (`freetext-2`):** the founder can gather (firewood,
  timber, wattle, thatch, earth, stone, foraging), fetch water, build, sow, tend,
  harvest, work the fields, cook, eat, buy, sell and rest. Each is an attempt
  played by the engine, for an hour at a time unless the player says how long
  ("for 3 hours", "until noon", "until it is done").
- **Adopted (3 December 2026):** one hour at a time (E1); households store the
  water they fetch (`water-1`, E2); "I eat" means the next mealtime (E3); the
  carrier stays from 10 AM to 4 PM on its visit day (E4).
- **The carrier** now really calls at the player's place, so the household can
  buy and sell with it.
- **Saves are about ten times smaller** (about 2.4 MB instead of 26 MB) and load
  in a fraction of a second. Older saves load to the same game.
- Saves and logs made under 3.5.9.6 keep `rise-world-1` and replay unchanged.

## The duchy over many years

- **Carriers (`carrier-3` to `carrier-6`):** famine fixes from the first
  25-year run; trade abroad nearly balanced; a 5% carrier toll; oxen and horses
  sold by carriers, carts need a team, quicker calls where there is a stable.
- **Settlements (`region-settle-5` and `region-settle-6`):** people who move
  stay 2 years; a place takes newcomers only while last year's arrivals are under
  10% of its people; relief work (the treasury hires an adult from a hungry
  household); a 1-farthing monthly household due everywhere; the largest
  settlement pays relief for the smaller ones. New Rise games use
  `region-settle-6` and `carrier-5` (the user's choices, 8 and 10 December 2026).
- **Founded hamlets** get real place names instead of "New City".
- **Opt-in, off by default:** `livestock-2` (oxen from bull calves, an ox team
  halves ploughing, shelter and barn hay), `livestock-3` (herd caps by wealth
  class and by what the land can feed), `land-1` (holdings by class, three
  fields, one grain harvest a year) and `plots-3`. Many of their numbers are
  Claude's, for the user's review.
- **Release bar tool:** `data/release_bar.json` (bar B chosen) and, in the
  Fulcrum-Engine repository, `tools/duchy_bar.py` to check a duchy run.

## Windows installer

`tools/package_windows_installer.py` builds `WorldWard-<edition>-Setup.exe`
(NSIS 3): a per-user install with no admin prompt, its own game window
(`WorldWard.exe`), and saves kept on uninstall. It is unsigned, so Windows
SmartScreen warns. Built and tested on the user's computer for 3.5.9.7.

## For Emergent

- Interface: `docs/engine/RISE_WORLD_API.md`. New since 3.5.9.7: the
  `rise-world-2` profile (the default for new games), the `act` result statuses
  (`clarify`, `confirm`, `rejected`, or played with `attempts`), the everyday
  verbs and their facts, and `carrier_context(game)`.
- The engine decides every outcome; the app sends commands and shows the views.

## Checks

- Engine: suite 1,198 tests OK; release verification; village runs over 1 year,
  3 years and a famine year give the same results as 3.5.9.7 (13, 39 and 322
  deaths in 80 households). One test was fixed so that it skips a tool the joined
  repository does not carry.
- App: unit suite OK (7 skips), 168 interface checks, response checks.
- Catalog: verification passed.
- Tools tests pass. The 25-year duchy run was not repeated for this release.
