# What the engine promises the apps

14 December 2026. Written against Fulcrum Engine `main` at release 3.5.9.10. No behaviour changed to write it.

This is the one page for whoever builds an app on the Fulcrum Engine (today: Emergent's web app and phone
app, and the local app). It lists every data set the apps read, what is in each, which games have it, and
what the engine will and will not change. The longer descriptions, with the meaning of every value, stay in
[RISE_WORLD_API.md](RISE_WORLD_API.md); this page is the promise and that page is the manual.

A test keeps the promise honest. `FulcrumEngine/tests/test_app_contract.py` plays fixed games, reads every
data set below, and compares each field's name and type with the stored list
`FulcrumEngine/tests/app_contract_shapes.json`. If a field is renamed, removed, added or changes type, the
engine's own test suite fails before anything is released.

## The five promises

1. **A published field keeps its name, its type and its meaning.** The engine never edits a data set that
   an app already reads.
2. **A change gets a new version name, never an edit.** If the household sheet ever needs a different form,
   it is published as `fulcrum-household-2` beside `fulcrum-household-1`, and the old one keeps working.
   The same holds for `fulcrum-people-1`, `fulcrum-clock-1`, the clock rules `clock-1` and the living
   duchy's rules `rise-world-2`. An app can check the `schema` field and know exactly what it has.
3. **Fields may be added.** A new field can appear in an existing data set. An app must ignore fields it
   does not know. Every addition is written into this page and the stored list in the same change.
4. **"Not available" is always said plainly.** The engine never leaves a field out, and never sends an
   empty list to mean "this game has no such thing". See the next section.
5. **The engine decides, the app shows.** Every data set here is a view: reading it changes nothing and
   decides nothing, and it holds only what the player's character can know. An app shows the values as
   given and works nothing out for itself. All quantities are whole base units (grams, millilitres,
   pieces, farthings, seconds); where the engine also gives a ready-to-show text, show that.

## What "not available" looks like

| The engine sends | It means | The app should |
| --- | --- | --- |
| `sections.<name>` = `{"available": false, "note": "..."}` | this game's rules have no such thing (for example, the first Rise has no animals) | show the `note`, not an empty list |
| a field that is `null` | there is no value: no clock in this game, no coin, no due date, a narrator's line with no speaker | show nothing, or a dash |
| an empty list `[]` with its section `available: true` | the thing exists in this game and there are none right now (no debts, no animals yet) | show "none" |
| a field marked "only on some entries" below | it belongs to one kind of entry (a grant has `rights`, a debt has `owed_seconds`) | read it only for that `kind` |

Old saves follow the same rule. A save made before a kind of record existed gives the view with what it
has: the missing part is `null` or marked not available. Nothing is invented for it.

## Which game has what

There are three kinds of game. The web and phone apps play the first one today.

| Data set | First Rise (Elin, Oren, the clearing) | Dated starts (1415 and others) | Rise on the living duchy |
| --- | --- | --- | --- |
| Household sheet `fulcrum-household-1` | yes | with `retinue-1` (see the note below) | yes |
| People `fulcrum-people-1` | yes | yes, with fewer records | yes, since edition 4.2 (`people_sheet(game)`, see below) |
| Clock `fulcrum-clock-1` | only if the game was started with `clock_profile: "clock-1"` | only if the game was started with `clock_profile: "clock-2"` (see the note below) | always |
| Receipts with speaker lines | yes | no | no |
| Latest provision | yes | no | no |
| Conversation timing | yes | with `clock-2` | no |
| Reasons `fulcrum-reasons-1` ("Why did that happen?") | yes | not yet | yes |
| Household, people here, map, market, council, what happened, carrier, command receipt, free text | no | no | yes |
| Reader status `fulcrum-reader-status-1` (AI on or off, and why) | yes | yes | yes |

**Clock in dated starts (the designer's rules, 13 and 14 December 2026; added 14 December).** A dated start
has the clock when the app sends `"clock_profile": "clock-2"` in the character choice when the game is
created, beside `opening_id`. It gives the same `fulcrum-clock-1` stamps and readings: `clock.of_game(state)`
for the time now, `clock` and `began_clock` on each scene action's `outcome`, the conversation timing fields,
and real times in the people data. Speech takes 2 seconds a word; other actions take 2, 4 or 6 seconds by
size; walking keeps its length. Each opening in the start options carries `clock_profiles` with the lengths
the clock would give, to show before the game is created. A dated start created without the choice has no
clock: those fields are `null`, or absent on results, exactly as before. The 06:00 opening hour is the designer's choice (14 December 2026). So is which action has which size.
If he changes either, that is a new profile name for
new games, and games already begun keep the rules in their save.

**Household sheet in dated starts (the designer's rule, 13 December 2026).** A character in a dated start
is to have the household sheet when they are part of someone's household or retinue, when they start a
household, or when they join one. A character in none of these has no sheet. What a retinue household is
depends on the campaign, and a member of someone else's retinue sees only what that character knows of it,
not everything its head owns. Built on 16 December 2026 as the opt-in profile `retinue-1` (see "Household sheet in dated starts" below): it uses the same `fulcrum-household-1` form, with `campaign` saying which game it is, so an app that shows the sheet for the first Rise needs no new screen.

## The data sets

Each heading gives the name the test uses for it. Field lists use `[]` for "each entry of a list". Types:
text, whole number, decimal number, true/false, list, object, table (an object whose keys are data, such as
one entry per material), or null.

### Clock stamp and clock reading (`fulcrum-clock-1`)

Module `clock.py`. One form for the time of day, used everywhere.

- **clock stamp**, beside any dated entry: `day` (0 is the first day), `hour`, `minute`, `second` (whole
  numbers), `text` ("HH:MM"), `text_seconds` ("HH:MM:SS"), `part` (`morning`, `afternoon`, `evening` or
  `night`: a name only, no rule acts on it).
- **clock reading**, a view's `clock` (the time now): the stamp plus `schema` (`fulcrum-clock-1`), `profile`
  (`clock-1` in the first Rise, `living-world` in the living duchy), `elapsed_seconds` and `second_of_day`.
- **clock now**: `clock.of_settlement(state)` in the first Rise, `rise_world.clock_now(game)` in the living
  duchy. In a first Rise started without the clock the whole value is `null`, and so is every stamp.

To get the clock in the first Rise the app must send `"clock_profile": "clock-1"` in the setup choices when
the game is created. A game started without it can never gain a clock later.

**Replies when spoken to (added 15 December 2026).** A first Rise started with `"reply_profile":
"rise-replies-1"` adds a `reply` object (`speaker`, `speaker_name`, `text`, `receipt_id`, `profile`) to the
result of speaking to Steward Elin or Oren, and a receipt with the same words. Without the setup choice
nothing is added: no existing field changes. With `"rise-replies-2"` the object also has `parts[]`
(`kind`, `text`, and `topic` or `pointer`). Details: `RISE_WORLD_API.md`, "Prewritten replies".

**Plain words (added 16 December 2026).** A first Rise started with `"wording_profile": "rise-words-1"`
keeps every field and shape as it is and changes only words: the descriptions in the action list, the text
of new results, and the message of a refused attempt, which now gives the reason itself (the same sentence
as the refusal's `why.because`). Without the setup choice nothing changes. Details: `RISE_WORLD_API.md`,
"Plain words".

### Household sheet (`fulcrum-household-1`)

Module `household_view.py`: `settlement_household(state, actor)` in the first Rise (the local host passes it
on as `view.settlement.household`), `rise_world.household_sheet(game)` in the living duchy.

- Top: `schema`, `campaign` (`rise-settlement` or `rise-world`), `name`, `elapsed_seconds`, `clock` (clock
  reading or null), `members[]`, `sections`, `ledger`, `animals[]`, and `stores` (added 16 December 2026,
  for 4.1).
- `members[]`: `id`, `name`, `player`, `here`, `age`, `job`, `needs`, `health`, `stats`, `skills`.
  - First Rise: `age`, `job`, `health`, `stats`, `skills` are null (no such rules; `sections.age` and
    `sections.job` carry the reason for the first two). `needs` is
    `{hungry, tired, soaked, soaked_seconds_left, work_seconds_since_rest, work_seconds_limit}`, or null for
    a member who is not with the founder or in a game without needs rules.
  - Living duchy: `age` and `job` given; `needs` is `{yesterday, days_starving}`; `health` is
    `{state, injuries[]}` with each injury `{where, severity, healing, days_since}`; `stats` and `skills`
    are tables of whole numbers, 0 to 100.
- `sections`: `health`, `skills`, `ledger`, `animals`, and (added 16 December 2026, for 4.1) `stores`,
  `age`, `job`, each `{available, note}`. In the first Rise `age` and `job` are not available, with a note
  to show beside the empty fields.
- `stores` (added 16 December 2026, for 4.1): what the household holds. `site`, `site_name`, `founder_here`
  (all null in the living duchy), `items[]`, `carried[]`.
  - `items[]`: `material`, `quantity`, `unit`, `text`, `free`, and `set_aside[]`, each `why` (`seed` or
    `work`), `why_text`, `quantity`, `text`.
  - `carried[]`: `by`, `by_name`, `here`, `food_limit`, `items[]` (as above). Filled only in a first Rise
    started with the pack rule `rise-needs-4`; otherwise an empty list.
- `ledger.money`: `{coins, text}`, or null in the first Rise (no coin).
- `ledger.debts[]`: always `id`, `kind`, `status`, `to`, `to_name`.
  - First Rise: also `for` (`{material, quantity, unit}`), `owed_seconds`, `done_seconds`, `left_seconds`,
    `since_seconds`, `since_clock`, `due_seconds` (or null), `due_clock` (or null).
  - Living duchy: also `owed_text`, and `owed_coins` (credit with the carrier) or `owed_barley_g` (wages).
- `ledger.entries[]` and `ledger.entries_total`: always `id`, `at_seconds`, `at_clock`, `direction`,
  `material`, `quantity`, `with`, `with_name`, `why`. First Rise adds `unit`; the living duchy adds `day`
  and `text`.
- `animals[]`: `{kind, count, adults, young}`. Always empty in the first Rise, with
  `sections.animals.available` false.

- **Plain words beside the codes (`view-words-1`, added 17 December 2026 for the phone's Household
  screen).** `ledger.debts[]` gains `kind_text` and `status_text`, and `ledger.entries[]` gains
  `direction_text`: the same value as `kind`, `status` and `direction` in words a player can read
  ("Footpath upkeep", "Worked off", "Came in"). The codes are unchanged. The words come from
  `data/view_words.json`; a code with no entry there is given with its underscores turned to spaces, never
  blank. An app should show the `_text` field and keep the code for its own logic. All of the wording is
  Claude's, listed in that file for the designer to review; changing a wording there is not a change of
  shape.

### Household sheet in dated starts (`fulcrum-household-1`, since the opt-in profile `retinue-1`)

Module `retinue.py`: `household_sheet(state, actor)`. It returns null when the character is in no retinue and
keeps no household, or when the game was started without `retinue_profile`. Otherwise it is the same field set
as above with `campaign` `core`, and these additions (allowed under rule 1):

- `household_kind`: `retinue` or `own`.
- `keep`: null for an own household; for a retinue member `{organisation, organisation_name, post,
  year_of_service, wage_farthings_per_day, food, gear, coin_known}` (`coin_known` is null until the character
  is shown or told).
- `not_known[]`: plain names of the parts the character does not know, and `not_known_text` ("not known").
  An app shows these words for those parts and never an empty list as if it were a fact.
- `members[]` lists the character and only the members they have met. `age`, `needs`, `health` and `stats`
  are null (no such rules in dated starts); `skills` is given for the character alone.
- `ledger.debts[]` may hold `kind` `wages` with `owed_farthings` and `owed_text` (wages owed to the character).

The actions are `retinue.options(state, actor)` and `retinue.execute(world, event_id, actor, action, ref)`
with `action.kind` `retinue_action` and `action.do` one of `ask_to_join`, `wait`, `draw_pay`,
`start_household`. Each result has `outcome` (`summary`, `lines[]`, `kind`, `status`, `elapsed_seconds`,
`elapsed_total`, and `clock` and `began_clock` in a clocked game). Opening options list the available
profiles under `retinue_profiles`.

### People (`fulcrum-people-1`)

Module `people_view.py`: `people(state, actor)`. The local host passes it on as `view.people`.

- Top: `schema`, `campaign` (`rise-settlement` or `core` for dated starts), `actor`, `elapsed_seconds`,
  `clock` (clock reading or null), `sections` (`known`, `obligations`, `relationship`, each
  `{available, note}`), `people[]`.
- `people[]`: `id`, `name`, `role` (text or null), `in_household`, `here` (true/false; null in dated
  starts), `first_met_seconds`, `first_met_sequence`, `first_met_at_start`, `first_met_how`,
  `first_met_clock`, `relationship`, `known[]`, `known_total`, `said_to[]`, `obligations[]`.
- `known[]`: `id`, `text`, `source` (`told`, `seen`, `reported`), `kind` (`words`, `deed`, `record`), `from`,
  `from_name`, `at_seconds`, `at_sequence`, `at_start`, `at_clock`, `times`, `last_at_seconds`,
  `last_at_sequence`, `last_at_clock`.
- `said_to[]`: `id`, `text`, `at_seconds`, `at_sequence`, `at_clock`.
- `obligations[]`: always `id`, `kind`, `direction`, `status`, `open`, `to`, `to_name`, `since_seconds`,
  `since_clock`, `due_seconds`, `due_clock`. By kind: a debt (`footpath_upkeep`, `labour`) adds `for`,
  `owed_seconds`, `done_seconds`, `left_seconds`; a `grant` adds `site`, `rights[]`, `suspended_rights[]`;
  an `offer` adds `terms` and `since_sequence`.
- `relationship` (standing rule `rise-standing-1`, adopted by the designer on 13 December 2026, in edition
  4.0): in the first Rise with its needs rules it is an object `{profile, standing, label, min, max,
  events[]}`, where `standing` is a whole number from -100 to 100, `label` is `cold`, `neutral`, `friendly`
  or `close`, and each event is `{id, at_seconds, at_clock, event, change, standing_after}`. Elsewhere (dated
  starts, a first Rise without needs rules) it stays null with `sections.relationship.available` false. This
  is the planned filling of a field promised as "null until there is a rule", so it keeps the name
  `fulcrum-people-1`. An app must treat a null here as "not recorded".
- Since edition 4.0 an obligation's `since_seconds` is always a whole number in the first Rise: agreements
  made by talking (the founding grant, Oren's agreement to move) now carry the time of that talk.

- **Plain words beside the codes (`view-words-1`, added 17 December 2026 for the phone's People screen).**
  `people[]` gains `first_met_how_text`; each obligation gains `kind_text`, `status_text` and
  `direction_text`, and a `grant` also gains `rights_text[]` and `suspended_rights_text[]` (one entry for each
  entry of `rights` and `suspended_rights`, in the same order); each relationship event gains `event_text`
  ("Lent you grain"). The codes are unchanged, and the rule is the same as for the household sheet above.

### Receipts with speaker lines (first Rise)

Module `household_view.py`.

- **receipts**: `settlement_receipts(state, actor)`, oldest first. Each has `id`, `text`, `recorded_at`,
  `elapsed_seconds`, `clock` (clock stamp or null) and `lines[]`. Each line is `text`, `speaker` (`elin`,
  `oren`, or null for the narrator), `speaker_name` (or null) and `kind` (`reported`, `deed` or
  `narration`). The lines joined by one space are exactly `text`.
- **receipts as stored**: the same receipts as they sit in the save, which the local host passes on as
  `view.settlement.receipts`: `text`, `recorded_at`, `elapsed_seconds`, and `lines[]` only on receipts where
  a named character speaks or acts. A receipt without `lines` is one narration line.

Since edition 4.0 each new first-Rise receipt also carries `site` (text: the place the character was in
when it was recorded) and, on an arrival or a look round, `about_site: true`. Both are display only. Older
receipts do not have them. The places the character knows are published as their own data set,
`fulcrum-places-1` (module `place_view.py`), described in `RISE_WORLD_API.md` under "Places view and
readable scenes".

Since edition 4.1 each new first-Rise receipt also carries `why`: the reason the engine recorded when it
decided the result. It has `code` (text), `by` (the character whose decision it was, or null) and `facts` (a
table of plain values: whole numbers, true/false or text). It holds only what the receipt's reader could
know. An app should not show `why` itself: the reasons data set below turns it into sentences. Older
receipts do not have it.

### Reasons: "Why did that happen?" (`fulcrum-reasons-1`)

Module `reasons.py`. For every result a player sees, the reason the engine recorded when it decided it. An
app shows it when the player taps a result. It is the proof that the engine decided, not AI: reading it
changes nothing, and nothing in it is written after the fact by a narrator.

- **reasons** (first Rise): `reasons.settlement_reasons(state, actor, limit=None)`. One entry for each receipt
  and each conversation the character took part in, oldest first. `reasons.settlement_reason(state, actor,
  result_id)` gives one.
- **reasons** (living duchy): `reasons.world_reasons(game, limit=None)`. One entry for each command, followed
  by one for each attempt inside a free-text command.
- **reason for a refusal** (first Rise): an attempt the engine refuses saves nothing, so its reason travels
  with the refusal: the error raised by `settlement_runtime.execute` carries `.why`, one entry. The refusal's
  own message is unchanged.

The view is `schema`, `campaign` (`rise-settlement` or `rise-world`), `chance_shown`, `results_total` and
`results[]`. Each entry is:

- `result_id` (text; the receipt's id, `conversation:<request id>`, the command's request id, or
  `<request id>:attempt:<number>`; null on a refusal), `kind` (`receipt`, `conversation`, `command`,
  `attempt` or `refusal`), `result_text` (the result as the player saw it, word for word), `at_seconds` and
  `clock` (clock stamp, clock reading, or null).
- `recorded` (true/false). **False means no reason was recorded**, and `note` then says so in plain words:
  the result comes from a save made before reasons were kept, or the engine keeps none for that kind of
  result. An app must show the note, never an empty panel.
- `decided_by`: `kind` is `you` (the player's own choice, which the engine checked was possible), `rule` (the
  campaign's rules settled it) or `character` (a named character decided by their own rule: `id` and `name`
  say who). Null when not recorded.
- `because[]`: plain sentences, in order. These are the reason.
- `chance`: see below. Null when not recorded.
- `rule`: the named rule profiles the game runs under, or null.

**Only what the character could know.** A reason holds the player's own situation, the rules they live
under, what they could see, and what another character told them. Another character's stores and unspoken
reasons are never recorded in it. Where a character kept their reasons to themselves the entry says so
("He did not tell you his reasons"). A refusal whose cause concerns someone else's stores or plans is not
explained (`recorded: false`).

**Chance (the designer's rule of 14 December 2026: words only).** The test calls this the reasons chance line. `chance` is `involved` (true, false, or
null when the player is not to be told), `shown` (the form in force), `text` (one sentence, or null), `band`
(a word for how likely the thing that happened was, or null), and `chance_percent`, `draw` and `mark` (whole
numbers, or null). Four forms are built: `words` (the designer's choice, in force, the same as his
rule for warnings), `quarters`, `numbers` and `none`. Only in `numbers` are `chance_percent`,
`draw` and `mark` filled. An app shows `text` and the sentences in `because`, and must not work odds out for
itself. The first Rise has no chance at all, and every entry there says so. Note for the app's builder: a
living-duchy command receipt's `result` still holds the engine's exact odds and draw for each contest, as it
always has. The designer chose words only, so do not show them.

### Latest provision (first Rise)

`household_view.latest_provision(state, household)`: `at`, `household`, `demand`, `delivered`, `deficit`
(whole numbers), or null before the first one. The newest is chosen by time, never by position.

### Conversation timing and conversation as shown (first Rise)

Module `communication_contract.py`.

- **conversation timing**, on the result of a spoken exchange: `elapsed_status` always. In a game with the
  clock it is `"clocked"` and comes with `elapsed_seconds` (when it began), `duration_seconds` (how long it
  took: 2 seconds a word) and `clock` (clock stamp). In a game without the clock those three are absent.
  This is the one place where a missing clock means absent fields instead of nulls; it was released that way
  in 3.5.9.10 and is kept.
- **conversation as shown** (`native.presentation`): `status`, `utterance`, `utterance_status`, `speaker`,
  `recipient`, `at`, `request_id`, `source_refs[]`, `committed_transfer` (null unless goods changed hands),
  `elapsed_status`, and the same three timing fields in a clocked game.

### Dated starts with the clock (`clock-2`, added 14 December 2026)

Modules `scene_actions.py`, `scene_setup.py`, `clock.py`. Only in a dated start created with
`clock_profile: "clock-2"`.

- **scene action outcome**, the `outcome` of a scene action's result: `summary`, `kind`, `elapsed_seconds`
  (how long it took), `elapsed_total`, `observations[]` as before, plus `clock` (clock stamp: when it ended)
  and `began_clock` (clock stamp: when it began; absent for a look that ran as a timed process). In a game
  without the clock the two stamps are absent, as the outcome was before.
- **clock now**: `clock.of_game(state)`, a clock reading with `profile` `clock-2`.
- **people**: the same `fulcrum-people-1` form, with `clock`, `at_seconds` and the `_clock` stamps filled.
- **start options: clock profiles of an opening**: on every entry of `playable_openings[]`, `clock_profiles`
  is a table with one entry per dated-start clock profile: `opens_at` ("HH:MM"), `seconds_per_word` and
  `action_seconds` (a table: seconds for each action id).

### Rise on the living duchy (`rise-world-2`)

Module `rise_world.py`. Only the local app reaches these today.

- **household** (`household(game)`): `name`, `members[]` (`id`, `name`, `age`, `job`, `health`, `player`,
  `away`), `food_days` (decimal number), `stock` (table of ready-to-show text), `seed` (table of grams),
  `fields[]` (`crop`, `area_m2`, `state`), `projects[]` (`type`, `status`, `labour_left_hours`, `needed`
  as a table of grams), `home` (text or null), `routine`, `at`, `day`, `hour`, `clock` (clock reading).
- **people here** (`people(game)`): `at`, `here[]` (`id`, `name`, `age`, `job`).
- **map** (`map_view(game)`): `side_km`, `you_are_at`, `home`, `settlements[]` (`id`, `name`, `level`, `x`,
  `y`, `road_hours_from_you`: decimal number, or null for the place the founder is in), `roads[]` (`from`,
  `to`, `km`, `hours`).
- **market** (`market(game)`): `carrier_of`, `goods` (a table: one `{quantity, price_each_kg_or_item}` per
  material). Where no carrier serves the place, the whole value is `{"carrier": null}`.
- **council** (`council(game)`): `leader` (text or null), `council[]` (names), `treasury` (farthings).
- **what happened** (`what_happened(game, since_day)`): a list, newest last. Each entry has `day`, `hour`,
  `kind`, `how` (`saw` or `told`), `text`, and on some entries `where`. Added 17 December 2026 (edition 4.2):
  every new entry has `seq` (its order number) and `at_seconds`; an entry that names people has `about[]`
  (each `[settlement id, person id]`); the founder's own words have `words` and `to` (`[settlement id,
  person id]`, or null when said to nobody in particular). Entries made before that date keep the form
  they had.
- **people** (`people_sheet(game, limit=None)`, added 17 December 2026 for edition 4.2): everyone the founder
  knows, in the `fulcrum-people-1` form described above, with `campaign` `rise-world`. It is built only from
  the founder's household and the "what happened" entries that name a person. Differences from the first
  Rise, all inside the promised form:
  - `people[].id` is `<person id>@<settlement id>`, because two settlements can use the same short id.
    Three fields are added: `local_id` (the id the "people here" list uses), `settlement` and
    `settlement_name` (where the founder knew them).
  - `known[]` entries are `reported` / `record` (a notice the founder saw or was told, the opening word of
    the steward) or `seen` / `deed` (an attempt the founder made on them, or one they took a hand in).
    `said_to[]` holds the founder's own words to them. Someone merely in sight is not listed.
  - `role` is `household`, or the person's work while they are in the founder's sight, else null. `here` is
    true or false, never where they went.
  - `relationship` is always an object. `standing` is the living world's own number for how that person
    regards the founder (-100 to 100, 0 for a stranger), `label` uses the word bands of `rise-standing-1`,
    and `events` is an empty list: the living world keeps no list of what changed the number, and
    `sections.relationship.note` says so.
  - `obligations` is always empty and `sections.obligations.available` is false: debts and wages here are
    between households and are on the household sheet.
  - Every time is the clock of the founder's home settlement; all `_clock` stamps are filled.
  - A game saved before this date lists the household and what the founder learns from then on, with a
    plain note in `sections.known.note`.
- **Starting a new game (17 December 2026, edition 4.2).** `rise_world.NEW_GAME_PROFILE` (`rise-world-3`) is
  the profile an app should pass as `profile` when it starts a new living-duchy game. It is `rise-world-2`
  where people remember the founder between visits to their settlement (the designer's answer of
  17 December 2026). No data set changes form. The engine's default for a game that names no profile stays
  `rise-world-2`, and games already begun keep the profile they were started with.
- **carrier** (`carrier_context(game)`): `here`, `when` (a sentence for the player), `stock` (table),
  `ledger` (the carrier's own tables: `opening`, `from_settlements`, `to_settlements`, `imported`,
  `exported`), `pays_percent` (table).
- **command receipt** (`command(game, request_id, verb, ...)`): `request_id`, `verb`, `args`, `committed`,
  `result`, `day`, `digest`, `began` and `clock` (clock readings: when the command started and ended).
  `args` is what the app sent. `result` depends on the verb:
  - **wait result**: `hours_passed`, `interrupted_by[]`, `learned[]` (entries in the what-happened form).
  - **free text not played** (the engine asks, warns or refuses; nothing happened): `status` (`clarify`,
    `confirm` or `rejected`), `committed` false, `request_id`, `question`, `questions[]`, `warnings[]`,
    `actions[]` (the engine's reading: `n`, `verb`, `what`, `target`, `instrument`, `hours`, `status`),
    `speech[]`, `hopes[]`.
  - **free text played**: `committed` true, `request_id`, `actor`, `at`, `attempts[]` (`verb`, `what`,
    `target`, `instrument`, `hours`, `status`, `reason`, `facts[]`), `said[]`, `hopes[]`, `rules` (which
    free-text rules were in force).

### A saved game between devices (`fulcrum-carry-1`, added 17 December 2026)

Module `save_carry.py`. For any kind of game. The engine knows no account and no network: the app moves the
file and acts on the answers. The calls are described in RISE_WORLD_API.md ("A saved game between devices").

- **saved-game identity** (`fulcrum-save-identity-1`; from `new_identity`, `stamp`, `received`,
  `second_save`): `schema`, `playthrough_id`, `game_id`, `copy_id` (32 letters and digits each), `device`
  (the name the app gave, for showing only), `created_at` (real date and time, UTC, as
  `2026-12-17T01:08:27Z`), `revision` (how many times this game has been saved with new content; 0 before
  the first stamp), `saved_at` (the real date and time of the last save, or null before the first stamp),
  `progress_seconds` (how far the game's own clock has run, if the app said; else null), `content` (the
  fingerprint of the save the card describes, or null before the first stamp), `history[]` (fingerprints of
  earlier saves, oldest first), `second_save_of` (null, or `game_id`, `copy_id`, `revision`, `content` of the
  game it parted from). An app stores the card whole beside the game and hands it back whole.
- **packed save summary** (`inspect(file)` and the first value of `unpack(file)`): `schema`, `name`, `kind`,
  `edition` (text the packing app supplied), `packed_at`, `identity` (the card), `parts[]` (`name`, `bytes`).
- **copy comparison** (`compare(mine, theirs)`): `schema`, `relation` (`same`, `ahead`, `behind`,
  `different-paths`, `different-games`), `take` (`mine`, `theirs`, or null when there is nothing to choose),
  `offer_second_save` (true when the copy not taken holds play the other lacks), `decided_by` (`identity`,
  `fingerprint`, `continuation`, `saved_at`, `progress`, `revision`), `reason` (a sentence for the player),
  `mine` and `theirs` (each `copy_id`, `device`, `saved_at`, `revision`, `progress_seconds`).
- **A refused file** is a `CarryError` with `code` (`foreign`, `damaged`, `too_new`, `too_large`), `text`
  (a sentence for the player) and `detail` (for a log). Nothing is unpacked from a refused file.

### Reader status: is the AI on? (`fulcrum-reader-status-1`, added 17 December 2026)

Module `reader_status.py`, call `status(...)`. For any kind of game. It reads nothing from the game and
changes nothing; the app asks for it before the player's next line and after each line read. **A game is
always fully playable with the AI off** (`tests/test_ai_off.py` holds the engine to that), and the status
says so in `playable` and `play_text`. The engine knows no account: an app that counts an account's monthly
turns hands the count in and gets it back with the notice to show. The calls are described in
RISE_WORLD_API.md ("Reader status").

- **reader status**: `schema`, `ai` (`on` or `off`: whether the next line goes to the AI reader), `reason`
  (`ready`, `reader_off`, `turns_spent`, `model_not_reviewed`, `credential_unavailable`, `budget_spent`),
  `reason_text` (a sentence for the player), `next_reader` (`claude` or `rules`), `model` (text or null),
  `requests` (null, or the limit kept on this device: `limit`, `used`, `left`), `turns` (null, or what the
  app counted for the account: `left`, `allowance` (or null), `renews` (a short text such as "1 January",
  or null)), `last_line` (null before any line, or who read the last line: `reader` (`claude` or `rules`),
  `reason` (the reader's code), `reason_text` (a sentence for the player), `model` (or null)), `playable`
  (always true), `play_text` (a sentence for the player), `notice` (null, or something to tell the player
  once: `key`, `level` (`low` or `out`), `text`).
- **Showing a notice once.** `notice.key` (`low-50`, `low-10`, `out`, `device-out`) names the notice. The app
  shows each key once in an allowance month and remembers that itself. When the player is told is the
  designer's choice of 17 December 2026: at 50 and at 10 turns left, and at 0 (data file `reader_status.json`).
- New `reason` codes can appear, as new reader codes can in `last_line.reason`; show `reason_text`.

## What is not promised

- **The local host's own wrapping.** `view.settlement`, `view.scene`, the Chronicle areas and the host's
  result envelope are built in the app repository (`WorldWard/rise_campaigns.py`, `gameplay_views.py`,
  `history_views.py`). The engine promises what it hands the host, listed above; the host's own fields
  belong to the app's side.
- **The inside of a save file.** Apps read views, never the save. The packed file of `fulcrum-carry-1` is made and
  opened only by the engine's calls; its inner layout may change under a new format number.
- **The wording of sentences.** `text`, `note`, `when` and `question` are the engine's own words and may be
  improved. An app must not search them for meaning; the structured fields carry the facts.
- **Which ids, materials, jobs or kinds exist.** New materials, verbs, obligation kinds and what-happened
  kinds can appear. An app should show an unknown one plainly, not fail.
- **`args`, `rules` and an offer's `terms`.** The test checks they are present, not what is inside them.

## What the test covers, and what it does not

The test plays the first Rise twice (with and without the clock): the grant, a talk with Oren, a food
shortfall, Oren's deal, Elin's relief, a meal and an hour of work owed. It opens the 1415 quay start, once without the clock and once with `clock-2` (a look and a request to the worker). It plays
the living duchy for a day and a half: a refused night-time request, a morning's gathering, a day's wait, and
a walk to the nearest village, where it also reads the sheet for that village's households so that animals
are covered.

Three records cannot be reached in a short game and are written by hand in the form the rules write them,
then read through the same view: a debt to the carrier, wages owed, and an injury.

The reasons are read in each of those games, for a refusal, and for a save with its reasons taken out
(as a save from before edition 4.1 looks). The chance line is read in all four forms. The reasons' own
test (`tests/test_reasons.py`) plays three full days of the first Rise and a contest on the living duchy.

Not exercised, and described from the code only: an `offer` obligation and a `move_to_camp` obligation in
the people view; the facts of free-text verbs other than gathering; the contents of `said`, `hopes`,
`speech` and `warnings`; `market` where no carrier calls. The stored list shows exactly what was seen.

The test checks names and types. It does not check that a value is right; the rules' own tests do that.

## When a data set has to change

1. **Adding a field:** allowed. Add it, describe it here and in RISE_WORLD_API.md, and rewrite the stored
   list with `python3 -B FulcrumEngine/tests/test_app_contract.py --write`. Review the difference in the
   stored list before committing: it should show only the addition.
2. **Renaming, removing, retyping or changing the meaning of a field:** not allowed in place. Publish a new
   version name beside the old one, keep the old one working, add the new one to this page and to the test,
   and tell the app's builder which to move to.
3. **A new rule profile** (for example `clock-2`): the old profile keeps its meaning for games started with
   it. The form of the data does not change with the profile.
