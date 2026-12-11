# Phase 5: Email log, labels, guided first day, character voices
phase-5. See `../overview.md` F-20..F-23. Builds on phase 4's `email_log` and admin email endpoints, the existing TTS (`/api/voice/tts`, OpenAI via the Emergent key), and Read Aloud.

## Goal
Admins can spot and resend failed emails. Labels say WorldWard. New players get a guided first Rise day. Elin, Oren, the narrator and others each sound distinct.

## Functional requirements
### Email log (F-20)
- REQ-63 [always] The system shall show admins an Email log page listing each email's time, type, recipient, status (sent/failed/paused), attempts and reason, newest first.
- REQ-64 [always] The system shall let admins filter the log by status.
- REQ-65 [always] The system shall let admins filter the log by email type.
- REQ-66 [event] When an admin clicks Resend on a failed email, the system shall open a dialog prefilled with the original address.
- REQ-67 [event] When the admin confirms the resend, the system shall send the same email content to the address in the dialog and add a new log row linked to the original.
- REQ-68 [unwanted] If the edited address is not a valid email, then the system shall block the resend with "Enter a valid email address".
- REQ-69 [unwanted] If the resend fails, then the system shall show the failure reason, and the original row stays failed.
- REQ-70 [unwanted] If a non-admin opens the page or its API, then the system shall deny access (403).
### Labels (F-21)
- REQ-71 [always] The system shall render What's New markdown headings as headings, not raw "#" text.
- REQ-72 [always] The system shall show the current WorldWard version from VERSION.json / the engine in the user menu, instead of "WorldWard 3.5.0".
- REQ-73 [always] The system shall show "WorldWard" instead of "IRGS" in all user-facing text.
### Guided first day (F-22)
- REQ-74 [state] While a player is in their first Rise game and the guide is not finished or skipped, the system shall show a checklist panel with Found your camp, Build shelter and Get food.
- REQ-75 [event] When the engine's committed result shows a checklist step done, the system shall tick it off, detected from the engine text and records only (interpreted).
- REQ-76 [state] While a step is next, the system shall show a tip card beside Play explaining it.
- REQ-77 [state] While a step is next, the system shall highlight the matching action only if the engine currently lists it.
- REQ-78 [unwanted] If the engine does not list the matching action, then the system shall show the tip without a highlight and without inventing an action.
- REQ-79 [event] When the player clicks Skip, the system shall hide the guide for good and remember that choice on the account.
- REQ-80 [event] When all steps tick off, the system shall show "First day complete" and close the guide.
- REQ-81 [always] The system shall not show the guide in later Rise games or in 1415.
- REQ-82 [event] When the player clicks "Replay guide" in settings, the system shall show the guide in their next Rise game (or the current one).
### Voices (F-23)
- REQ-83 [always] The system shall voice Elin's engine-marked lines with her own OpenAI voice.
- REQ-84 [always] The system shall voice Oren's engine-marked lines with his own OpenAI voice.
- REQ-85 [always] The system shall voice narration and engine result text with a fixed narrator voice.
- REQ-86 [always] The system shall voice any other speaker with one default voice.
- REQ-87 [always] The system shall pick the speaker only from the engine's speaker attribution, never guessing from AI text (interpreted).
- REQ-88 [unwanted] If TTS fails for a line, then the system shall show the text and skip that audio without blocking play.

## Quality requirements
```
Q-18 Tag: Admin.FindFailedEmail
     Scale: clicks from admin menu to a failed email's Resend
     Meter: browser
     Must: 4
     Plan: 2
Q-19 Tag: Guide.Clarity
     Scale: first-time player completes the 3 steps unaided
     Meter: human
     Must: yes
     Plan: yes, under 10 minutes
Q-20 Tag: Guide.EngineAuthority
     Scale: highlighted actions not in the engine's listed actions
     Meter: browser check plus code review
     Must: 0
     Plan: 0
Q-21 Tag: Voice.Distinct
     Scale: distinct voices across Elin, Oren, narrator and default
     Meter: TTS request params in tests
     Must: 4
     Plan: 4
```
