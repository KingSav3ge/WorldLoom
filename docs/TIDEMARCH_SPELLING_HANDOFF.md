# Studio spelling T!DEMarch: hand-off for Emergent and Codex

16 December 2026. The user has chosen **T!DEMarch** as the way the studio's name
is written, replacing the all-capitals **T!DEMARCH**. The full name is
**T!DEMarch Studios**. The shared sign-in is named **SignT!de**. The decision is
recorded in `docs/BRAND_DIRECTION.md`.

This is a change of the spelling people see, and nothing else. No game rule changes.

## The one rule for everyone

Change the spelling where a person reads it. Leave it where a program reads it.
This is the same rule as the WorldLoom rename (`docs/WORLDLOOM_RENAME_HANDOFF.md`).

- **Change:** headings, credit lines, footers, page titles, email sender names,
  receipts and statements, legal pages, licences, READMEs, image alt text.
- **Leave alone:** file and folder names (`tidemarch-logo.webp`,
  `TIDEMARCH-Studios-logo.webp`, `C:\T!DEMARCH STUDIOS`), web addresses
  (`worldloom.tidemarch.com`, the `job_loom-tidemarch` asset links), ids, save
  data, and release notes written before 16 December 2026.
- **Capitals:** several places set text in capitals with a style rule
  (`uppercase`, `textTransform: "uppercase"`). That rule turns T!DEMarch back
  into T!DEMARCH on screen. Where the studio name sits inside such a line, take
  the rule off that line and type the other words in capitals by hand, for
  example `T!DEMarch STUDIOS PRESENTS`. The name itself always keeps its own mix:
  capital T, !, capital D, E, M, then small a, r, c, h.
- Credit line: “WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine.”

## Already done (Claude, engine and joined repository)

- Fulcrum-Engine: licence, READMEs, development notes, third-party notices, brand
  note and needs list.
- Joined repository: licence, README, third-party notices, brand documents, the
  5.0 target, licensing note, draft terms of use and privacy policy, the Windows
  installer (publisher name and copyright line that Windows shows), and the
  claude.ai artifact edition's start-up line.
- The studio logo badge has no lettering, so it needs no change. The paired image
  of the studio and WorldLoom logos has been relettered:
  `TIDEMarch-and-WorldLoom.jpg` in the project's `studio-icon` folder.

## For Emergent

### A. The local app (repository WorldLoom-APP-WEB, folder `WorldWard/`)

| Where | What to change |
|---|---|
| `static/preview.js` | The landing screen line `T!DEMARCH STUDIOS PRESENTS` becomes `T!DEMarch STUDIOS PRESENTS`; check the `eyebrow` style does not force capitals |
| `tests/test_gameplay_ui.js` (the "landing uses the selected studio and engine credits" test) | It expects the old words; give it the new ones |
| `README.md` | The studio name in prose |
| `LICENSE` at the top of the repository | Studio name, four places, to match the engine and joined licence |

After editing, refresh the app's pins (`tools/refresh_component_releases.py --component app`).

### B. The web and phone apps (branch `Emergent` of the joined repository)

| Where | What to change |
|---|---|
| `frontend/src/components/LegalLinks.jsx` | The footer credit line |
| `frontend/src/pages/About.jsx` | The fallback owner line "Ian Brent Cameron, trading as ..." |
| `backend/server.py` | The `owner` value shown on the About page |
| `backend/commerce.py` | The heading on creator statements, "T!DEMARCH Studios · WorldLoom" |
| `backend/tests/test_creator_statement_worldloom.py` | It expects the old heading; give it the new one |
| `mobile/app/sign-in.tsx`, `mobile/app/(tabs)/account.tsx` | "T!DEMARCH Studios · Fulcrum Engine" and "Fulcrum Engine · T!DEMARCH Studios"; check the `Label` style does not force capitals |
| `worldward/WorldWard/static/preview.js` | Comes with the next refresh from the local app; do not edit the vendored copy by hand |
| `LICENSE`, `THIRD_PARTY_NOTICES.md`, `memory/`, `plan/`, `mobile/notes/` | The studio name in prose (including REQ-95 and the F-46 logo notes) |
| Email and receipt footers, logo alt text | "T!DEMarch Studios" |
| Outside the code | Payment provider business name and statement descriptor, sign-in provider consent screens, email sender name, store listings, hosting dashboard display names |

### C. The studio site (`studio-site/` on the `Emergent` branch)

| Where | What to change |
|---|---|
| `frontend/public/index.html` | Page title and description |
| `frontend/src/components/Footer.jsx` | The giant background word (it has `uppercase`: take it off), the logo alt text, the copyright line |
| `frontend/src/components/Navbar.jsx` | Logo alt text, and the wordmark if one is shown |
| `frontend/src/components/Hero.jsx` | `T!DEMARCH STUDIOS — SOFTWARE / GAME STUDIO` (the line has `uppercase`: take it off and keep the other words in capitals) |
| `frontend/src/components/Marquee.jsx` | `T!DEMARCH STUDIOS` |
| `frontend/src/components/Manifesto.jsx` | Prose and image alt text |
| `backend/emailer.py` | `EMAIL_FROM_NAME` |
| `backend/server.py` | The email heading `T!DEMARCH STUDIOS` and the "T!DEMARCH Studios API" message |
| `design_guidelines.json`, `memory/` | The studio name in prose |

Leave alone: `/tidemarch-logo.webp`, `WORLDLOOM_SITE_URL`, and the asset links.

## For Codex (repository WorldLoom-Catalog)

Only two prose lines carried the name in the copy checked here (catalogue as
joined for 4.0); search the repository for `T!DEMARCH` in case there are more.

| Where | What to change |
|---|---|
| `content/arise_2026_12_01/README.md` | The studio name in the credit sentence |
| `content/short_stories/SS-06-the-initiation-v1/README.md` | The studio name in the credit sentence |
| `LICENSE` at the top of the repository | Studio name, to match the engine and joined licence |

Leave alone anything with a recorded checksum (`evaluation/`, source records,
provenance files) and dated research notes. After editing, refresh the
catalogue's pins.

## Not done, needs the user's decision

- **The registered or trading name.** The licence and legal drafts now read
  "trading as T!DEMarch Studios". If a business name or trademark filing uses a
  particular spelling, the legal pages should match that filing.
- **Folders on the user's computer** named `T!DEMARCH STUDIOS` keep their names.
