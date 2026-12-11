# Phase 1: Running app, six open issues, licensing pages
phase-1. See `../overview.md` (F-1..F-9) and `Emergent/plan/WORLDWARD_ALPHA_WORK_ORDER.md` §4 and "Licensing".

## Goal
The existing WorldWard web app runs in this environment on engine 3.5.9.8. The six open issues from the review are fixed. Credits and the Terms/Privacy placeholder are live.

## Functional requirements
- REQ-1 [always] The system shall serve the backend at `/api` and the frontend at the preview URL, from `/app/backend` and `/app/frontend`.
- REQ-2 [always] The system shall run the WorldWard engine host from a vendored copy of the repo's current main (3.5.9.8).
- REQ-3 [unwanted] If the engine host is unreachable, then the system shall show an error on Play instead of an outcome.
- REQ-4 [always] The system shall expose the OpenAPI spec at `/api/openapi.json`.
- REQ-5 [event] When gift time is banked after a paid plan period, the system shall store the remaining time in seconds.
- REQ-6 [event] When a refund removes gift time, the system shall subtract the exact seconds.
- REQ-7 [event] When Stripe sends a refund event for a Narrator Plan subscription invoice, the system shall mark that subscription payment refunded.
- REQ-8 [unwanted] If a subscription refund event cannot be matched, then the system shall log it for admin review.
- REQ-9 [event] When an admin refunds a partly refunded purchase, the system shall allow a refund up to the remaining amount.
- REQ-10 [unwanted] If the requested refund exceeds the remaining amount, then the system shall reject it with a clear message.
- REQ-11 [event] When a campaign is moved to Trash, the system shall make its shared storybook links return "not found".
- REQ-12 [event] When a trashed campaign is restored, the system shall make its existing share links work again (interpreted).
- REQ-13 [state] While Stripe is configured, the system shall hide the simulated checkout for card payments and the Narrator Plan.
- REQ-14 [unwanted] If a simulated checkout request arrives while Stripe is configured, then the system shall reject it without changing the plan record.
- REQ-15 [event] When the engine is updated, the system shall start the new host on a second port before switching traffic.
- REQ-16 [unwanted] If the new host fails its trial start, then the system shall keep the old host serving.
- REQ-17 [always] The system shall offer an "About and credits" page listing every front-end library with its licence from `THIRD_PARTY_NOTICES.md`.
- REQ-18 [always] The system shall list the outside services used on the credits page.
- REQ-19 [always] The system shall keep licence comments in the production frontend build.
- REQ-20 [always] The system shall link "Terms of Use" and "Privacy Policy" from sign-up.
- REQ-21 [always] The system shall link "Terms of Use" and "Privacy Policy" from the footer.
- REQ-22 [always] The system shall link "Terms of Use" and "Privacy Policy" from checkout.
- REQ-23 [state] While the terms are not lawyer-reviewed, the system shall show a placeholder page reading "Terms coming before launch".

## Quality requirements
```
Q-1  Tag: Billing.Accuracy
     Scale: seconds of difference between expected and stored gift time
     Meter: backend unit tests on billing_rules, 5 scenarios
     Must: 0
     Plan: 0
Q-2  Tag: Billing.RefundCorrectness
     Scale: refund attempts whose total exceeds the amount paid
     Meter: backend tests, 4 scenarios (full, partial, second partial, over-limit)
     Must: 0
     Plan: 0
Q-3  Tag: Privacy.ShareExposure
     Scale: share links that resolve while their campaign is in Trash
     Meter: API test of trash, then GET /api/s/{id} and /api/public/stories/{id}
     Must: 0
     Plan: 0
Q-4  Tag: Availability.EngineSwap
     Scale: failed /api/ww/library requests during an engine refresh
     Meter: poll every 0.5s during refresh_engine()
     Must: 0
     Plan: 0
Q-5  Tag: Performance.Library
     Scale: ms from login to Library cards rendered
     Meter: browser, 3 runs
     Must: 4000
     Plan: 2000 (estimate)
```
