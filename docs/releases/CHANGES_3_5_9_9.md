# WorldLoom 3.5.9.9 Pre-Alpha: the WorldLoom name, new repository addresses, and engine fixes for the web app

This release joins the work finished on 11 December 2026. No game rule changed,
and village runs give the same results as 3.5.9.8. The user approved the join on
11 December 2026 (Saint John time).

## The WorldLoom name

- The product is now **WorldLoom** (the user's choice, 11 December 2026). The
  engine is still the Fulcrum Engine. The decision is recorded in
  `docs/BRAND_DIRECTION.md` and `docs/BRAND_ARCHITECTURE.md`.
- What a person reads says WorldLoom: documents, the installer's wizard, Start
  menu and desktop shortcuts (old ones are removed on upgrade), and the download
  names `WorldLoom-<edition>-Setup.exe` and `WorldLoom-<edition>-Windows.zip`.
- What a program reads is unchanged: folder and file names (`WorldWard/`,
  `Start-WorldWard.cmd`, `WorldWard.exe`), the Windows install folder, saves and
  ids. Release notes written before 11 December keep the old name.
- The Windows installer uses the new WorldLoom icon (a gold star over an arched
  loom, from the user's drawing).
- The local app's own screens still say WorldWard; that text belongs to the
  app's owner. `docs/WORLDLOOM_RENAME_HANDOFF.md` lists what is left for
  Emergent and Codex.

## Repository addresses

The user renamed the GitHub repositories on 11 December 2026: `WorldLoom`,
`WorldLoom-Catalog` and `WorldLoom-APP-WEB`. `Fulcrum-Engine` keeps its name.
Documents, `COMPONENTS.json` and the app's Catalog submodule address now point
at the new names. Old addresses still redirect. Dated release notes and
commit-pinned provenance keep the addresses they were written with.

## Engine fixes for the web app (Emergent's three asks)

- **Last provision:** a household's latest provision is now chosen by time, so
  the view shows the newest one.
- **Who is speaking:** new Rise receipts carry `lines`, each with its speaker
  (Elin or Oren) and kind (reported or narration). The wording is unchanged.
- **Household sheet (`fulcrum-household-1`):** one data set for the household
  screen, for both Rise games. The first Rise has no health, skills or animals
  rules, so those sections say `available: false`.
- The local host (`WorldWard/rise_campaigns.py`) passes the latest provision and
  the household sheet through in its view (a three-line change).
- Interface: `docs/engine/RISE_WORLD_API.md`.

## Not in this release

- The duchy stabilising work still in progress. The 25-year duchy release bar B
  is still not passed; nothing here changes it.
- The sealed-files Windows installer (`project-thread-5wfodd`, 11 December).

## Checks

- Engine: suite 1,206 tests OK (1 skip) in Fulcrum-Engine and OK (4 skips) in
  the joined set; release
  verification; village runs over 1 year, 3 years and a famine year give 7, 19
  and 216 deaths in 80 households (seed 7), the same as 3.5.9.8.
- App: unit suite 291 tests OK (7 skips) against this engine and catalogue.
- Catalog: data unchanged; verification passed.
- Not tested: the installer wizard and icon on real Windows (needs a build on
  the user's computer). The 25-year duchy run was not repeated.
