# PRD — T!DEMARCH Studios Landing Page

## Original Problem Statement
From /app/memory/product/requirements.md: Build a landing page for T!DEMARCH Studios (a software / app studio and game studio) that connects to WorldLoom, its first project — "an interactive role-playing game with a generative A.I game master acting as a go between for the player and the Fulcrum Engine that runs WorldLoom." Required: studio landing page, WorldLoom section on the same page, waitlist/email signup (store signups), placeholder link to WorldLoom's existing site. Look: "Bold and colorful" + "Dark and cinematic". WorldLoom gold emblem logo provided; no studio logo.

## User Personas
- Prospective WorldLoom player joining the waitlist
- Press / partners / fans checking out the studio
- Studio owner (admin) who will later swap the placeholder WorldLoom URL and view signups

## Architecture
- Frontend: React (CRA + craco), Tailwind, framer-motion (masked line reveals, scroll reveals, micro-interactions), Lenis smooth scrolling, Cinzel/Outfit/Plus Jakarta Sans/JetBrains Mono type system
- Backend: FastAPI, MongoDB (motor) — waitlist collection with unique email index
- Design: deep void obsidian (#06070B), signature gold (#F5C451), prismatic violet/cyan accents; film grain overlay; custom gold-thread SVG favicon

## Core Requirements (static)
1. Studio landing page for T!DEMARCH Studios
2. WorldLoom section on the same page (with provided gold emblem)
3. Waitlist / email signup storing signups
4. Placeholder link to WorldLoom's existing site, easy to change

## Implemented (2026-12-13)
- Kinetic hero with masked line-by-line reveal, mouse-parallax backdrop, ambience toggle with visualizer bars
- Slow editorial marquee ribbon
- WorldLoom bento: gold emblem card + external site link, interactive AI Game Master dialogue demo, Fulcrum Engine telemetry card with animated metrics
- "Realms in the weave" image gallery (3 realm cards with hover reveals)
- Studio Manifesto section with 3 pillars + sticky craft visual
- Waitlist terminal: faction selector (Archivist/Catalyst/Weft-Walker), email validation, POST /api/waitlist (MongoDB, duplicate-email safe), success card with generated Weaver passcode, localStorage persistence
- Monumental footer with oversized brand typography
- GET /api/waitlist/count endpoint
- WORLDLOOM_SITE_URL placeholder centralized in /app/frontend/src/config.js

## Verified
- API: health, waitlist join, duplicate handling, invalid email rejection, count — all pass
- E2E screenshots: hero (1366/768/375), GM prompt interaction, waitlist signup → passcode, footer, realms, manifesto

## Implemented — Round 2 (2026-12-17)
- T!DEMARCH Studios logo integrated: navbar, footer, favicon (dark edges cropped, served from /public/tidemarch-logo.webp + favicon.png)
- Nav CTA renamed to "Access the Loom"; nav link "Engine" anchors to showcase
- Engine Showcase section (#fulcrum): differentiator copy ("real engine under the hood, not just A.I. instructions and the internet") + 14-system tracking grid (people, settlements, animals, finances, relationships, resources, dialogue, inventory, persistent worlds, knowledge, causality, probability, dice/combat, personalities)
- Welcome email on every NEW waitlist signup via Emergent managed email (EMERGENT_EMAIL_KEY): cinematic dark HTML with Weaver passcode, CTA to SITE_URL/#waitlist; email_sent flag stored + shown on success card
- Private owner dashboard at /admin: passcode login (ADMIN_PASSWORD in backend/.env, bearer token session), signups table (email/path/passcode/email-sent/time), CSV export via GET /api/admin/export
- SITE_URL added to backend/.env for email links

## Verified — Round 2 (2026-12-17)
- Admin login (wrong pass rejected, correct pass returns token), signups list, CSV export — all pass
- Waitlist signup → welcome email sent (email_sent: true, resend sandbox delivered@resend.dev)
- Engine showcase renders (14 cards + more tile), logo in nav, "ACCESS THE LOOM" CTA — screenshot confirmed

## Backlog
- P0: Replace WORLDLOOM_SITE_URL placeholder with real URL when provided
- P1: Owner chooses own admin passcode (currently tidekeeper-9K2M7X test value)
- P2: Real ambient soundscape for the hero sound toggle
- P2: SEO meta/OG/sitemap setup (farm-seo-setup skill)
- P2: Additional studio projects section as they are announced

## Next Tasks
1. Collect real WorldLoom site URL and swap the placeholder
2. Optionally enable welcome email for waitlist signups
3. SEO/social share setup before launch
