# Phase 1: WorldLoom name, engine 3.5.9.9 and its three fixes

phase-1. See `../overview.md` for the product, integrations and the "change what people read, keep what programs read" rule. Source hand-off: `docs/WORLDLOOM_RENAME_HANDOFF.md` section B and `docs/releases/CHANGES_3_5_9_9.md`, `docs/engine/RISE_WORLD_API.md` (in `main`).

Goal: a player sees WorldLoom everywhere, plays on engine 3.5.9.9, sees the correct last provision, and hears Elin and Oren in their own voices.

## Functional requirements
- REQ-90 [always] The system shall be built from the `Emergent` branch (Phase 5 state), with the finished work committed to the `Emergent` branch.
- REQ-91 [always] The system shall show the wordmark "WORLDLOOM" wherever "WORLDWARD" was shown (header, mobile menu, footer, sign-in page).
- REQ-92 [always] The system shall show "WorldLoom" in every player-facing text that said "WorldWard" (titles, About, legal pages, gift pages, Library, Storybook, What's New, release notes labels, concept library, settings, admin pages, toasts).
- REQ-93 [always] The system shall set the browser tab title to contain "WorldLoom".
- REQ-94 [always] The system shall show the edition label as "WorldLoom <edition> · Fulcrum Engine".
- REQ-95 [always] The system shall show the credit line "WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine." where the credit line appears.
- REQ-96 [event] When a player shares a storybook by email, the system shall fill the subject with "Read my WorldLoom story". (no failure mode)
- REQ-97 [always] The system shall send every email (gift, receipt, reminder, chapter, plan-ending) with "WorldLoom" in the sender name and body.
- REQ-98 [always] The system shall show "WorldLoom billing" as the billing headline sent to the payment provider.
- REQ-99 [always] The system shall use "WorldLoom creator" as the default creator name.
- REQ-100 [always] The system shall title creator statements (CSV and PDF) with "WorldLoom".
- REQ-101 [event] When a creator downloads a statement, the system shall name the file `worldloom-creator-statement-<period>.<ext>`.
- REQ-102 [unwanted] If a statement download fails, then the system shall show the existing error toast.
- REQ-103 [always] The system shall report "WorldLoom" as the app name on the API title and the status endpoint (interpreted: after checking nothing in the app reads that value).
- REQ-104 [always] The system shall use the WorldLoom icon (from `tools/windows_installer/worldloom-icon.svg` in `main`) as the browser tab icon.
- REQ-105 [always] The system shall show the WorldLoom icon as the logo on the sign-in page.
- REQ-106 [always] The system shall keep program-read names unchanged (folders, files, `/api/ww/*` routes, collections, ids, env vars, test ids, dated release notes).
- REQ-107 [always] The system shall run engine edition 3.5.9.9 (joined main 6d946c0), shown in the edition label.
- REQ-108 [always] The system shall fetch engine updates from `KingSav3ge/WorldLoom` in the refresh and vendor scripts.
- REQ-109 [unwanted] If the engine refresh fails, then the system shall keep running the last working engine.
- REQ-110 [always] The system shall load campaigns saved under the earlier engine after the refresh.
- REQ-111 [state] While a Rise game has provisions recorded, the system shall show the engine's newest provision as "Last provision" in the Play side panel.
- REQ-112 [event] When a Rise receipt carries `lines` with speaker Elin, the system shall read that line aloud in Elin's cast voice.
- REQ-113 [event] When a Rise receipt carries `lines` with speaker Oren, the system shall read that line aloud in Oren's cast voice.
- REQ-114 [event] When a Rise receipt line has kind narration, the system shall read it in the narrator voice.
- REQ-115 [unwanted] If a receipt has no `lines` field, then the system shall read the whole receipt text in the narrator voice.
- REQ-116 [unwanted] If a voice line fails to play, then the system shall keep its text on screen and continue with the next line.
- REQ-117 [always] The system shall show receipt wording exactly as the engine wrote it (no change to text).
- REQ-118 [always] The system shall include the engine's household sheet (`fulcrum-household-1`) in the campaign data returned by the app's API (interpreted: data pass-through only, no new screen).
- REQ-119 [always] The system shall keep openapi spec available at `/api/openapi.json`.

## Quality requirements
```
Q-30  Tag: Rename.Completeness
      Scale: count of visible "WorldWard"/"WORLDWARD" strings on any page, email or download (excluding dated release notes)
      Meter: grep of frontend/src, backend emails/payments/commerce + browser walk of all pages
      Must: 0
      Plan: 0
Q-31  Tag: Rename.Safety
      Scale: count of renamed program-read identifiers (routes, collections, folders, env vars, test ids)
      Meter: git diff review
      Must: 0
      Plan: 0
Q-32  Tag: Engine.SaveCompatibility (lost my stuff)
      Scale: % of campaigns created before the refresh that still open and continue
      Meter: create Rise + 1415 games on the old engine, refresh, reopen and take one action
      Must: 100%
      Plan: 100%
Q-33  Tag: Engine.Regression
      Scale: sustained-play journey assertions passing on 3.5.9.9
      Meter: backend/sustained_play.py, 1 run
      Must: 7/7
      Plan: 7/7
Q-34  Tag: Voice.Attribution (trust)
      Scale: % of Elin/Oren receipt lines read in the right cast voice
      Meter: TTS responses `voice` / `role` for a Rise game with Elin relief and an Oren deal
      Must: 100%
      Plan: 100%
Q-35  Tag: Icon.Look (cosmetic)
      Scale: icon is crisp (SVG or ≥ 64 px PNG), not stretched, readable on dark and light tab bars
      Meter: human + screenshot
      Must: undistorted at 16, 32 px tab and sign-in size
      Plan: same
Q-36  Tag: Backend.Regression
      Scale: existing backend test suite pass count
      Meter: pytest backend/tests + e1_tests
      Must: no new failures vs Phase 5
      Plan: all pass
```
