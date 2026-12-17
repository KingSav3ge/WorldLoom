# Hand-offs for Emergent

Everything Emergent has been asked to build for WorldLoom, in one place.
Written 17 December 2026, against WorldLoom 4.2.0.

Studio spelling is **T!DEMarch**. The game is **WorldLoom**. The shared
sign-in is named **SignT!de**.

## Before anything else

1. Bring the engine copy inside `Emergent/` up to the released 4.2.0 engine
   (`FulcrumEngine/` on `main` of this repository). Every work order below
   expects it. The engine's promises to the apps are in
   `FulcrumEngine/docs/engine/APP_CONTRACT.md`.
2. The engine alone decides outcomes. The apps send choices, show what the
   engine returns, and never decide a result themselves.
3. No secrets in the repository. API keys and passwords live only in the
   server's environment.

## What to do, in order

| # | Folder | Start with | What it is |
|---|--------|-----------|------------|
| 1 | `studio-spelling/` | `TIDEMARCH_SPELLING_HANDOFF.md` | Change the studio name to T!DEMarch everywhere it is shown. |
| 2 | `batch-1/` | `EMERGENT_WORK_ORDER_BATCH_1.md` | Clock in the first Rise, Places list, readable scene titles, Timeline / Personal / People tabs. Note: `EMERGENT_NOTE_PLACES_SCENES_TABS.md`. |
| 3 | `batch-2/` | `EMERGENT_WORK_ORDER_BATCH_2.md` | "Why did that happen?" reasons, prewritten replies from Elin and Oren, clock in dated starts. Three notes beside it. |
| 4 | `batch-3/` | `EMERGENT_WORK_ORDER_BATCH_3.md` | Plain words, stores and pack on the household sheet, Household and People screens on the phone. `ONE_SIGN_IN_PLAN.md` is the plan for one account across web, phone, Windows and the studio site. |
| 5 | `batch-4/` | `EMERGENT_WORK_ORDER_BATCH_4_BACKERS.md` | Kickstarter backer claim link (plan: `BACKER_CLAIM_LINK_PLAN.md`), saved games that follow the account, "Link this computer". Needs the sign-in from row 4. |
| 6 | `claude-key/` | `EMERGENT_WORK_ORDER_CLAUDE_KEY.md` | Connecting the Claude API key on the server (key in the environment only). |
| 7 | `batch-5/` | `EMERGENT_WORK_ORDER_BATCH_5_AI_TURNS.md`, then `EMERGENT_WORK_ORDER_BATCH_5_GUEST.md` | Warnings as AI turns run low and playing on without them; trying the game before signing up (plan: `TRY_BEFORE_YOU_SIGN_UP_PLAN.md`). Needs rows 4 and 6. |
| 8 | `batch-6/` | `EMERGENT_WORK_ORDER_BATCH_6_DEVLOG_PRESS.md` | Devlog and press page on the studio site (plan: `DEVLOG_AND_PRESS_PLAN.md`). `devlog/` holds three draft posts; Ian approves each before it is published. `press-kit/` holds the fact sheet, logos and icons. |

Rows 1, 2, 3 and 8 do not depend on the sign-in and can be done at any time.

## If something is unclear

Each work order says what is settled by Ian and what is still open. Where a
rule is not settled, do not choose one: ask Ian.
