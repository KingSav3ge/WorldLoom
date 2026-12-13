# Phase 3 journeys

- id: JRN-27
  steps: Run the sustained-play journey command.
  expected: A rise-needs-3 game is played for 3 in-game days. The report shows camp founded, shelter built, hunger/fatigue handled, relief taken, a forage, and one Oren deal accepted and completed.

- id: JRN-28
  steps: The same run continues with a save, reload and continue.
  expected: The story feed after reload equals the feed before it entry for entry, and play continues with listed actions.

- id: JRN-29
  steps: The same run plays the 1415 start for 20 turns.
  expected: 20 turns complete, with at least one available action at every step.

- id: JRN-30
  steps: Read test_reports/sustained_play_latest.json.
  expected: It contains the engine version, per-assertion pass/fail (no dead ends, stock conserved, feed identical) and all pass.

- id: JRN-31
  steps: An assertion is forced to fail (e.g. a test-only tamper flag).
  expected: The report names the failing step, action and engine text.

- id: JRN-32
  steps: Admin triggers the journey from the admin page (or after an engine refresh).
  expected: A new report is written and its result is shown.

- id: JRN-33
  steps: Run the narration evaluation.
  expected: The pass rate is ≥ 90%, and the 3 earlier time-span withholds now pass.
