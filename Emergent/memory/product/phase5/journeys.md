# Phase 5 journeys

- id: JRN-39
  steps: Admin opens the user menu, then Email log.
  expected: A list of emails, newest first, with type, recipient, status, attempts and reason. The status filter "Failed" shows only failed rows.

- id: JRN-40
  steps: On a failed row, click Resend, keep the address, confirm.
  expected: A new row appears linked to the original, with its own status (sent, or failed with a reason).

- id: JRN-41
  steps: Click Resend, change the address to a new valid one, confirm.
  expected: The new row shows the new recipient. The original row is unchanged.

- id: JRN-42
  steps: Click Resend and enter "not-an-email".
  expected: "Enter a valid email address" is shown and nothing is sent.

- id: JRN-43
  steps: A player (non-admin) calls the email log API or opens the page.
  expected: 403, or redirected away.

- id: JRN-44
  steps: Open What's New in the Library. Open the user menu. Search the app for "IRGS".
  expected: The headings render as headings. The menu shows the current WorldWard version (not 3.5.0). No "IRGS" appears in the UI.

- id: JRN-45
  steps: A new player starts their first Rise game.
  expected: A checklist (Found your camp, Build shelter, Get food) and a tip card for the first step are shown. The matching listed action is highlighted.

- id: JRN-46
  steps: The player takes the highlighted action and the engine commits it.
  expected: The step ticks off, and the next tip and highlight appear.

- id: JRN-47
  steps: Complete all three steps.
  expected: "First day complete" is shown and the guide closes.

- id: JRN-48
  steps: Click Skip on the guide, reload, then start a second Rise game.
  expected: The guide stays hidden in both.

- id: JRN-49
  steps: Click "Replay guide" in settings, then open a Rise game.
  expected: The guide shows again from the first unticked step.

- id: JRN-50
  steps: Start a 1415 game.
  expected: No guide is shown.

- id: JRN-51
  steps: With Read Aloud on, play until Elin speaks, then Oren, then a plain result.
  expected: Each uses a different voice (Elin's, Oren's, the narrator's). Another speaker uses the default voice.

- id: JRN-52
  steps: TTS is forced to fail.
  expected: The text is still shown, no audio plays, and play continues.
