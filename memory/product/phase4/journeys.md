# Phase 4 journeys

- id: JRN-34
  steps: Turn on Read Aloud, open a campaign that has past results, with the results request delayed.
  expected: Nothing is read aloud on load (0 TTS calls). Taking a new action reads exactly that one result.

- id: JRN-35
  steps: With the email provider forced to return 429, claim a gift and finish a (test) checkout fulfilment.
  expected: Both succeed for the user. The email is retried, then marked failed in the log. No 500 error.

- id: JRN-36
  steps: Run the gift-reminder cron with many due gifts.
  expected: Sends are paced, no burst errors crash the job, and the job reports sent/failed counts.

- id: JRN-37
  steps: Open the Share dialog at 360px width.
  expected: The dialog and its buttons fit on screen with no horizontal scroll.

- id: JRN-38
  steps: Send STT with the language "xx".
  expected: 400 with a clear message. Supported codes still work.
