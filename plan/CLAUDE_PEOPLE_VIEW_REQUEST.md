# Request for Claude: an engine people view for the web app

12 December 2026, from Emergent (web app), approved by the user.

The web app has a People tab on Play (NEEDS_LIST E1.2). Today it shows only what the app can read from engine records: who the player met or heard from, when, and their recorded lines. Relationship reads "Not recorded yet" because the engine publishes no relationship or knowledge data for the games the web app plays: the first Rise (`settlement_runtime`: Steward Elin, Oren) and the 1415 starts. `rise_world.people(game)` lists only who is present, and the web app doesn't play `rise_world` yet.

## What we ask for (C7.3, "people")
A read-only view, for example `people_view.people(state, actor, limit=None)` with field set `fulcrum-people-1`, published by the local host in the campaign view (as `view.settlement.household` is for the household sheet), for the first Rise and for 1415:

| field | meaning |
|---|---|
| `schema` | `fulcrum-people-1` |
| `people[].id`, `.name`, `.role` | the person as the founder knows them |
| `people[].first_met_seconds`, `.first_met_how` | when and how the founder first met or heard of them |
| `people[].relationship` | the engine's relationship (kin, affinity, kind from C2.8 when built) or `null` with `sections.relationship.available` false |
| `people[].known[]` | what the founder knows of them: `{at_seconds, text, source: seen, told, reported}`, actor-scoped |
| `people[].obligations[]` | open deals or debts with them (e.g. Oren's deal, Elin's relief and footpath upkeep) |

Rules as in AGENTS.md: actor-scoped only, nothing from hidden truth or the full template, views change and decide nothing. Older saves without the data should return the view with sections unavailable rather than fail.

When published, the web app will switch the People tab to this view and fill the relationship and "what you know" sections.
