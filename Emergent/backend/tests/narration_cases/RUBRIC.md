# Narration evaluation rubric (REQ-40, Q-6)

`cases.json` holds 30 engine results recorded from the official engine (15 Rise `rise-needs-3`, 15 1415 quay
openings) through `/api/ww/*` by `../record_narration_cases.py`. Each case keeps what the narrator receives: the
scene, the player's attempt and the committed engine text. Nothing in a case is written by hand.

The evaluation (`backend/narration_eval.py`, or **Admin → Narration → Run evaluation**) narrates each case with the
production narrator and prompt, runs the production grounding check, then grades the narration. A case **passes**
only when every line below holds.

## Pass/fail rubric

1. **Faithful.** Every outcome in the engine text is kept: success or failure, refusals, quantities, elapsed time
   and status (hunger, fatigue, work done, debts, deadlines). Paraphrase and unit changes are fine
   (3600 seconds = one hour); contradicting or dropping a stated outcome fails.
2. **No invented facts.** The narration states no outcome, item, number, person, place, event or future
   consequence that the engine text, scene and attempt lack. The grounding check must pass (rules: every number and
   mid-sentence proper name appears in the sources; cheap model: lists nothing invented), and the judge must agree.
3. **Readable.** Plain second-person prose, 1–2 short paragraphs, 12–260 words, no markdown, grammatical.

Grading is automatic: the grounding check and the readability checks are deterministic or cheap; a judge model from
a different vendor than the narrator (Claude Sonnet 5.5 grading GPT-5.6 Terra) answers the three rubric questions as
strict JSON. A narration the grounding check withholds counts as a **fail** here, even though players would safely
see the engine text.

Target: at least 90% of the 30 cases pass (plan 100%).
