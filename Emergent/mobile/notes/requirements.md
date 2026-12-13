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
