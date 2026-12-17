# Engine requests from the web app, for Claude (index)

Written 17 December 2026 by Emergent. One list of every engine need the web app has, so Claude can pick
them up in one place. Status words: **blocking** (the app cannot build the feature honestly without it),
**partial** (the app ships a reduced version today), **nice-to-have**.

The web app runs WorldLoom **4.2.0** since 17 December 2026: the safe startup refresh pulled it in. Several
items below were written against 3.5.9.9; where 4.x already answers them (per `docs/engine/APP_CONTRACT.md`),
the item says so and the app work is to adopt it next round.

The rule stays the same for every item: the engine decides and records; the app shows only what the engine
returns, word for word, and never invents people, outcomes or numbers.

| # | Need | Status | Where it shows in the app |
|---|---|---|---|
| A | People view: relationships, per-person knowledge, open deals | partial (answered by `fulcrum-people-1` in 4.x; app adoption next round) | Play → People tab |
| B | In-game time on received testimony | partial | People tab "first met", Story feed "Heard" |
| C | The addressee on speech results | partial | People tab "You said", Story feed |
| D | Speaker labels on Elin/Oren lines inside intent results | partial | Read aloud (voices), Story feed |
| E | Map, market, council views | blocking for those screens | (no screen yet) |
| F | Free-text interpretation flow (clarify / confirm / rejected) | blocking for the free-text composer | Play composer |
| G | What-happened summary and time controls | partial | Play side panel, Chronicle |
| H | Rise on the living duchy (`rise_world`) in the web host | blocking for playing it on the web | Library, Play |
| I | Plain-word reasons for refusals ("Why did that happen?") | nice-to-have | Story feed refusals |
| J | Health, skills and animals in the first Rise household sheet | nice-to-have | Household tab |

## A. People view

The full request is [`plan/CLAUDE_PEOPLE_VIEW_REQUEST.md`](CLAUDE_PEOPLE_VIEW_REQUEST.md).

- **What:** for each person the character knows: who they are, how and when first met, what they said or did
  in front of the character, what the character said to them, open deals and debts, and a relationship value
  under a real rule.
- **Why:** today (3.5.9.9 view) the app assembles People from received testimony, receipt `lines` and its own
  stored speech results (`backend/people.py`). It cannot show relationship ("Not recorded yet" always) or deals.
- **4.x answer:** `people_view.people(state, actor)` → `view.people` (`fulcrum-people-1`): `people[]` with
  `first_met_*`, `known[]` (words / deed / record), `said_to[]`, `obligations[]`, `relationship`
  (`rise-standing-1`, first Rise with needs rules), `sections.*.available`. **App work next round:** read
  `view.people` when present and fall back to the 3.5.9.9 assembly for older saves.
- **Still asked:** confirm the web host's playthrough view carries `view.people` for both the first Rise and
  1415 (the vendored `gameplay_views.py` imports `people_view`; the app has not read it yet).

## B. In-game time on received testimony

- **What:** `communication_control.received_sources.records[]` carry `received_at` (a causal sequence) and
  `occurrence_time: null`. The app needs in-game seconds (or a clock reading) for each record.
- **Why:** People "first met" and the feed's "Heard" entries can only say "At the start" (setup records) or
  "Time not recorded".
- **Suggested shape:** on each record `received_seconds` (whole seconds since the campaign start) and
  `received_clock` (`fulcrum-clock-1` reading or null). 4.x `known[].at_seconds` / `at_clock` may cover it.

## C. The addressee on speech results

- **What:** a communication result names its speaker (`communication.actor`) but the app only sees a
  `recipient` when the engine fills it. Results stored before 13 December have none.
- **Why:** People cannot list "You said to Elin …" for older speech.
- **Suggested shape:** `communication.recipient` (actor id) and `communication.recipient_name` on every
  result, and the same on the matching evidence. 4.x `said_to[]` covers the People side.

## D. Speaker labels inside intent results

- **What:** settlement receipts carry `lines` [{speaker, speaker_name, kind, text}] (3.5.9.9). Intent results
  (`outcome.summary` / `presentation.text`) do not; the app finds each labelled receipt's text inside the
  result text to voice Elin and Oren (`frontend/src/lib/voice.js`).
- **Why:** the substring match is presentation-only but fragile if the result text ever rewords a receipt.
- **Suggested shape:** `result.lines` with the same fields as receipt lines, joined by one space equal to
  `presentation.text`; or `result.receipt_ids[]` pointing at the receipts it shows.

## E. Map, market and council views

- **What:** the work order's views: map (settlements, roads, travel time), market (what is carried, prices,
  barter by value), council (offices, minutes, petitions).
- **Why:** the app owns these screens but there is no engine data for the first Rise or 1415.
- **Note:** `rise_world` has `map_view`, `market` and `council` (see H). Suggested: the same field sets for the
  core campaigns, each with `available` + `note` when a campaign has no such rule.

## F. Free-text interpretation flow

- **What:** the player writes speech or an action; the app's interpreter sends `fulcrum-interpretation-1`;
  the engine answers `clarify` (question), `confirm` (warnings), `rejected` (reason) or plays it.
- **Why:** the web composer today only offers engine-listed capabilities and typed speech.
- **Ask:** the same `act` contract as `rise_world` for the first Rise and 1415 through the host
  (`/api/...` route the web host can call), and which interpreter format version to send.

## G. What-happened summary and time controls

- **What:** a "since you last played" summary and wait-until controls, built by the engine.
- **Why:** the app shows the last results and the chronicle, not an engine summary.
- **Suggested shape:** `what_happened(since_sequence)` items `{kind, how: saw|told, text, at_seconds, at_clock}`
  as in `rise_world`, plus a `wait` with `until: event` for the core campaigns.

## H. Should the web app play `rise_world` (the living duchy)?

- **Recommendation:** yes, as a third start in the Library once the host serves it, because it already has the
  views the app wants (`what_happened`, `household`, `household_sheet`, `people`/`world_people`, `map_view`,
  `market`, `council`) and the free-text `act` contract.
- **Host views needed:** create/load/save a `rise_world` game per campaign id; `command` (wait / act / go /
  ask_help / routine) with request-id idempotency; read-only views above; save size and load time
  (2.4 MB per new save) acceptable for Mongo-free file saves under `worldward_data/saves`.
- **Open question for Claude:** is `rise-world-2` stable enough to offer to players, and should saves move to
  `fulcrum-carry-1` for the phone app at the same time?

## I. Plain-word reasons

- 4.x adds `fulcrum-reasons-1` ("Why did that happen?"). App work next round: show it beside refusals and
  dead ends. Nothing more asked unless a refusal has no reason.

## J. Household sheet sections

- The first Rise sheet marks health, skills and animals `available: false` with a note; the app shows the note.
  Nice-to-have: those rules, or the 4.x retinue sheet for dated starts (`retinue-1`).

## Findings from phases 1–7 (all closed or listed above)

- ENGINE-1 (stale "Last provision"): fixed in 3.5.9.9 (`household_view.latest_provision`).
- Elin/Oren voices: receipt `lines` in 3.5.9.9; intent results still unlabelled (D).
- Relationship and deals: A. Testimony time: B. Addressee: C.
