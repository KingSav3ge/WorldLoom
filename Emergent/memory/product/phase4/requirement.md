# Phase 4: First-chat leftovers
phase-4. See `../overview.md` F-17..F-19. Sources: first-chat iteration 16 report (`/app/test_reports/iteration_16.json`), iteration 14/15 notes.

## Goal
Read Aloud never replays old results. Email rate limits never break a user action. The share dialog fits small screens.

## Functional requirements
- REQ-55 [event] When Play opens with Read Aloud on, the system shall read aloud only results committed after the page loaded.
- REQ-56 [unwanted] If /results responds after /campaigns, then the system shall still read zero existing results aloud.
- REQ-57 [unwanted] If the email provider returns 429, then the system shall complete the user's action (checkout, refund, gift claim, gameplay, share) unchanged.
- REQ-58 [unwanted] If a send is rate-limited, then the system shall retry it with backoff, up to 3 times.
- REQ-59 [unwanted] If all retries fail, then the system shall record the email as failed in Mongo (no crash).
- REQ-60 [event] When the gift-reminder cron runs, the system shall send emails throttled under the provider limit.
- REQ-61 [always] The system shall show the share dialog fully within a 360px-wide viewport with no horizontal overflow.
- REQ-62 [optional] Where an STT language code is not in the supported list, the system shall return 400.

## Quality requirements
```
Q-15 Tag: Voice.NoReplay
     Scale: TTS calls on Play page load
     Meter: browser, Read Aloud on, delayed /results, 3 loads
     Must: 0
     Plan: 0
Q-16 Tag: Email.NeverBlocks
     Scale: user actions failing due to email 429
     Meter: backend test with mocked 429
     Must: 0
     Plan: 0
Q-17 Tag: UI.ShareDialogFit
     Scale: px of horizontal overflow at 360px width
     Meter: screenshot / scrollWidth check
     Must: 0
     Plan: 0
```
