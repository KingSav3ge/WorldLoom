# Requirements: WorldWard (web app, Emergent)

Source of truth for prior work: `Emergent/memory/PRD.md`, `Emergent/plan/WORLDWARD_ALPHA_WORK_ORDER.md`, `/app/AGENTS.md`.

## Core Value
A story-driven historical simulation where every gameplay outcome comes from the official WorldWard Fulcrum Engine host (`/api/ww/*`). AI only narrates committed results, suggests listed actions, paints and voices. It never decides outcomes.

## Personas & Roles
- Player: plays the 1415 and Rise starts, buys items and the Narrator Plan, shares storybooks.
- Narrator Plan player: a paid tier with higher narration caps and animated clips.
- Creator: an assigned store-item creator who receives Stripe Connect payouts.
- Admin: refunds, settings (caps and spend limit), store and creator assignment.

## Features
| id | feature | persona | phase |
|---|---|---|---|
| F-1 | App runs in this environment again: backend, frontend and engine host up, on the latest engine (3.5.9.8) | all | 1 |
| F-2 | Gift time kept in seconds (not rounded down to days) when banked after a paid plan or removed by a refund | player/admin | 1 |
| F-3 | Narrator Plan subscription refunds from Stripe are picked up by the webhook | admin | 1 |
| F-4 | A partly refunded purchase can be refunded again, up to the remaining amount | admin | 1 |
| F-5 | A shared storybook link stops working as soon as its campaign goes to Trash, and works again on restore | player | 1 |
| F-6 | The simulated checkout is retired wherever Stripe is configured, so the two can't overwrite one plan record | player | 1 |
| F-7 | Engine update is zero-downtime: start the new host on a second port, switch over, then stop the old one | all | 1 |
| F-8 | "About and credits" page listing front-end libraries and their licences (from THIRD_PARTY_NOTICES.md) and outside services; production build keeps licence comments | all | 1 |
| F-9 | Terms of Use and Privacy Policy links on sign-up, footer and checkout point to a placeholder "Terms coming before launch" (not lawyer-reviewed yet) | all | 1 |
| F-10 | Rise `rise-needs-3` profile in Rise setup with the engine review summary; forage, accept_deal, decline_deal and oren_work actions; Oren's offer, deal due time and lapse shown from the engine text only | player | 2 |
| F-11 | Narration budget: per-user daily cap (Free 20, Narrator Plan 200) and a global $5/day spend limit, all admin-adjustable; every call logged (provider, model, tokens, cost); when a cap is hit, show engine text and a notice, never block play | player/admin | 2 |
| F-12 | Narration grounding check (rules plus a cheap model). Failing narration is discarded, the engine text is kept and the case is logged | player | 2 |
| F-13 | Narration failure fallback "Narration unavailable; the result stands as recorded." Retry never re-runs the engine action | player | 2 |
| F-14 | Narration evaluation set: 30 recorded engine results with a rubric in `backend/tests/narration_cases/`, run on demand, reports the pass rate | admin | 2 |
| F-15 | Remove the unused AI decision helpers `npc_turn` and `jev_decide` | — | 2 |
| F-17 | Fix the auto-read race: existing results must not be read aloud on page load when /results loads after /campaigns (first chat iter 16) | player | 4 |
| F-18 | Emails fail gracefully on Resend 429: no user action (billing, gameplay, gifts) breaks; cron batches are throttled with retries | all | 4 |
| F-19 | ShareDialog fits on small screens (no overflow) | player | 4 |
| F-20 | Admin email log page: every email with status (sent/failed/paused), filters, and Resend on failed ones, with an optional changed address | admin | 5 |
| F-21 | What's New shows markdown headings properly; old "3.5.0" and "IRGS" labels replaced with WorldWard and the current version | all | 5 |
| F-22 | Guided first day in Rise: checklist panel (camp, shelter, food), tip cards beside Play with Skip, and highlights on the matching engine-listed action. Only the first Rise game; "Replay guide" in settings | player | 5 |
| F-23 | Distinct OpenAI TTS voices: Elin, Oren, a fixed narrator voice, and one default voice for everyone else, chosen by the engine-marked speaker | player | 5 |
| F-24 | Household tab next to the story feed on Play, showing only engine-published data. Rise: household, people, camp/shelter, stores (available/reserved/seed), work, provision, needs lines verbatim. 1415: character + inspectable inventory. "Coming with the next engine update" for health, skills, ledger, animals. Plus a written engine request listing the needed fields | player | 6 |
| F-16 | Sustained play journey (automated): rise-needs-3 over 3 in-game days, with save, reload and continue; 1415 over 20 turns. Asserts no dead ends, stock conserved, story feed reloads identically. Report kept in `test_reports/` | admin | 3 |

## Phases
- Phase 1: get the app running, fix the six open issues, licensing pages → F-1..F-9. [requirement](phase1/requirement.md) · [journeys](phase1/journeys.md)
- Phase 2: Rise rise-needs-3 in the app, plus Alpha-grade narration → F-10..F-15
- Phase 3: sustained play journey plus a playtest report → F-16

## UI/UX Rules
- Keep the existing "Oxblood & Bone" visual design and the current pages.
- Present only what the engine returns. Never compute game state in the app.

## Integrations
- Emergent LLM key: narration, suggestions, TTS/STT, painting, Kling video via fal.
- Stripe: the test key is in the environment. Connect, portal and tax need the owner's own key (later).
- Emergent-managed Google Auth plus JWT email/password (existing).
- Emergent object storage (existing).
- PayPal, Paystack, Razorpay and ElevenLabs stay SIMULATED.

## Edge Cases
- Engine host down: play pages show a clear error, never a fake outcome.
- Cap reached mid-session: the engine text is still shown.
- Refund after gift time was banked: time is adjusted in seconds.

## Seed Data
- An admin user is seeded from ADMIN_* env vars (existing). No new seed data. Campaigns are created via the engine during tests.

## Repo / branch rules
- Work is saved to the `Emergent` branch layout (app at root: `/app/backend`, `/app/frontend`). Never commit secrets, `.env`, `codex_332/` or `branches/`.
- No external deployment.
- Soft deletes only in app code: never hard-delete or drop Mongo collections (user mandate from the first chat).
- Existing features from the first chat (keep working): Voice Language STT select, Auto Read Aloud toggle, transactional emails via Emergent-managed Resend, email preferences with unsubscribe, a weekly gift-reminder cron (.emergent/crons.yml), the gift preview page, What's New and the release notes archive.
- Phase 4 (from the first chat's leftovers): F-17..F-19.
