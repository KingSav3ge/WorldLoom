# Rise on the living duchy: engine API (`rise-world-2`, PROVISIONAL, 2 and 3 December 2026)

Module: `FulcrumEngine/runtime/rise_world.py`. Numbers: `FulcrumEngine/data/rise_world.json`.
Design and status: `docs/engine/LIVING_WORLD_DESIGN.md`, section "The Rise of... You on the living duchy".

The engine decides every outcome. The app sends commands and shows the views; it never changes the game
dictionary itself.

What the engine promises about these data sets (names and types that will not change, what "not available"
looks like, and how a change is made) is in [APP_CONTRACT.md](APP_CONTRACT.md), kept honest by
`FulcrumEngine/tests/test_app_contract.py` (14 December 2026).

## Profiles

| Profile | What it is |
| --- | --- |
| `rise-world-2` (default from 3 December 2026) | `rise-world-1` with everyday play: free text also reads the everyday verbs (`freetext-2`, below), every household stores the water it fetches (`water-1`), and the region's carrier really calls at the player's place and at the place the founder is visiting, so the household can buy and sell with it |
| `rise-world-3` (17 December 2026, opt-in; `rise_world.NEW_GAME_PROFILE`) | `rise-world-2` where people remember the founder between visits: on coming back to a settlement, its people regard the founder as they did when the founder last left (the user's answer of 17 December 2026). An app starting a new game should pass `profile: rise_world.NEW_GAME_PROFILE`; games begun on the earlier profiles keep them |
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

`read_words(game, text, budget=..., model=...)` (16 December 2026, optional) asks the engine's Claude reader
for that reading and returns a `Reading`: pass its `interpretation` to `act`, or nothing when it is `None`.
It never changes the game. See `docs/engine/CLAUDE_ADAPTER_REVIEW.md`.

### Reader status (`fulcrum-reader-status-1`, 17 December 2026)

`reader_status.status(enabled=True, budget=None, model=None, credential_reader=None, turns=None, last=None,
app_reader=False)` says whether the AI will read the next line, why, what is left, and who read the last
line. It is a view for any kind of game: it decides nothing, sends nothing, writes nothing, and only checks
whether a key is present, never what it is. The fields are listed in APP_CONTRACT.md.

- A host that uses the engine's reader (the Windows app) passes the same `budget`, `model` and
  `credential_reader` it passes to `read_words`, and the last `Reading` as `last`. The reasons are checked in
  the order `read_words` checks them, so `ai: "on"` means the next line will be sent.
- An app that sends the player's words to its own AI service (the web app) passes `app_reader=True`; then
  only `enabled` and `turns` decide.
- `turns` is the account's count, kept by the app: `{"left": 37, "allowance": 400, "renews": "1 January"}`.
  At `left: 0` the status is `off` with reason `turns_spent`. Pass `enabled=(status["ai"] == "on")` to
  `read_words` so spent turns are never sent; the engine's own reader then reads the line and the game goes
  on exactly as it would have with no AI at all.
- `notice` is null or one thing to tell the player once (`key`, `level`, `text`). When the player is told
  (at 50 and 10 turns left and at 0, the designer's choice of 17 December 2026) is in
  `FulcrumEngine/data/reader_status.json`.

With the AI off every listed action of the first Rise and every command and verb of the living Rise works
(`tests/test_ai_off.py`, run with no key and the network shut).

### A plain reader with more words (`rise-world-3`, `freetext-3`, 17 December 2026, opt-in)

Under `rise-world-2` the engine's own reader has no words for seven verbs (move, take, give, trade, make,
work, promise): with the AI off, a line using one gets "I did not understand ... What do you want to do?".
A game started with `"profile": "rise-world-3"` in its options is `rise-world-2` in every other way, and its
reader recognises those verbs. The answer is then the one the engine already gives when the AI reader names
them: `status: "rejected"` with a reason (`To travel, choose a place on the map.` for move, `The world cannot
play "give" yet.` for the others). No effect is added to the world. The new word lists are tried only on a
clause the reader would otherwise not recognise, so every line `rise-world-2` reads is read the same.
`rise-world-2` stays the default; a game keeps the profile it was started with.

Fixed for every profile on the same day: a line with spoken words followed by an everyday action
(`"Back soon," I fetch water`) failed with an internal error when the engine's own reader read it. It is now
read and played.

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
| `what_happened(game, since_day=None, who=None)` | what the founder saw, was told or inferred since a day, newest last: each item has `kind`, `how` (`saw`, `told`), `text`, and sometimes `where`. Since 17 December 2026 each new item also has `seq` and `at_seconds`, `about[]` when it names people, and `words` and `to` on the founder's own words |
| `people_sheet(game, limit=None)` | everyone the founder knows, with standing: the `fulcrum-people-1` field set (see "People view on the living duchy" below) |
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
| `sections` | `health`, `skills`, `ledger`, `animals`, and since 16 December 2026 `stores`, `age`, `job`: each `{available, note}`. When `available` is false the campaign's rules have no such thing; show the `note` and not an empty list |
| `ledger.money` | `{coins, text}` (farthings and the readable sum), or `null` where the campaign has no coin |
| `ledger.debts[]` | what the household owes or is owed (below) |
| `ledger.entries[]` | goods and coin in and out, oldest first, the newest `limit` of them (`limit=0` gives all); `entries_total` counts them all |
| `animals[]` | `{kind, count, adults, young}` for each kind the household keeps |
| `stores` (added 16 December 2026) | what the household holds: `site`, `site_name` (where the stores are; `null` in the living duchy, where they are at home), `founder_here` (the founder stands at the stores; `null` in the living duchy), `items[]` and `carried[]` |
| `stores.items[]` | `{material, quantity, unit, text, set_aside[], free}`: `quantity` is everything of that material the household has in its stores, in whole base units, and `text` the same in words. `set_aside[]` is the part spoken for, each `{why, why_text, quantity, text}` with `why` `seed` or `work`; `free` is the rest |
| `stores.carried[]` | one entry for each member who carries a pack (the first Rise under `rise-needs-4`; otherwise empty): `{by, by_name, here, food_limit, items[]}`, items as above. What is carried is not counted in `stores.items[]` |

What each game fills in:

| Part | Rise on the living duchy | The first Rise |
| --- | --- | --- |
| `members[].health` | `{state: well, weak or ill, injuries: [{where, severity, healing, days_since}]}` | `null` (no health rules) |
| `members[].stats`, `.skills` | the person's stats and skills, 0 to 100 | `null` (no such rules) |
| `members[].needs` | `{yesterday: fed, underfed..., days_starving}` | for members who are with the founder: `{hungry, tired, soaked, soaked_seconds_left, work_seconds_since_rest, work_seconds_limit}`; `null` for members elsewhere and without a needs profile |
| `members[].age`, `.job` | given | `null`: the first Rise keeps no ages or jobs, and `sections.age` and `sections.job` say so (`available` false, with a note to show) |
| `stores` | every material the household has (coin is in `ledger.money`), with the seed store as `set_aside`; `unit` is `g`, `ml` or `piece` | grain, timber and axe, with the protected seed and the inputs of work under way as `set_aside`; `unit` is the campaign's word (`portions`, `prepared bundles`, `serviceable tools`) |
| `ledger.debts[]` | credit with the carrier (`kind: credit`, `owed_coins`, `owed_text`, `status: open or bad`); wages owed (`wages_owed_by_us`, `wages_owed_to_us`, `owed_barley_g`, `owed_text`) | relief owed to Elin (`kind: footpath_upkeep`) and work owed to Oren (`kind: labour`): `to`, `to_name`, `for` (the grain received), `owed_seconds`, `done_seconds`, `left_seconds`, `status`, `since_seconds`, `due_seconds`. An offer from Oren appears (`status: offered`) only once the founder has heard it |
| `ledger.entries[]` | `{id, at_seconds, day, direction: in or out, material, quantity, text, with, with_name, why}`; moves between the household's own stores are left out | `{id, at_seconds, direction: in, out or used, material, quantity, unit, with, with_name, why}`: grain lent, foraged and traded, and what the household ate or built with |
| `animals[]` | the household's herds | always empty, with `sections.animals.available` false |

The older places for stores still work: `household(game)['stock']` in the living duchy and
`view.settlement.inventory` in the first Rise. New screens should read `stores` from the sheet.

**The pack rule (`rise-needs-4`, 16 December 2026).** A first Rise started with `needs_profile:
"rise-needs-4"` has one more action, `pack_food` ("Pack food"), and the founder's pack appears in
`stores.carried[]`. Grain received or eaten from the pack is in `ledger.entries[]` like any other; moves
between the stores and the pack are not income and are left out. The action is listed in every first Rise
and refused in games started under earlier rules, like the other rule-bound actions. The rule itself is in
NEEDS_AND_RELIEF_RULES.md.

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

### Plain words beside the codes (`view-words-1`, 17 December 2026)

Fields of the household sheet and the people view whose value is one of a fixed list of codes also carry
the same value in words, in a sibling field ending in `_text`: `kind_text`, `status_text`,
`direction_text`, `rights_text[]`, `suspended_rights_text[]`, `event_text`, `first_met_how_text`. The words
are in `FulcrumEngine/data/view_words.json` (module `view_words.py`). They are labels only: the codes are
unchanged and no rule reads the words. The wording is Claude's and is kept for the designer to review. The
full field list is in `APP_CONTRACT.md`.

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
| `first_met_seconds`, `first_met_at_start` | the game clock when first met; `first_met_at_start` true for people known from the opening. Seconds are null only in the dated starts, which keep no seconds (see times, below) |
| `first_met_sequence` | the engine's order number of that first record: always present, good for sorting |
| `first_met_how` | `introduced` (they introduced themselves at the start), `told` (they spoke to you), `seen` (you saw them do something), `reported` (someone or some record told you of them), `spoke_to` (you spoke to them first), `household`, or `known` (named to you at the start of a dated campaign) |
| `relationship` | the person's standing with the character (below) in the first Rise with its needs rules; null, with `sections.relationship.available` false, where no relationship rule applies (the dated starts, and a first Rise without needs rules) |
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

Since 14 December 2026 the two agreements made by talking in the first Rise carry the time they were spoken,
read from the founder's own receipt for that talk: the `grant` has `since_seconds` from when Elin offered it
and, once accepted, from when it was accepted (0 for a grant held from the opening); `move_to_camp` has
`since_seconds` from when the neighbour agreed. `since_clock` follows as for every other time. Nothing new is
stored, so games already in progress gain these times too; a save that kept no such receipt leaves them null.

**Relationship: standing (`rise-standing-1`, adopted by the user on 13 December 2026).** Module
`runtime/standing.py`, numbers in `data/standing.json`. `relationship` is
`{profile, standing, label, min, max, events[]}`: one number for the pair, from -100 to 100, starting at 0, as
in the living duchy. `label` is `cold` (under -20), `neutral`, `friendly` (from 20) or `close` (from 60).
Each event is `{id, at_seconds, at_clock, event, change, standing_after}`:

| `event` | When | Change |
|---|---|---|
| `lent_grain` | they lend the household grain: Elin's relief, Oren's deal once accepted | +10 |
| `debt_done_on_time` | the work owed is finished without being found overdue or lapsing | +10 |
| `debt_done_late` | the work owed is finished after that | +5 |
| `deal_lapsed` | the day passes without the work promised to Oren | -20 |
| `upkeep_overdue` | Elin's inspection finds the footpath upkeep overdue | -10 |

The number is worked out from records the game already keeps, so nothing is added to a save and games begun
before the rule read the same. It is shown to the player and decides nothing: Elin's and Oren's choices still
follow their own rules.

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

### People view on the living duchy (17 December 2026, edition 4.2)

`rise_world.people_sheet(game, limit=None)` (code: `people_view.world_people`) gives the same
`fulcrum-people-1` field set for Rise on the living duchy, with `campaign` `rise-world`. Until now this
campaign had only the list of people in sight (`people(game)`, unchanged).

**Where it comes from.** Only from what the founder has received: the founder's own household, and the
facts in the founder's knowledge (`what_happened`) that name a person. To make that possible each new fact
now carries its order number `seq`, its time `at_seconds`, and the people it names: `about` (a list of
`[settlement id, person id]`) on a notice about someone, on the opening word of Steward Elin, and on an
attempt (the person it was made on, and anyone who stepped in or shouted); `to` and `words` on the founder's
own speech. A look names nobody: a crowd in sight is not a list of acquaintances. Nothing else is read, so
nobody the founder has no record of appears, and nothing says where an absent person is.

| Field | On the living duchy |
|---|---|
| `id`, `local_id`, `settlement`, `settlement_name` | `id` is `<person>@<settlement>`; `local_id` matches `people(game).here[].id` and `household(game).members[].id` |
| `role` | `household`; otherwise the person's work while in the founder's sight, else null |
| `here` | whether they are in the founder's sight now |
| `first_met_how` | `household`, `reported` (a notice or word about them), `seen` (an attempt involving them), `spoke_to` |
| `known[]` | `reported`/`record` for notices and word of them; `seen`/`deed` for attempts, with the engine's own sentence as `text` |
| `said_to[]` | the founder's words addressed to them |
| `relationship` | `{profile: rise-standing-1, standing, label, min, max, events: []}`: `standing` is the settlement's own number for how the person regards the founder (people.py `affinity`), read as it stands; the labels are those of `rise-standing-1`. No events are listed because the living world keeps no list of what changed the number |
| `obligations[]` | always empty; `sections.obligations` is not available (debts and wages are between households, on the household sheet) |
| times | the clock of the founder's home settlement; every `_clock` stamp is filled |

**Limits, stated plainly.** While the founder visits another settlement they are a visitor there, and
under `rise-world-1` and `rise-world-2` the settlement's regard is kept for that visit only: on a later
visit people start again from 0 (the view shows the latest visit). Under `rise-world-3` the regard is
carried from one visit to the next. A person who moves to another settlement
is a new record there, so the founder's knowledge stays with the place they were known. A game saved
before 17 December 2026 lists the household and whatever the founder learns from then on, and says so in
`sections.known.note`. The order numbers of facts made before that date are their places in the list.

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

**Dated starts (1415 and the others): `clock-2`, 14 December 2026.** A dated start has the clock when it is
created with `"clock_profile": "clock-2"` in the character choice, beside `opening_id` (it needs an opening,
because only an opening counts time). The rules are copied into the save as `day_clock`; a game created
without the choice is unchanged and every clock field in it is null or absent, as before.

| Where | Field |
|---|---|
| `clock.of_game(state)` | the clock reading now (`profile: "clock-2"`); null without the clock |
| a scene action's result, `outcome` | `clock` (the time it ended) and `began_clock` (the time it began; absent for a look run as a timed process). Absent without the clock |
| a conversation's result | `elapsed_status: "clocked"`, `elapsed_seconds`, `duration_seconds`, `clock`, as in the first Rise |
| `people_view.people` | `clock` (now), and `at_seconds`, `at_clock`, `first_met_clock` on entries |
| each opening in the start options (`playable_openings[]`) | `clock_profiles["clock-2"]`: `opens_at`, `seconds_per_word`, and `action_seconds` for every action, so the app can show the right lengths before the game is created. `durations` and the review wording describe the game without the clock |

Speech takes 2 seconds a word. Other actions take time by size: minor 2, standard 4, major 6 seconds; travel
keeps its authored length (the user, 13 and 14 December 2026). The 06:00 opening hour is the user's choice of 14 December 2026. Which action has which size was
adopted by him the same day: see LIVING_WORLD_DESIGN.md, "The clock in dated
starts". `clock-1` is for the first Rise only and `clock-2` for dated starts only; each refuses the other.

**Not covered.** Conversations in the living duchy (free text) were already stamped with the settlement's seconds;
`clock.world_stamp(seconds)` gives their time of day. Time there still moves a whole hour at a time.

## Places view and readable scenes (`fulcrum-places-1`, 14 December 2026)

Module: `FulcrumEngine/runtime/place_view.py`, place names in `FulcrumEngine/data/places.json`. Built for the
phone app's three asks of 13 December 2026 (`plan/MOBILE_ENGINE_REQUESTS.md` on the Emergent branch): a Places
list, readable scene titles, and tabs that do not all show the same entries.

`place_view.places(state, actor)` lists every place that character has a record of, for the first Rise and the
dated starts such as 1415. It reads the game and changes nothing. A place is listed only when the character
holds a record of it; a place that exists in the campaign's rules but that they have no record of is never
listed, and a place's description is only ever the character's own latest record of it.

| Field | Meaning |
|---|---|
| `schema` | `fulcrum-places-1` |
| `campaign` | `rise-settlement` (the first Rise) or `core` (dated starts) |
| `actor` | whose view this is |
| `available`, `note` | false, with the reason, in a campaign that keeps no record of places (a start with no opening scene) |
| `here` | the id of the place the character is in, when it is one of the listed places, else null |
| `places[]` | one entry per place, in the order first recorded |
| `places[].id`, `.title` | the short name (`commons`, `quay`) and the readable one (`The commons`, `Embarkation quay`) |
| `places[].here` | true for the place the character is in now |
| `places[].first_recorded_at`, `.last_recorded_at` | the order numbers of their first and latest record of it |
| `places[].description` | `{value, source, key, at}`: their latest record *about* the place, or null |
| `places[].record_count`, `.records[]` | their records tied to this place: `{source, key, relation, recorded_at}` |

`source` and `key` name the engine record: `settlement_receipt` (a first-Rise receipt), `evidence` (something
received) or `scene_action` (the result of one of their own actions in a dated start). `relation` is `about`
(what they saw or were told of the place itself: arriving, looking round, the opening placement) or `at`
(something else recorded while they were there).

**Where the tie comes from.** In the first Rise every new receipt is stamped with `site`, the place the
character was in when it was recorded, and `about_site: true` on an arrival or a look round
(`settlement_runtime.notice`). The stamp is display only and the receipt's wording is unchanged. In a dated
start the tie is read from records the game already keeps: the engine's confirmation of the opening placement,
and each of the character's own actions (where it started; where it ended if it was a move that succeeded).
Nothing is read out of the wording of a record.

**Readable names.** A dated start carries its own authored place titles. The first Rise has only short names, so
`data/places.json` gives them readable ones. That wording is Claude's (14 December 2026) and the user's to change.

`place_view.scene(state, actor)` returns `{location, title, description}` in one shape for every campaign:
`location` is the short name, `title` the readable one, and `description` is always `{value, evidence_id, at}`.
It is the character's confirmed record where the campaign keeps one (dated starts), otherwise their latest
record about the place they are in (the first Rise), otherwise the sentence "No character-observed scene record
is available." with `evidence_id` null.

**What the local host publishes** (host changes delivered as a patch, 14 December 2026):

- `view.scene.title` is the readable title, `view.scene.location` stays the short name, and
  `view.scene.description` is always `{value, evidence_id, at}`.
- `view.places` is the places view above.
- `GET /api/chronicle/<campaign>?area=places` returns one entry per place, in the common Chronicle entry shape:
  `id` `place:<short name>`, `kind` `place`, `title`, `text` (the description), `here`, `record_count`, and
  `source_refs` (the ids of the Chronicle entries tied to it). Place entries are not in the timeline.
- Chronicle entries tied to a place carry `place_ids` and `place_relation`, and
  `?area=timeline&entity_id=place:<short name>` lists the entries for one place.
- The tabs are scoped to the character whose Chronicle it is (rule `chronicle-tabs-1`, chosen by the user on
  13 December 2026; record in LIVING_WORLD_DESIGN.md). `timeline`: everything they hold, in order. `personal`:
  the facts about the character and what they did or agreed, leaving out records that only describe a place.
  `biographies` (People): records that name another person, including what that person said. An exchange with
  someone is in both Personal and People. The records of an important person (standing of 70 or more, the
  user's number, in `data/chronicle.json`) also show in Personal.
- `view.important_people` lists the ids of those important people (`chronicle_view.important_people`); it is
  empty in a game with no relationship rule.

**Older saves.** First-Rise receipts written before the stamp name no place, so an older game lists places only
from what is recorded after it is updated, and until then its scene description is the "no record" sentence.
Dated starts need nothing new: their places are read from records they already keep.

**Not covered.** Rise on the living duchy (`rise_world`) has its own map view (`map_view`) and is not served here.

## Prewritten replies (first Rise, `rise-replies-1`)

The user's rule, 15 December 2026: the prewritten responses speak for Oren and Elin. Opt-in: send
`"reply_profile": "rise-replies-1"` in the setup choices when a first Rise is created (beside
`clock_profile`). A game started without it can never gain replies later, and behaves as before.

With the profile, the result of a `speak` to Steward Elin or Oren also carries:

    "reply": {"speaker": "elin", "speaker_name": "Steward Elin", "text": "Elin hears you out and gives a small nod.",
              "receipt_id": "reply:<request id>", "profile": "rise-replies-1"}

The same line is in the founder's receipts under `receipt_id`, as one line with `speaker` and
`kind: "deed"`, with its clock stamp, so the Timeline shows it without further work. There is no `reply`
field when the person spoken to has no prewritten lines. A reply decides nothing and moves nothing.

**`rise-replies-2` (the user's choice, 15 December 2026: "A + B + C").** Send `"reply_profile":
"rise-replies-2"` instead. The `reply` object is the same, `text` holds the whole reply, and it also carries

    "parts": [{"kind": "heard", "text": "..."},
              {"kind": "topic", "topic": "grant", "text": "Elin says ..."},
              {"kind": "pointer", "pointer": "ask_grant", "text": "You could ask her about founding permission."}]

The first part is always there; the topic and pointer parts only when a topic was spotted in the player's
words and when the person has something they can do for the player now. In the receipt the three are lines
of kind `deed`, `reported` (the person's words) and `narration`. Topics: `grant`, `food`, `footpath`,
`work`, `moving`, `repair`. Pointers: `ask_grant`, `accept_grant`, `owed_upkeep`, `ask_relief` (Elin);
`hear_offer`, `owed_work`, `ask_move` (Oren).

## Why did that happen? (`fulcrum-reasons-1`, 14 December 2026)

Module `runtime/reasons.py`, wording in `data/reasons.json`. The promises and the field list are in
`APP_CONTRACT.md` under "Reasons".

```python
import reasons
reasons.settlement_reasons(state, 'founder')            # first Rise: every receipt and conversation
reasons.settlement_reason(state, 'founder', result_id)  # one of them
reasons.world_reasons(game)                             # living duchy: every command and attempt
try:
    settlement_runtime.execute(world, request_id, 'founder', action, source_ref)
except InvalidEvent as refused:
    refused.why                                         # one entry: why it was refused, if the character could know
```

How it works:

- **First Rise.** When the engine decides a result it stores, on the receipt, a `why`: a code, who decided,
  and the values it went by (`settlement_runtime.because`). The view turns that into sentences. The values
  are those of the moment of the decision, so the reason stays true however the game moves on.
- **Refusals.** A refused attempt saves nothing. The engine check that failed names its cause, and the causes
  a character could know are listed in `data/reasons.json` (`refusals`). A cause not on the list is not told.
- **Conversations.** Explained from the recorded status of the exchange: words are heard, and settle nothing
  by themselves.
- **Living duchy.** Built from the receipts the game already gave the player: each command, and each attempt
  with the facts the engine recorded for it. An uncertain fact gets the chance line in the form the designer
  chose.

An example entry (first Rise, asking Elin for relief):

```json
{"result_id": "action-40", "kind": "receipt",
 "result_text": "Elin lends 2 grain portions from the commons store, and you carry them to your household stores. You owe 1 hour(s) of footpath upkeep at the clearing. She will give no further relief until it is done.",
 "recorded": true,
 "decided_by": {"kind": "character", "id": "elin", "name": "Steward Elin"},
 "because": ["Steward Elin decided this from her own records and store.",
             "Your household was 1 portion(s) short at its latest provision time, had no loan for it yet and owed no upkeep.",
             "She lends 2 portion(s) for each of your 1 household member(s), as far as the store allows: 2 portion(s).",
             "Every 2 portions lent are owed back as 60 minutes of footpath upkeep: 1 hour(s)."],
 "chance": {"involved": false, "shown": "words", "text": "No chance was involved: the same situation always gives this result.",
            "band": null, "chance_percent": null, "draw": null, "mark": null},
 "rule": {"campaign": "rise-foundation-1", "needs_profile": "rise-needs-3"}, "note": null}
```

Not covered yet: dated starts (1415 and others), and things that happen in the living duchy without the
player's command (a death, a birth, the carrier's news in `what_happened`). Those keep their records in the
settlement's own decision log, which holds more than one character could know, so publishing them needs a
rule on what a character may learn of other people's reasons.

## Plain words (first Rise, `rise-words-1`)

Added 16 December 2026 (batch 3 task J). Opt-in: send `"wording_profile": "rise-words-1"` in the setup
choices when a first Rise is created (beside `clock_profile` and `reply_profile`). The words are copied
into the review (`wording_setup`) and the save (`wording_rules`). A game started without it can never gain
them later and reads exactly as before; receipts already stored are never rewritten.

With the profile, shapes and fields are unchanged and only text differs:

- **Refusals say why.** The message of a refused attempt is the reason the character could know, followed
  by "Nothing changed and no time passed." (for example "You need to be at the clearing. Nothing changed
  and no time passed."). The reason is the sentence the refusal already carried in `why.because`
  (`fulcrum-reasons-1`, `data/reasons.json`, `refusals`). A cause the character could not know gives one
  fixed line that says so. Show the message as it is.
- **No bare seconds.** Work is described by the time left in hours and minutes ("Oren’s repair is under
  way (8 hours 25 minutes of work left)."), and letting time pass gives the span and the clock time ("49
  minutes pass, and then time stops because something has come due. It is now 12:00."). The clock time is
  only added in a game with a clock.
- **No engine wording.** Speech is shown as "You say:" and the words; the action list has plain
  descriptions (`settlement_runtime.actions_for(state)`; the ids and titles are unchanged).

The words live in `data/wording.json` and are read by `runtime/wording.py`. They decide nothing.

## What an app sends to start a first Rise today (edition 4.1, 17 December 2026)

Batch 4 task N. A first Rise plays by the current rules only when the app asks for them at creation.
Send all four in the setup choices, beside the player's own choices:

    "needs_profile": "rise-needs-4", "clock_profile": "clock-1",
    "reply_profile": "rise-replies-2", "wording_profile": "rise-words-1"

Each is opt-in and copied into the save, so a game keeps the rules it began with; a game started without
them, and every earlier save, is unchanged. Nothing new was added to the engine for this.

The local host (the Windows app) does this from edition 4.1: its setup screen asks the host for a new game
(`"new_game": true` beside `choices` on `/api/rise/preview`) and the host fills in whichever of the four
the player did not choose (`rise_campaigns.NEW_GAME_PROFILES`; the player may still pick an earlier needs
set, or none). A request without `new_game` is reviewed exactly as sent. The host's view then carries:

| Field | From |
| --- | --- |
| `view.settlement.actions[]` | `settlement_runtime.actions_for(state)`: the plain descriptions under a wording profile, otherwise the list as it always was |
| `view.settlement.clock` | `clock.of_settlement(state)`: the time now (`fulcrum-clock-1`); null without a clock |
| `view.settlement.provision.at_clock` | `clock.settlement_stamp(state, at)`: the time of the latest meal; null without a clock |
| `view.settlement.household` | `household_view.settlement_household(state, actor)`, as before: `stores`, the pack, and the `_text` words |

Every app should read the action list through `actions_for(state)` and never from `ACTIONS` directly.

## A saved game between devices (`fulcrum-carry-1`, 17 December 2026)

Module `runtime/save_carry.py`, settings in `data/save_carry.json`. For every kind of game (the first Rise,
dated starts, Rise on the living duchy): the engine never reads inside the save it carries.

The rule is Ian's (16 December 2026, LIVING_WORLD_DESIGN.md "Games between devices"): devices sync by hand or
by a per-device auto-sync setting; the newest dated save takes precedence and the player is offered the other
copy as a second save. On 16 December 2026 (9:10 PM Halifax) he confirmed that "newest" is the real date and time of the last
save. The engine's part is below. Accounts, the server, the sync button and the auto-sync setting are the
apps'. The engine uses no network and no secret.

**A save is a set of named parts**: `{part name: bytes}`, whatever the app keeps for one game. The local host
keeps a record and, for the living duchy, the engine's game file, so its parts are `record.json` and
`game.json.gz`. A web app that keeps a game as one stored document has one part. `read_parts(folder or
{name: path})` and `write_parts(parts, folder)` are helpers for files on disk. Part names use letters, digits,
dot, dash and underscore.

**The identity card** (`fulcrum-save-identity-1`) is kept by the app beside the game, whole.

| Call | When | Gives |
|---|---|---|
| `new_identity(now=None, device='')` | a game is created, or an older save first meets syncing | a new card: its own playthrough, game and copy ids |
| `stamp(card, parts, saved_at=None, progress_seconds=None)` | at every save (or at least before packing, with the save's real time) | the card with the date, the save count and the save's fingerprint. Stamping unchanged content changes nothing |
| `received(card, device='')` | a packed game has been unpacked on another device | the same game with a copy id of its own |
| `second_save(card, existing_second_saves, device=None)` | the player keeps the copy that lost | a card for a game of its own in the same playthrough (new game id, same playthrough id, same date), or `None` when the playthrough is at its limit |

Dates are real time in UTC, whole seconds, from the device's clock unless the app passes one.
`progress_seconds` is the game's own elapsed seconds (`clock_now(game)['elapsed_seconds']`, or the first
Rise's elapsed seconds); it is carried and shown, and decides nothing under the adopted rule.

**One checked file.**

- `pack(parts, card, name='', kind='', edition='', packed_at=None)` gives the file's bytes. The card must have
  been stamped for exactly these parts, so a card cannot travel with a save it does not describe.
  `pack_file(path, parts, card, ...)` writes it. Suggested file ending: `.worldloom-save` (Claude's choice).
- `unpack(file bytes)` checks everything and gives `(summary, parts)`. `inspect(file bytes)` runs the same
  check and gives only the summary. `unpack_file(path)` reads from disk.
- A file is refused with a `CarryError` (`code`, `text` for the player, `detail` for a log) when it is not a
  WorldLoom saved game (`foreign`), when any byte of the save or its card is not what the file says it
  should be (`damaged`), when it was written in a newer format (`too_new`), or when it claims an impossible
  size (`too_large`). Nothing is taken from a refused file.
- The check finds damage in transit or storage. It is not a lock: it cannot prove who made a file, and a
  person who edits a save and packs it again produces a valid file. Who may send a file is the account
  server's matter.

**Two copies.** `compare(mine, theirs)` takes two stamped cards and changes nothing. `mine` is the copy on
this device, `theirs` the one that arrived (read its card with `inspect` before deciding to unpack).

| `relation` | Meaning | `take` | `offer_second_save` |
|---|---|---|---|
| `same` | both hold the same save | null | false |
| `ahead` / `behind` | one copy is the other played further | the further one | false |
| `different-paths` | each holds play the other lacks: a clash | the one saved most recently | true |
| `different-games` | not the same game (or a game and its second save) | null | false |

What the app does with the answer: on `take: "theirs"` it unpacks the file and replaces its copy (calling
`received`); on `take: "mine"` it sends its own packed copy the other way; when `offer_second_save` is true
it first offers the player the copy that is about to be replaced, and on yes stores it under the card from
`second_save`. `reason` is a sentence for the player; `decided_by` says what settled it.

**Settings (`data/save_carry.json`), and whose they are.**

- `newest_by: "saved_at"`: Ian's choice, 16 December 2026, 9:10 PM Halifax (card "Real date last saved").
- `second_saves_per_playthrough: 3`: Ian's choice, 16 December 2026, 9:25 PM Halifax (card "Up to 3"). When a
  playthrough is full the app asks the player which second save to replace, or to let the copy go.
- `continued_copy_is_taken: true`: Claude's reading, for Ian's review. When one copy is simply the other
  played further, it is taken whatever the dates say and no second save is offered, because nothing in the
  shorter copy is missing from the longer one. A device with a wrong clock therefore cannot roll a game back.
- Two different paths saved in the very same second: the copy saved more often is taken, and if that is equal
  too, a fixed arbitrary order is used, so both devices always reach the same answer. Claude's.
- A card remembers its last 200 saves (Claude's number). Two copies whose common point is older than that are
  treated as a clash, which is the safe side: a second save is offered.
- Size limits (64 parts, 512 MB a part, 1 GB in all) are protection against bad files. Claude's numbers.

**Older saves.** Nothing in a save changes. A game made before this has no card; `new_identity` gives it one
the first time it is synced. Two devices that each hold such a game from before syncing existed get two
different cards, so they are two games and both are kept.

**Not built here.** The engine does not yet stamp or pack by itself when a game is saved: the app calls it.
The local host and Emergent's server do not call it yet.
