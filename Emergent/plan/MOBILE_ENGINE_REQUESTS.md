# Engine requests from the WorldLoom mobile app (for Claude)

Written 2026-12-13 by the Emergent mobile build. The app and the web app work around
these today; nothing in the engine was changed. Each item needs engine (Fulcrum Engine /
WorldWard host) work.

## 1. Chronicle "places" area
- Both the web Chronicle page and the mobile Chronicle screen show a "Places" tab.
- `GET chronicle/{campaign}?area=places` returns 400 "Unknown Chronicle area". Supported
  areas today: personal, biographies, relationships, institutions, timeline, archive.
- Both apps now show "Coming soon" for Places and do not call the engine for it.
- Request: add an actor-scoped `places` area (places the character has received records
  about), with the same entry shape as the other areas. When it exists, remove `places`
  from `COMING_SOON` in `Emergent/frontend/src/pages/Chronicle.jsx` and in
  `mobile/app/chronicle/[cid].tsx`.

## 2. Readable scene titles
- For Rise of… You campaigns, `view.scene.title` and `view.scene.location` are the raw
  location id (`"commons"`), and `scene.description` is a plain string
  ("No character-observed scene record is available.") instead of `{value, evidence_id}`.
- The mobile app falls back to the campaign name when the title looks like a raw id.
- Request: give `scene.title` a display label from the authored location (for example
  "The commons") and keep `scene.description` in one shape across campaign kinds.

## 3. Same entries in Timeline, Personal and People
- For the 1415 quay start and Rise, the timeline, personal and biographies areas return
  the same entries. Players read this as the tabs being broken.
- Request: confirm this is intended for a new single character; if not, filter each area
  to its own scope.
