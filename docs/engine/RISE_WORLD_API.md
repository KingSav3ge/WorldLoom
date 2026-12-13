# Rise on the living duchy: engine API (`rise-world-2`, PROVISIONAL, 2 and 3 December 2026)

Module: `FulcrumEngine/runtime/rise_world.py`. Numbers: `FulcrumEngine/data/rise_world.json`.
Design and status: `docs/engine/LIVING_WORLD_DESIGN.md`, section "The Rise of... You on the living duchy".

The engine decides every outcome. The app sends commands and shows the views; it never changes the game
dictionary itself.

## Profiles

| Profile | What it is |
| --- | --- |
| `rise-world-2` (default from 3 December 2026) | `rise-world-1` with everyday play: free text also reads the everyday verbs (`freetext-2`, below), every household stores the water it fetches (`water-1`), and the region's carrier really calls at the player's place and at the place the founder is visiting, so the household can buy and sell with it |
| `rise-world-1` | as released in 3.5.9.6; keeps its meaning for saves and logs made then (free text is `freetext-1`, and the player's place is served by the old self-supplying trader) |

A saved game keeps its own profile. To replay a log made under 3.5.9.6, pass `profile: 'rise-world-1'` in
the options.

## Starting a game

`new_game(options) -> game`

| Option | Meaning | Default |
| --- | --- | --- |
| `profile` | the rise-world profile | `rise-world-2` |
| `seed` | the seed for every generated person and chance draw | `rise-world-1` |
| `founder_name`, `household_name`, `settlement_name` | names the player chose | "You", "your household", "the clearing" |
| `founder_age`, `founder_sex`, `founder_traits` | the founder as the player made them | from the data file |
| `company` | `solo`, `sibling` or `family` | `solo` |
| `grant_cell` | a cell index for the grant; refused with `ValueError` if the site is not lawful | the best lawful site within 30 km of Greywater Reach |
| `settlement_profiles` | `{'settle', 'carrier', 'economy'}` | `region-settle-4`, `carrier-2`, `trade-2` (adopted 2 December 2026) |
| `city_people` | people in the city; 0 leaves the city site empty | 2,500 |

Settlement ids: the player's place is `rise_world.PLAYER_SID`, Greywater Reach is `rise_world.REACH_SID`,
and the duchy's own ids come from `map_view`.

## Commands

`command(game, request_id, verb, **args) -> receipt`

| Verb | Arguments | What happens |
| --- | --- | --- |
| `wait` | `hours`, `days`, or `until='event'` with `max_days` (at most 30) | time passes; stops early when the household hears of something in `interrupt_on` |
| `act` | `text`, optional `interpretation` (an interpreter's reading), `confirmed` | free text, read by the interpreter or the rule-based parser and played by the engine (`freetext-2`; see "Free text" below) |
| `go` | `to` (a settlement id, or the player's own) | the founder walks by road; the trip takes the road's walking time |
| `ask_help` | none | while visiting a settlement, ask its council to sponsor the founder's place; the council votes (result: `asked`, `helped`, `given`); refused at home or within 30 days of the last ask |
| `routine` | `follow` (true or false) | whether the founder follows the household routine while time passes, or holds still |

A receipt has `request_id`, `verb`, `args`, `committed`, `result`, `day` and `digest`.

- **Played once:** sending the same `request_id` again returns the same receipt and changes nothing.
- **Atomic:** a command that fails returns `committed: false` with a `reason`, and the game is exactly as it
  was before.
- **Replay:** `replay(options, game['log'])` rebuilds the same game; each step must give the same digest.
- **Saves:** `save(game, path)` and `load(path)` use gzipped JSON. The duchy's region map is written once and
  shared again on loading (3 December 2026): a new game's save is about 2.4 MB instead of 26 MB, and loads in a
  fraction of a second. Older saves load to the same game.

## Free text (`act`)

The player's words are an attempt. The app may send its interpreter's reading as `interpretation`
(format `fulcrum-interpretation-1`, `docs/engine/FREE_TEXT_ENGINE_DESIGN.md`); without one the engine's
rule-based parser reads the text. The engine reviews the reading against what the founder can see and own,
then plays it.

`receipt['result']` for `act`:

| `status` | `committed` | Meaning | What the app shows |
| --- | --- | --- | --- |
| `clarify` | false | the engine needs an answer first; nothing happened | `question` (and `questions`, all of them); the player writes again |
| `confirm` | false | a risky attempt (a blow); nothing happened yet | `warnings`; send the same text again with `confirmed: true` to go ahead |
| `rejected` | false | nothing in it can be done now; nothing happened | `reason` (and each action's `reason`) |
| absent | true | played | `attempts` (below), `said`, `hopes`; the new entries of `what_happened` |

An action the engine cannot read or play never vanishes: it is a question or a reason.

### Everyday verbs (`freetext-2`, PROVISIONAL, 3 December 2026)

Each is played by a household action the engine already has. Everyday actions take time: the whole duchy
lives hour by hour while the founder works, and the founder stops early if the household hears of
something in `interrupt_on`.

| Verb | Say, for example | Interpretation fields | What the engine does |
| --- | --- | --- | --- |
| `gather` | "I gather firewood", "I chop timber for 3 hours", "I go foraging in the reeds" | `what`: `brush`, `timber`, `wattle`, `thatch`, `earth`, `stone` or `forage`; `area` for forage (`woods`, `reedbed`, `fields`) | the gathering job for that material, with its tools and the land's limits; the gain goes to the household |
| `fetch_water` | "I fetch water" | none | carries water home and stores it: 40 litres an hour (two trips of 20 litres); cooking uses stored water first (water-1, adopted) |
| `build` | "I work on the hovel until it is done" | `project`: a project id or building type (default: the household's open project) | an hour of building at a time, getting materials first as everyone does |
| `sow`, `tend`, `harvest` | "I sow the field", "I weed the barley", "I reap" | none | that field job on the household's fields |
| `farm` | "I work the fields" | none | whatever field work is due: harvest, then tending, then sowing |
| `cook` | "I cook supper" | none | the founder cooks the household's next meal (needs firewood); time passes until it is eaten |
| `eat` | "I eat" | none | at home, the household's next mealtime; away, a meal now from the food the founder carried |
| `buy` | "I buy 20 kg of barley", "I buy an axe" | `what` (a material), `quantity` (grams, or pieces for items) | from the carrier, while it is at the founder's place, at the published price |
| `sell` | "I sell 50 kg of timber", "I sell all the thatch" | `what`, `quantity` or `all: true` | to the carrier, for what it buys, at its buying price, up to the coin it carries |
| `rest` | "I rest until morning" | none | time passes; no work |

Time: every everyday action may carry `hours` (whole hours) or `until` (an hour of the day, 0 to 23, or
`'done'`). The parser reads "for 3 hours", "until noon", "until 4 pm", "all day", "until it is done".
Without either, an action lasts one hour (adopted, E1), and resting 2 hours.
Work stops at bedtime (22:00); asked for at night, work gets the question "It is dark. Wait until
morning first?". Buying and selling take 1 hour.

Each played everyday action is one entry in `attempts`:

```
{"verb": "gather", "what": "brush", "status": "done", "facts": [{"fact": "gathered", "material": "brush",
 "grams": 68800, "hours": 4}]}
```

`status` is `done`, `finished` (the building or the field job is complete), `stopped` (with
`facts[0]['stopped_because']`), `interrupted` (news came), `rejected` (with `reason`), or `could_not`.
Facts: `gathered` (material, grams, hours), `fetched_water` (hours, stored millilitres), `built` (project, type,
labour_left_hours, project_status), `farmed` (hours), `meal` (cooked_by, dish), `ate` (kcal), `bought` and
`sold` (material, quantity, coins), `rested` (hours). The founder also learns a plain sentence for each in
`what_happened` (kind `attempt`).

`carrier_context(game)` says whether the carrier is at the founder's place now (`here`) and when it calls
(`when`, a sentence for the player).

Adopted 3 December 2026: one hour at a time (E1), stored water (E2, `water-1`), and the carrier from 10:00
to 16:00 on its visit day (E4), and "I eat" at the next mealtime (E3).
`household(game)['stock']` shows the stored water.

## Views (only what the founder can know)

| Call | Returns |
| --- | --- |
| `what_happened(game, since_day=None, who=None)` | what the founder saw, was told or inferred since a day, newest last: each item has `kind`, `how` (`saw`, `told`), `text`, and sometimes `where` |
| `household(game)` | the household's members (age, job, health, away), days of food, stock, seed, fields, projects, home, routine, where the founder is, the day and hour |
| `household_sheet(game, limit=None)` | the Household tab's data: each member's health, stats and skills, the ledger (coin, debts, goods in and out) and the animals; field set `fulcrum-household-1`, below |
| `people(game)` | the people the founder can see where they are now |
| `map_view(game)` | the duchy's settlements (id, name, level, position, road hours from the founder) and roads |
| `market(game)` | what the carrier serving the founder's present place carries, at published prices |
| `council(game)` | the leader, council and treasury of the place where the founder is |

All quantities are whole base units (grams, pieces, farthings); the app shows decimals.

## Household sheet (`fulcrum-household-1`, 11 December 2026)

Module: `FulcrumEngine/runtime/household_view.py`. Built for the app's Household tab (needs E1.1 and C7.3).
One field set, from either Rise:

| Game | Call |
| --- | --- |
| Rise on the living duchy (`rise_world`) | `rise_world.household_sheet(game, limit=None)` |
| The first Rise (Steward Elin, Oren, the clearing; `settlement_runtime`) | `household_view.settlement_household(state, actor, limit=30)`; the local host publishes it as `view.settlement.household` |

These are views. They change nothing and decide nothing, and they show only what the founder can know. The app
shows the values as given and works nothing out for itself. Fields are only ever added to this set; a changed
meaning would get a new schema name.

| Field | Meaning |
| --- | --- |
| `schema` | `fulcrum-household-1` |
| `campaign` | `rise-world` or `rise-settlement` |
| `name`, `elapsed_seconds` | the household's name; the game's clock |
| `members[]` | `id`, `name`, `player`, `here` (with the founder now, or at home in the living duchy), `age`, `job`, `needs`, `health`, `stats`, `skills` |
| `sections` | `health`, `skills`, `ledger`, `animals`: each `{available, note}`. When `available` is false the campaign's rules have no such thing; show the `note` and not an empty list |
| `ledger.money` | `{coins, text}` (farthings and the readable sum), or `null` where the campaign has no coin |
| `ledger.debts[]` | what the household owes or is owed (below) |
| `ledger.entries[]` | goods and coin in and out, oldest first, the newest `limit` of them (`limit=0` gives all); `entries_total` counts them all |
| `animals[]` | `{kind, count, adults, young}` for each kind the household keeps |

What each game fills in:

| Part | Rise on the living duchy | The first Rise |
| --- | --- | --- |
| `members[].health` | `{state: well, weak or ill, injuries: [{where, severity, healing, days_since}]}` | `null` (no health rules) |
| `members[].stats`, `.skills` | the person's stats and skills, 0 to 100 | `null` (no such rules) |
| `members[].needs` | `{yesterday: fed, underfed..., days_starving}` | for members who are with the founder: `{hungry, tired, soaked, soaked_seconds_left, work_seconds_since_rest, work_seconds_limit}`; `null` for members elsewhere and without a needs profile |
| `members[].age`, `.job` | given | `null` |
| `ledger.debts[]` | credit with the carrier (`kind: credit`, `owed_coins`, `owed_text`, `status: open or bad`); wages owed (`wages_owed_by_us`, `wages_owed_to_us`, `owed_barley_g`, `owed_text`) | relief owed to Elin (`kind: footpath_upkeep`) and work owed to Oren (`kind: labour`): `to`, `to_name`, `for` (the grain received), `owed_seconds`, `done_seconds`, `left_seconds`, `status`, `since_seconds`, `due_seconds`. An offer from Oren appears (`status: offered`) only once the founder has heard it |
| `ledger.entries[]` | `{id, at_seconds, day, direction: in or out, material, quantity, text, with, with_name, why}`; moves between the household's own stores are left out | `{id, at_seconds, direction: in, out or used, material, quantity, unit, with, with_name, why}`: grain lent, foraged and traded, and what the household ate or built with |
| `animals[]` | the household's herds | always empty, with `sections.animals.available` false |

Stores stay where they were: `household(game)['stock']` in the living duchy and `view.settlement.inventory` in
the first Rise.

## The first Rise: latest provision and who is speaking (11 December 2026)

These serve the web app's play screen for the first Rise. Module: `household_view.py`.

**Latest provision.** `latest_provision(state, household)` returns the household's newest provision record,
chosen by its time (`at`), as the rules do. The records live in a dictionary whose order stops being time
order once a game has been saved and loaded, so a view must never take "the last one" from it. That was the
cause of the "Last provision" panel staying on day one: the rules were right and the reported value was stale.
The host's `view.settlement.provision` must call this function.

**Speaker labels.** Every settlement receipt can be read as lines: `receipt_lines(receipt)`, and
`settlement_receipts(state, actor)` for all of an actor's receipts, oldest first (the same order before and
after a save), each with `id`, `text`, `recorded_at`, `elapsed_seconds` and `lines`.

```
{"text": "You describe the camp. Oren declines to move at this time. No departure or labor agreement is made.",
 "lines": [{"text": "You describe the camp.", "speaker": null, "speaker_name": null, "kind": "narration"},
           {"text": "Oren declines to move at this time.", "speaker": "oren", "speaker_name": "Oren", "kind": "reported"},
           {"text": "No departure or labor agreement is made.", "speaker": null, "speaker_name": null, "kind": "narration"}]}
```

- The lines joined by one space are exactly `text`. The wording of every receipt is unchanged.
- `speaker` is the character's id (`elin`, `oren`), the same id the engine gives as `originator` on the
  introductions; `null` is the narrator. `kind` is `reported` (the engine's report of what that character says,
  offers, agrees to, refuses or decides aloud, in the third person; not a quotation), `deed` (from 13 December
  2026: something that character does, not says: goods handed over or taken, a right suspended or restored,
  setting out) or `narration`. Read only `reported` lines in the character's voice; a `deed` is the narrator's
  to tell.
- New receipts with a speaker store `lines` on the receipt itself, so they also reach the app through the
  existing `view.settlement.receipts`. Receipts made before this change have no labels and read as one
  narration line.
- A label is for display and voice only. It decides nothing.

Labelled today: Elin's grant offer and its terms, her relief decisions (lending and each refusal), her
inspection and her restoring of the right; Oren's offer, his giving of the grain and its terms, his thanks, his
memory of unpaid work, and his answers to the invitation.

Deeds from 13 December 2026 (their sentences were labelled `reported` before, or not at all): Elin lending the
grain, taking a timber bundle at the ford, suspending and restoring the dwelling right; Oren handing over the
grain and setting out for the camp; a household member starting the shelter when asked. The terms and
conditions spoken alongside a deed stay `reported`. Which sentence is a deed and which is speech is the
engine developer's labelling, not a game rule: it changes no outcome and no wording. Receipts recorded before
13 December keep the labels they were saved with.

## People view (`fulcrum-people-1`, 13 December 2026)

Module: `FulcrumEngine/runtime/people_view.py`. Built for the app's People tab (needs E1.2 and C7.3), at
Emergent's request of 12 December 2026.

`people_view.people(state, actor, limit=30)` returns everyone that character knows, for every campaign kept in
the one Core state: the first Rise (Steward Elin, Oren, the clearing) and the dated starts such as 1415. The
local host should publish it as `view.people` (top level of the campaign view; `view.settlement.people` stays
the plain list of names present). It reads the game and changes nothing, and it holds only what that character
has themselves seen, been told or agreed: no one they have not met, nothing from another person's records or
from the campaign's template, and not where someone is once they are out of sight.

| Field | Meaning |
|---|---|
| `schema` | `fulcrum-people-1` |
| `campaign` | `rise-settlement` (the first Rise) or `core` (dated starts) |
| `actor`, `elapsed_seconds`, `clock` | whose view this is; the game's seconds, or null where the campaign has none; the time of day now (a clock reading, below), or null in a game without a clock |
| `sections` | `known`, `obligations`, `relationship`: each `{available, note}`. Not available means the engine keeps no such record here, with the reason in `note` |
| `people[]` | one entry per person known, in the order first met |

Each person:

| Field | Meaning |
|---|---|
| `id`, `name` | the person, by the name the character knows |
| `role` | `steward`, `household` (a member of the character's own household), or null: the engine records no other roles in these campaigns |
| `in_household` | whether they belong to the character's household |
| `here` | first Rise: whether they are where the character is now (true or false, never where they went). Null in campaigns that do not publish who is present |
| `first_met_seconds`, `first_met_at_start` | the game clock when first met; `first_met_at_start` true for people known from the opening. Seconds are null when the first meeting was a conversation (see times, below) |
| `first_met_sequence` | the engine's order number of that first record: always present, good for sorting |
| `first_met_how` | `introduced` (they introduced themselves at the start), `told` (they spoke to you), `seen` (you saw them do something), `reported` (someone or some record told you of them), `spoke_to` (you spoke to them first), `household`, or `known` (named to you at the start of a dated campaign) |
| `relationship` | always null: the engine has no relationship rules yet (`sections.relationship.available` is false). It will be filled when the user adopts a rule |
| `known[]`, `known_total` | what the character knows of them, oldest first; the newest `limit` entries (`limit=None` for all) and the full count |
| `said_to[]` | the character's own recorded words to them: `{id, at_seconds, at_sequence, text}`. Kept apart because they are not knowledge of that person |
| `obligations[]` | deals and debts between the two (below) |

Each `known` entry is `{id, at_seconds, at_sequence, at_start, text, source, kind, from, from_name, times,
last_at_seconds, last_at_sequence}`. `text` is the engine's own wording. Words and deeds are kept apart:

| `source` | `kind` | What it is |
|---|---|---|
| `told` | `words` | what the person said to the character: an introduction, spoken words, or the engine's report of what they said, offered or decided |
| `seen` | `deed` | something the character saw them do (a receipt line of kind `deed`) |
| `reported` | `record` | something a third party or a record said about them; `from` names the teller when there is one |

The same thing heard again (Oren's standing offer, restated each time the founder looks around) is one entry
with `times` and the last time it was repeated.

Each `obligations` entry has `id`, `to`, `to_name`, `kind`, `direction`, `status`, `open` (still live),
`since_seconds` and `due_seconds`, plus the fields of its kind:

| `kind` | From | `direction` | Extra fields |
|---|---|---|---|
| `footpath_upkeep`, `labour` | the same records, ids and fields as `fulcrum-household-1` `ledger.debts` | `you_owe`; `they_offered` while Oren's offer is heard but unanswered | `for`, `owed_seconds`, `done_seconds`, `left_seconds` |
| `grant` | the founding grant from the steward | `granted_to_you` | `site`, `rights`, `suspended_rights`; status `offered` or `accepted` |
| `move_to_camp` | a neighbour's agreement to move to the camp | `they_agreed` | status `agreed`, `transit` or `arrived` |
| `offer` | an offer made in conversation (the communication contract) | `you_offered` or `they_offered` | `terms`, `since_sequence`; status as the contract gives it |

An offer of Oren's that the founder has not yet heard is not listed, as in the household sheet.

**Times.** Every dated entry has `at_seconds` (the game's own seconds) and, since 13 December 2026, a time of
day beside it: `at_clock`, `last_at_clock`, `first_met_clock`, `since_clock` and `due_clock`, each a clock stamp
(see "The 24-hour clock" below) or null in a game started without a clock. Spoken words now have `at_seconds`
too: in a game with a clock a conversation is stamped when it happens, and in any other first-Rise game it is
placed exactly by its order (time there moves only inside the founder's actions, and each leaves a receipt with
its seconds). The view's own `clock` is the time now. Records from the opening have `at_start` true and
`at_seconds` 0. In the dated starts (campaign `core`) spoken words still have `at_seconds` null.

**Older saves.** A save without a kind of record gives the view with what it has, and a section it cannot
fill is marked not available. Receipts from before 11 December have no speaker labels, so they add nothing to
`known`.

**Not covered.** Rise on the living duchy (`rise_world`) keeps no record of whom the founder has met, only
who is present now (`rise_world.people`). A people view there needs that record to be built first.

## The 24-hour clock (`fulcrum-clock-1`, 13 December 2026)

Module: `FulcrumEngine/runtime/clock.py`, numbers in `FulcrumEngine/data/clock.json`. Asked for by the user on
13 December 2026: one clock for the whole engine that gives the hour and minute, and that conversations are
timed by.

Every game already counted seconds; none gave a shared time of day. The living world worked out an hour for
itself in several places, and the first Rise had elapsed seconds with no time of day at all. The clock reads
those same seconds, the same way everywhere. It moves nothing and decides nothing.

**A clock stamp** (beside any dated entry):

| Field | Meaning |
|---|---|
| `day` | the day of the game, 0 for the first; turns at midnight |
| `hour`, `minute`, `second` | the time of day, 0 to 23 and 0 to 59 |
| `text` | `"HH:MM"`, ready to show, for example `"14:05"` |
| `text_seconds` | `"HH:MM:SS"`, for example `"14:05:09"`: the clock counts whole seconds, so anything shorter than a minute is timed exactly |
| `part` | the part of the day: `morning` (06:00 to 12:00), `afternoon` (12:00 to 18:00), `evening` (18:00 to 22:00) or `night` (22:00 to 06:00). A name only: no rule acts on it |

**A clock reading** (a view's `clock`, the time now) is a stamp plus `schema` (`fulcrum-clock-1`), `profile`
(`living-world` or `clock-1`), `elapsed_seconds` (the game's own counter) and `second_of_day`.

**Where it appears**

| Game | Where | Field |
|---|---|---|
| Rise on the living duchy | `household(game)`, `household_sheet(game)` | `clock` (now) |
| | each command receipt | `began` and `clock`: the time the command started and ended |
| | `household_sheet` ledger entries | `at_clock` beside `at_seconds` |
| | `rise_world.clock_now(game)` | the reading on its own |
| First Rise, started with `clock_profile` | `household_view.settlement_household` | `clock` (now); ledger entries `at_clock`; debts `since_clock`, `due_clock` |
| | `household_view.settlement_receipts` | `clock` on every receipt |
| | `people_view.people` | `clock` (now) and the stamps listed under "Times" above |
| | a conversation's result (`communication_contract`) | `elapsed_status: "clocked"`, `elapsed_seconds` (when it began), `duration_seconds` (how long it took), `clock` |
| First Rise, started without it | all of the above | the same fields, null: the game has elapsed seconds and no time of day |

The living duchy has always counted from midnight of day 0, so its clock needs no opt-in and old saves read
correctly: `clock.hour` equals the existing `hour`, and `clock.day` the existing `day`.

**Opting in (first Rise).** Add `"clock_profile": "clock-1"` to the setup choices, beside `needs_profile`. The
review then shows `clock_setup` (the rules), and the rules are copied into the save, so a game keeps the clock
it began with. Without the choice nothing changes: same review, same save, same results as before. An existing
save cannot gain a clock afterwards, because the hour it began at was never recorded.

**Conversations.** In a clocked game each exchange is stamped with the time it began (`elapsed_seconds`, and
`clock` for the time of day) and how long it took (`duration_seconds`). It takes 2 seconds for every word the
speaker says (30 words a minute), with no rounding and no minimum: 5 words take 10 seconds, 45 take 1 minute
30, 150 take 5 minutes. The world carries on meanwhile: meals fall due, work goes on, the steward's inspection comes round,
so the game's clock after a conversation is later than before it. A repeated request passes no more time. The
app should show the player that talking takes time (the result's `duration_seconds`).

**The rules (`clock-1`, chosen by the user on 13 December 2026).** The first Rise opens at 06:00; a conversation
takes 2 seconds a word (30 words a minute), counted by the second; the day has the four parts above. The record of the choices and
the options put is in LIVING_WORLD_DESIGN.md, "The 24-hour clock".

**Not covered.** The dated starts (1415 and the others) keep no seconds counter, so they have no clock.
Conversations in the living duchy (free text) were already stamped with the settlement's seconds;
`clock.world_stamp(seconds)` gives their time of day. Time there still moves a whole hour at a time.
