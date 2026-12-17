# Note for the apps: stores on the household sheet, and the pack rule

Batch 3 task K, 16 December 2026. Engine branch `claude/project-thread-ajb9cr` (Fulcrum-Engine),
for edition 4.1. Everything here is an addition: nothing an app reads today changed name, type or meaning.

## 1. Household sheet (`fulcrum-household-1`): show what the household holds

New field `stores` on the sheet, in both Rises:

- `stores.site_name`: where the stores are (first Rise; null in the living duchy).
- `stores.founder_here`: whether the player's character stands at the stores (first Rise).
- `stores.items[]`: `material`, `quantity`, `unit`, `text` (show this), `free`, and `set_aside[]`
  (`why_text`, `text`): the part kept as seed or in use for work under way.
- `stores.carried[]`: what a member carries in a pack: `by_name`, `here`, `food_limit`, `items[]`.
  Empty unless the game uses the pack rule below.

Show the values as given. Do not add or subtract in the app: `free` is already worked out.

## 2. Age and job in the first Rise

`members[].age` and `.job` stay null in the first Rise, because that campaign keeps no such record.
`sections.age` and `sections.job` now carry `available: false` and a `note`. Show the note where the
value would be, as for health, skills and animals.

## 3. The pack rule (`rise-needs-4`), the designer's choice of 16 December 2026

Start a first Rise with `needs_profile: "rise-needs-4"` to get it. Games started with `rise-needs-3`
or earlier are unchanged.

- One new action, `pack_food` ("Pack food"). It is in the action list of every first Rise and is
  refused in games without the rule, like the other rule-bound actions.
- "Feed your household" now also works away from the stores, from the pack.
- Results can now read "…and you put them in your pack" and "You put the N grain portion(s) you
  carried into your stores." These are the engine's words; show them as given.
- The reasons data set (`fulcrum-reasons-1`) has two new codes, `fed.pack` and `packed`, and
  `walked.alone` can carry one more line. No app change is needed if lines are shown as given.

Details: `docs/engine/RISE_WORLD_API.md` ("Household sheet"), `docs/engine/APP_CONTRACT.md`,
`docs/engine/NEEDS_AND_RELIEF_RULES.md` ("R00 profile rise-needs-4").
