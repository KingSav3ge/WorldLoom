# Requirements: WorldLoom Mobile (Expo)

Existing repo: WorldLoom web app lives in /app/Emergent (FastAPI backend in Emergent/backend, React frontend in Emergent/frontend), engine in /app/FulcrumEngine and host in /app/WorldWard. Build a NEW Expo mobile app that uses the existing backend /api endpoints. Do not break the web app.

## Core Value
User: "Start building a mobile app for WorldLoom"

## Personas & Roles
- The owner themselves, for testing for now.

## Features
- First version scope: **Core play loop**: sign in, Library, start a campaign, Play, Chronicle.

## Round 2 (now)
- Fix: the Chronicle "Places" tab always fails because the engine has no Places area. User decision: KEEP the Places tab ("we'll build the places part"). Show a clear "coming soon" state instead of failing and retrying. Don't remove it.
- User: "anything that needs engine building, put in the plan folder for Claude to pick up". Write a note in /app/Emergent/plan/ for every engine-side need (for example a Places area in the Chronicle, readable scene titles instead of "commons"). Don't change the engine itself.
- User: the app should open "To the dashboard", meaning the Library home screen.
- Fix: archived campaigns can't be opened from the app. Make them openable.
- Fix the small issues: the raw scene id "commons" shown as a title, tap targets under 44px, and the ignored first tap on "Create account".
- Then build the remaining screens below. The user didn't pick on voice and painted scenes, so add Speak and painted scenes to Play too.

## Next round (after core play loop)
- User: "The components still need to be built. Just not needed in use."
- Meaning: build the remaining web app screens on mobile as well (Campaigns, Storybook, Store, Marketplace, Billing, Creator, Gift claim, Rise setup and so on), even though the user won't use them for testing now.

## UI/UX Rules
- A fresh design made for phones.
- User's words: "Try and keep the two apps close in design but the mobile app needs to be formatted for mobile. I hate when the mobile version of something looks like shit because it wasn't adapted to mobile."

## Integrations
- Reuse the existing backend's auth and AI narration as it already works in the web app.

## Round 3: Claude's hand-offs (user-provided)
User shared: https://github.com/KingSav3ge/WorldLoom/tree/claude/project-thread-nfzr8m/handoffs/emergent
The whole folder is copied locally to /app/memory/product/handoffs_emergent/. Start with its README.md and work through the rows in the order it gives.
- First, finish Round 2: re-run each bug's repro steps and the full app test (not done yet).
- The engine copy in this workspace is 3.5.9.9. The hand-offs expect the released 4.2.0 engine from `main` of the public repo (https://github.com/KingSav3ge/WorldLoom, tarball: https://github.com/KingSav3ge/WorldLoom/archive/refs/heads/main.tar.gz).
- Follow the README rules: the engine alone decides outcomes, no secrets in the repo, and where a rule isn't settled, ask (the builder asks E1, who asks Ian).
- Apply each work order to BOTH the web app (Emergent/frontend) and the phone app (/app/mobile) where it shows something to players.
- Anything that needs engine building goes as a note in Emergent/plan/ for Claude (user's standing rule).

## S!gnT!de: priority (user decision)
- User: "Kickstarter goes live at the end of January. I would like S!gnT!de (new spelling) to be built across the Web App, Mobile App, and Website as a singular sign-in protocol."
- Kickstarter page: https://www.kickstarter.com/projects/worldloom/worldloom-a-world-played-as-a-story
- The spelling is now **S!gnT!de** (the hand-offs say SignT!de). Use S!gnT!de everywhere players see it.
- One account across the web app, the phone app and the studio website. Plan: handoffs_emergent/batch-3/ONE_SIGN_IN_PLAN.md.
- Priority: S!gnT!de and everything that depends on it (backer claim link, saved games following the account) must be ready before the end of January.
- User: "Website is in the repo, being built by Emergent as well. Same for the Web App". Find the studio website code in the repo and build S!gnT!de into it alongside the web app and the phone app.

## Kickstarter Stage 1 hand-off (user upload, Ian's decisions of 11 Dec 2026)
Full text: /app/memory/product/kickstarter_stage1.txt (PDF: kickstarter_stage1.pdf). Use it for backer entitlements, turn allowances, packs and the claim link. Settled:
- Tiers (CA$): 10 Early Supporter (demo, credits name); 20 Founding Player (full game at launch, 400 AI-narrated turns a month); 45 Alpha Access (Alpha builds, 1,200 standard + 30 premium turns a month in year one after narration launches); 90 Storyteller (limit 40); 200 Living Legend (limit 15); 400 Portrait & Place (limit 8). Each tier includes the ones below it.
- Every buyer gets 400 standard turns a month. Turns refill monthly. Players see "turns", never "tokens". The game stays playable with no turns left.
- Pack ladder (one-off, never expires, Stripe): standard 1,000/CA$5, 2,500/CA$10, 6,000/CA$20, 14,000/CA$40; premium 160/CA$8, 350/CA$15, 800/CA$30, 1,450/CA$50. Voiced packs come later (not Stage 1).
- Backer linking: an emailed personal claim link (one-time code), email matching on a confirmed Kickstarter email as backup, and the code can be typed by hand. One pledge attaches to one account. An unclaimed link can be forwarded. A claimed pledge moves only when support re-issues it. Import from Kickstarter's backer report (name, email, tier).
- Alpha backers download the current installer from their account page, and the app says when a newer build exists.
- Standard turn = small model (Claude Haiku 5.5). Premium turn = Haiku 5.5 reads, Claude Sonnet 5.5 narrates.
- Not settled: the campaign launch date (user says the end of January).
- Backer import, user decision: "admin page but have b". There is an admin page in the web app where Ian uploads the Kickstarter backer report, sends and resends claim emails, and re-issues pledges. There is also a one-time manual way (a script the builder/E1 can run) as a fallback.
- Defaults (the user said to proceed with best judgment): site URLs come from settings; the default sender, shown as "T!DEMarch Studios"; a 10-character minimum for new passwords; account deletion keeps payment and tax records detached; "T!DEMarch Studios" in legal pages; S!gnT!de always in mixed case.
