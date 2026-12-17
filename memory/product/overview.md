# Requirements: WorldLoom web app (formerly WorldWard)

## Core Value
WorldLoom is a historical and fictional world simulation played as a story. The official Fulcrum Engine host decides every outcome. The web app presents it, narrates committed results and runs accounts, the Library, the store, billing, gifts, voice and storybooks.

This round: change the product name people see to **WorldLoom**, move the web app onto **engine 3.5.9.9**, and use the three engine fixes it delivers. No game rule changes.

## Personas & Roles
- Player: signs in, plays Rise and 1415 games, listens to voices, shares storybooks, buys and gifts.
- Admin (studio owner): store, refunds, narration settings, voice cast, email log.
- Creator: Stripe Connect earnings and statements.
- Public visitor: reads shared storybooks and gift previews.

## Features
| id | feature | persona | phase |
|---|---|---|---|
| F-30 | Start from the `Emergent` branch (Phase 5 state) and save work back to the `Emergent` branch | owner | 1 |
| F-31 | Every place a person reads WorldWard says WorldLoom (wordmark WORLDLOOM, titles, menus, footer, sign-in, About, legal, gift, Library, Storybook, share email text, What's New, release notes labels, concept library, API title/status app name, billing headline, default creator name, creator statement heading, emails and sender name, README/LICENSE/notices/memory/plan prose) | all | 1 |
| F-32 | Creator statement download name becomes `worldloom-creator-statement-...` (backend and CreatorStatements page together) | creator | 1 |
| F-33 | WorldLoom icon (gold star over an arched loom, `tools/windows_installer/worldloom-icon.svg` in main) as the browser tab icon and the sign-in page logo | all | 1 |
| F-34 | Engine refreshed to WorldLoom 3.5.9.9 (main 6d946c0) through the existing vendor/refresh path, with refresh scripts pointing at `KingSav3ge/WorldLoom` | player | 1 |
| F-35 | Play side panel "Last provision" shows the engine's newest provision (engine fix; the app removes any workaround and shows it) | player | 1 |
| F-36 | Elin's and Oren's lines in Rise receipts are spoken in their own cast voices, using the engine's new per-line `lines` speaker field (narration lines stay in the narrator voice) | player | 1 |
| F-37 | The household sheet (`fulcrum-household-1`) is passed through by the app's API | player | 1 |
| F-38 | Household screen (built by Claude on the Emergent branch) merged in, kept intact and shown from the engine's household sheet; sections the engine marks available:false say so | player | 1 |

## Phases
- Phase 1: rename, engine 3.5.9.9 and its three fixes → F-30..F-37. [requirement](phase1/requirement.md) · [journeys](phase1/journeys.md)

## UI/UX Rules
- Keep the existing Oxblood & Bone look. Only the words, the wordmark and the icon change.
- Credit line: "WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine."
- Change the name where a person reads it. Leave it where a program reads it: folders and files (`worldward/`, `backend/worldward.py`, `scripts/*worldward*`, `VENDOR.json`), `/api/ww/*` routes, database and collection names, save data, record ids, env var names, test ids, and release notes written before 11 Dec 2026.

## Integrations
Unchanged from the existing app: Stripe (owner's own key via secrets), Emergent-managed Resend email, Emergent LLM key (Claude narration, Haiku 5.5 checker, OpenAI TTS/Whisper), fal.ai Kling video through the Universal Key, Emergent Google sign-in plus email/password. PayPal, Paystack, Razorpay and ElevenLabs stay disabled/SIMULATED.

## Edge Cases
- Existing saves made under WorldWard must still load after the engine refresh.
- If the engine refresh fails, the app stays on the last working engine (existing swap and rollback).
- When a Rise receipt has no `lines` field (older saves), the whole text is read in the narrator voice.
- This is a fresh workspace: the database is empty and secrets (ADMIN_PASSWORD, own STRIPE_API_KEY) may need re-entering via the secure secrets card.

## Seed Data
Only the admin account from env (seed_admin) and test players the tests create. No demo campaigns.

## Phase 7 (requested 2026-12-12; phases 2–6 are earlier Emergent-branch work)
| id | feature | persona | phase |
|---|---|---|---|
| F-40 | People tab on Play: everyone the player's character has met or heard from, built only from engine records (introductions, communication results, received testimony, receipts naming them); relationship shows "Not recorded yet" | player | 7 |
| F-41 | Written request to Claude for an engine people view (relationship, what the founder knows) for the first Rise and 1415, committed in `plan/` | owner | 7 |
| F-42 | Guided Household tour: every player, first time they open the Household tab; explains needs, ledger and provisions; Skip; "Replay tour" in Settings | player | 7 |
| F-43 | Engine update notice for admins: once a day the app reads main's VERSION.json via the user's GitHub connection; when newer than running, admins see "WorldLoom <new> is available (running <old>)" with "Update now" | admin | 7 |
| F-44 | "Update now" and the existing automatic refresh fetch main through the GitHub connection, running the existing safe swap with rollback | admin | 7 |

- Phase 7: People tab, Household tour, engine update notice → F-40..F-44. [requirement](phase7/requirement.md) · [journeys](phase7/journeys.md)
- Integration: GitHub connector (connection_id in backend/.env as GITHUB_CONNECTION_ID; read-only, token from Emergent access-token, kept in memory only).

## Brand assets (user uploads, 2026-12-12)
| id | feature | persona | phase |
|---|---|---|---|
| F-45 | User's WorldLoom app icon replaces the current icon everywhere (browser tab, sign-in) and appears in the header beside the WORLDLOOM wordmark | all | 7 |
| F-46 | T!DEMarch Studios logo: footer beside the credit line, About page, small under the sign-in form, email and receipt footers, creator statement PDF heading | all | 7 |
- WorldLoom icon (PNG, 512 px, rounded square): https://customer-assets-lxgj4vgw.emergentagent.net/job_worldloom-app--6q8n1kxv/artifacts/dc81c03db1ca26b4_worldloom-icon-preview.png
- T!DEMarch Studios logo (WebP, round seal): https://customer-assets-lxgj4vgw.emergentagent.net/job_worldloom-app--6q8n1kxv/artifacts/d1389b77dc5e11e0_TIDEMARCH-Studios-logo.webp

## Claude hand-off program (handoffs/emergent, 17 Dec 2026, engine 4.2.0)
Read-only copy: /app/memory/handoffs_emergent/. User decisions 2026-12-17: follow the engine's People list (own character not listed); new Rise games use clock-1, rise-replies-2, rise-words-1, rise-needs-4; new 1415 games use clock-2; SignT!de password = 8+ chars with 2 numbers and 2 symbols, OR 10+ chars with at least 1 number and 1 symbol; automatic engine updates are check-only.
- Phase 8 (web): settle 4.2.0, batches 1–3 web parts. [requirement](phase8/requirement.md) · [journeys](phase8/journeys.md)
- Phase 9 (mobile, Expo specialist): get mobile/ running, T!DEMarch spelling, Story/Household/People on the phone, Places, README.
- Phase 10 (web): SignT!de account gaps (B1/B2), password rule, "Link this computer" calls (B4), own Claude key (needs ANTHROPIC_API_KEY).
- Phase 11 (web): AI turns running low + guest play (batch 5).
- Phase 12 (web): Kickstarter backers (batch 4).
- Phase 13 (studio site): spelling, truth check, waitlist wording, devlog and press, "Try it now", shared sign-in (B3).
