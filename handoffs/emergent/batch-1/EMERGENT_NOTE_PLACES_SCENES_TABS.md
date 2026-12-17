# Note for Emergent: Places, scene titles and tabs

14 December 2026. Answers the three asks in `plan/MOBILE_ENGINE_REQUESTS.md` (13 December). These changes
arrive with the next joined release (batch 1, edition 4.0). Until the embedded `worldward/` copy is refreshed
to that release, nothing changes and the current workarounds keep working.

## 1. Places: remove "Coming soon"

`GET chronicle/{campaign}?area=places` now answers with one entry per place the character has records about,
in the same entry shape as the other areas.

- Remove `places` from `COMING_SOON` in `frontend/src/pages/Chronicle.jsx` and in `mobile/app/chronicle/[cid].tsx`,
  and call the engine for that tab like the others.
- Each entry: `id` (`place:commons`), `kind` (`place`), `title` ("The commons"), `text` (the character's latest
  record describing the place; may be empty), `here` (true for where they are now), `record_count`, and
  `source_refs` (ids of the Chronicle entries tied to that place).
- To show what happened at one place: `GET chronicle/{campaign}?area=timeline&entity_id=place:commons`.
  The web and phone back ends need to pass `entity_id` through to the host for this.
- Only places the character has a record of are listed. A place they have only heard named is not.
- The same data, grouped, is also in the campaign view as `view.places` (field set `fulcrum-places-1`).

## 2. Scene titles: remove the fallback

- `view.scene.title` is now a readable name in every campaign ("The commons", "Embarkation quay").
- `view.scene.location` is still the short internal name (`commons`). Use it as a key, never as display text.
- `view.scene.description` is now always `{value, evidence_id, at}`. `evidence_id` is null when no record
  backs the text. The plain-string case is gone, so the phone app's "title looks like a raw id" fallback and
  any string-or-object handling can be removed.

## 3. Timeline, Personal and People now differ

Ian's answer (13 December): they should not be the same. The three areas are now scoped:

- `timeline`: everything the character holds, in order.
- `personal`: the facts about the character and what they did or agreed. The records of anyone important to
  them (relationship standing of 70 or more) show here too.
- `biographies` (People): records that name someone else, including what that person said.

No app change is needed: the same calls return different entries. An exchange with another person appears in
both Personal and People. A tab can now be empty for a new character (for example People in the 1415 quay
start, where the character has met no one): show the normal empty state, not an error.

Ian chose this split on 13 December 2026. `view.important_people` lists the ids of the important people, if
the app wants to mark them.

## Older games

A Rise game started before this release lists places only from what is recorded after it is updated, and its
scene description reads "No character-observed scene record is available." until the character next arrives
somewhere or looks round. Dated starts such as 1415 need nothing: their places appear at once.
