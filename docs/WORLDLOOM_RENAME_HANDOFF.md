# WorldLoom rename: hand-off for Emergent and Codex

11 December 2026. The user has chosen **WorldLoom** as the player-facing product
name, replacing WorldWard. The engine stays **Fulcrum Engine** and the studio
stays **T!DEMarch Studios** (spelled T!DEMARCH until 16 December 2026; see
`docs/TIDEMARCH_SPELLING_HANDOFF.md`). The decision is recorded in `docs/BRAND_DIRECTION.md`.

This is a change of the name people see, and nothing else. No game rule changes.

## The one rule for everyone

Change the name where a person reads it. Leave it where a program reads it.

- **Change:** page titles, headings, logos and wordmarks (`WORLDWARD` becomes
  `WORLDLOOM`), buttons, messages, emails, receipts, store and billing names,
  legal pages, READMEs and the product name in documents.
- **Leave alone:** folder and file names (`WorldWard/`,
  `Start-WorldWard.cmd`, `worldward.py`), save data, database names, record ids,
  web addresses and API paths, environment variable names, test ids, and release
  notes written before 11 December 2026. Changing these can break saves, pins
  and the links between the repositories. If one of them really must change,
  ask the user first.
- Credit line: “WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine.”

## Already done (Claude, engine and joined repository)

- Fulcrum-Engine: READMEs, licence, brand note, needs list, and the messages the
  Windows host launcher prints ("WorldLoom is running at ...").
- Joined repository: README, licence, development and engineering rules, third
  party notices, draft terms of use and privacy policy, brand documents, the 5.0
  target, the Windows installer (wizard text, Start menu and desktop shortcuts,
  window title, start-up screen, error messages, the name in Windows' list of
  installed apps, and the download name `WorldLoom-<edition>-Setup.exe`), and the
  claude.ai artifact edition's title and messages.
- The icon: the user's WorldLoom icon (gold star over an arched loom) replaces the
  placeholder in the Windows installer, shortcuts and game window. The source
  drawing is `tools/windows_installer/worldloom-icon.svg`, for anyone who needs
  it for a browser tab icon or a store listing.
- The joined smoke check now accepts a page that says WorldLoom, so the app's
  title can change without failing the release check.

## For Emergent

### A. The local app (repository WorldLoom-APP-WEB, folder `WorldWard/`)

| Where | What to change |
|---|---|
| `static/index.html` | Browser tab title "WorldWard · Your story" and the brand link in the header |
| `static/app.js` | The edition label ("WorldWard 3.5.9.8 ..."), and the notices "WorldWard is running again." and "WorldWard has stopped. Start it again with Start-WorldWard.cmd ..." (keep the file name in that sentence) |
| `static/preview.js` | The landing screen: the big `WORLDWARD` title, the wordmark link, "EXPLORE WORLDWARD" and the credit line |
| `server.py` | The printed message "No WorldWard page for a while; stopping the host." and the `--exit-when-idle` help text |
| `README.md`, `OPERATOR_SETUP.md`, `PROCESS_BRIDGE.md`, `responses/README.md` | The product name in prose |
| `LICENSE` at the top of the repository | Product name, to match the engine and joined licence (the joined repository does not carry this file, so it was not checked here) |
| `tests/test_gameplay_ui.js`, `test_launcher.py`, `test_host.py`, `test_host_lifecycle.py` and others | Any test that expects the old displayed words needs the new words |

After editing, refresh the app's pins (`tools/refresh_component_releases.py --component app`).

### B. The web app (branch `Emergent` of the joined repository)

| Where | What to change |
|---|---|
| `frontend/index.html` | Browser tab title |
| `frontend/src/components/AppShell.jsx`, `LegalLinks.jsx`, `pages/AuthPage.jsx` | The `WORLDWARD` wordmark in the header, menu, footer and sign-in page; "what WorldWard does"; the edition label |
| `pages/About.jsx`, `LegalPlaceholder.jsx`, `GiftClaim.jsx`, `Library.jsx`, `Storybook.jsx` | Ownership line, "Back to ...", "New to WorldWard?", edition label, "Recorded by the Fulcrum Engine · WorldWard" |
| `components/ShareDialog.jsx` | Share email subject and body ("Read my WorldWard story") |
| `components/WhatsNew.jsx`, `ReleaseNotesArchive.jsx`, `ConceptLibrary.jsx` | "Official WorldWard notes", "Coming to WorldWard" |
| `backend/server.py` | The app title and the `"app": "WorldWard"` value shown on the status page (check nothing reads that value before changing it) |
| `backend/payments.py` | The billing headline "WorldWard billing" and the default name "WorldWard creator" shown by the payment provider |
| `backend/commerce.py` | The heading on creator statements. The download file name `worldward-creator-statement-...` is seen by creators: changing it is optional and must be changed in `CreatorStatements.jsx` at the same time |
| `README.md`, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `memory/`, `plan/` | The product name in prose |
| Outside the code | The app's display name and web address in the hosting dashboard, the payment provider's business name and statement descriptor, sign-in provider consent screens, email sender name, and any store listing |

Leave alone: the `worldward/` vendored folder and `VENDOR.json`, `backend/worldward.py`
and its routes, `scripts/*worldward*`, database and collection names, and test ids.

## For Codex (repository WorldLoom-Catalog)

The catalogue's player-facing data (`data/`, `responses/`) does not use the name,
so no campaign title or listing changes. What remains is prose:

| Where | What to change |
|---|---|
| `README` files under `content/` (for example `arise_2026_12_01`, `short_stories/SS-17`, `SS-06`, `curated/CC-06`) | The product name in prose |
| `design/campaign_drafts/scp_foundation_v1/` (`README.md`, `ATTRIBUTION.md`, `character-creation.md`, `source-guide.md`) | "WorldWard Catalog" in the credit wording becomes "WorldLoom Catalog". This is a public attribution line under a share-alike licence, so keep the rest of the credit exactly as it is |
| `design/rise/SETTLEMENT_EXPANSION_REQUIREMENT.md` | The product name in prose |
| `LICENSE` at the top of the repository | Product name, to match the engine and joined licence (the joined repository does not carry this file, so it was not checked here) |

Leave alone: every `evaluation/` file (`cases.json`, `expectations.json`,
`manifest.json`), `research/**/sources*.json`, `PROVENANCE_V2.json`,
`source_manifest.json`, `design/rise/proposed_reed_expansion_v*.json` and the
`.py` checkers. They mention the name inside repository links, source records
or checked fixtures, and changing them would break their recorded checksums.
Dated research notes (`prior_v1/`, `CHANGES-v2.md`, `CONTINUATION_V2.md`) are
records and stay as written. After editing, refresh the catalogue's pins.

## Repositories renamed on 11 December 2026

The user renamed the GitHub repositories: `WorldWard` is now `WorldLoom`,
`WorldWard-Catalog` is now `WorldLoom-Catalog`, and `WORLDWARD-APP-WEB` is now
`WorldLoom-APP-WEB`. `Fulcrum-Engine` keeps its name. Old addresses redirect.
In each checkout run `git remote set-url origin
https://github.com/KingSav3ge/<new-name>.git`; in the app repository also run
`git submodule sync` once its `.gitmodules` names `WorldLoom-Catalog`. Scripts
that name `KingSav3ge/WorldWard` (for example `Emergent/scripts/refresh_worldward.sh`
and `vendor_fulcrum.py`) should name `KingSav3ge/WorldLoom`. Local folder names
need not change.

## Not done, needs the user's decision

- **Renaming folders and files** such as `WorldWard/`, `Start-WorldWard.cmd` and
  `WorldWard.exe`, and the Windows install folder. Saves live inside these
  folders, so a rename needs a tested move of existing saves.
