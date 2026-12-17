# Fulcrum living world design

Direction from the user, 1 December 2026:

1. **Real quantities.** Every resource has a real unit and amount. We know how
   many people a unit of grain feeds, and a part of a unit can be eaten.
2. **Recipes.** We know how much timber, stone and other material each structure,
   tool, weapon or piece of equipment needs.
3. **Living characters.** Every character has a routine, a life, a family, friends,
   a job and their own means of getting supplies.
4. **Free text.** Players write what their characters say and do in their own
   words. The game interprets it and writes out the scene. This reverses the
   earlier rule that words never become actions.
5. **Intent is not outcome.** What a player writes is what the character
   *attempts*. The world and other characters can intervene, the attempt can fail,
   and the result is whatever the rules produce. "I punch him in the mouth,
   sending his teeth flying" is an attempt to punch. Whether the punch is thrown,
   whether it lands and what it does are decided by the engine.

Decisions recorded on 1 December 2026:

- The quantities below are adopted as starting values.
- **Play-scale time:** long processes are compressed and yields scaled up so that
  play stays workable (see *Play scale*).
- Clear actions run immediately; unclear ones get one question; risky or
  irreversible ones are confirmed.
- **Death and lasting harm are possible, with warnings first.**
- **Contests use weighted, replayable chance.** Condition, skill, size, reach,
  equipment, position and surprise set the odds. One random draw per contest,
  derived from the world's state and the action's request id, decides it. The
  draw is recorded, and replays and retries give the same result, so nobody can
  reroll.

These rules stay in force: one authoritative Core world, conserved stock, actor-scoped
knowledge, atomic rejection, and replay without repeated effects. The engine decides
every outcome; AI may interpret words and write prose, never decide results.

The numbers below are **authored approximations** for play. They are plausible
pre-industrial figures, not historical calibration, and they are kept in data files
so they can be tuned without code changes.

---

## 1. Material model

### Units

All stock is a whole number in a base unit, so the Core keeps exact conservation:

| Kind | Base unit | Examples |
| --- | --- | --- |
| Mass | gram (g) | grain, flour, timber, clay, stone, iron, thatch |
| Count | piece | tools, weapons, stakes, arrows, animals |
| Volume (liquids) | millilitre (ml) | water, ale, milk |

Displays convert to sensible units (kg, tonnes). A "portion" or "bundle" is a
display convenience defined in grams, never a separate unit.

### Decimals and precision (C1.1, 1 December 2026)

Built on the engine branch; the finer-precision choice below is open for the user.

- **Declared precision.** Every material in `data/materials.json` declares its
  `precision`, the smallest amount the engine tracks. Stock is still a whole number
  of that amount, so conservation stays exact. Today every material keeps the
  precision it already had: grams for masses, millilitres for liquids, pieces for
  tools, animals and coins. The validator rejects a material without one, or with
  one that doesn't suit its kind.
- **Decimals everywhere.** Amounts are shown as exact decimals of a display unit,
  never rounded: 715 g is "0.715 kg", 500 ml is "0.5 l", 2,500,001 g is
  "2.500001 t". Views (`runtime/goods.py`) give each amount as base units, decimal
  text and unit, so the apps never do their own arithmetic.
- **Wear as fractions.** The wear on the tool in use, already tracked in seconds
  of use, is shown as a fraction of a whole item: two sickles with the one in use
  38% worn show as "1.62 pieces". A tool still breaks only when its working life
  is used up, and then one whole piece leaves stock, exactly as before. Building
  condition is shown the same way (0 to 1). Animals stay whole; they have no
  condition yet.
- **No change to the simulation.** Nothing here alters what people do or how much
  they eat; only how amounts are recorded and shown.

**Numbers set by Claude, for the user to review:** wear and condition shown to four
decimals (0.01%), cut down rather than rounded up.

**Precision underneath (user, 1 December 2026):** measurements are not fixed; they
can be taken from or added to in any quantity. The engine keeps grams, millilitres
and pieces underneath; a typed amount in any unit is turned into the nearest whole
base unit, and the difference is reported. `mg` stays declared but unused.

### Player-local measurement (user, 1 December 2026)

WorldLoom shows amounts in each player's own measurement system, and players can
change in their settings which unit is used for what, and what each unit is called,
including mixtures like the Canadian kilometres, feet, inches and pounds.
Built in `runtime/measures.py` with unit definitions and presets in
`data/measures.json`. Display and entry only: stock and outcomes are unchanged.

- **Units:** metric (mg to t, ml and l, mm to km, m², ha, km²), US customary,
  British imperial (stone, imperial pints and gallons, bushels), teaspoons,
  tablespoons and the 250 ml metric cup, dozens, acres and square feet. Every
  conversion uses the exact legal definition (1 lb = 453.59237 g, 1 in = 25.4 mm).
- **Player settings** (every part optional, kept by the app per player):
  - a **preset**: metric (default), Canadian everyday mix, US customary, British imperial;
  - the **units for each kind** of measure (mass, volume, count, length, area),
    several at once ("5 lb 3 oz", "5 ft 10 in"), and **size bands** (feet and inches
    under a kilometre, kilometres above);
  - **names** for any unit ("lbs" for lb, "klick" for km);
  - **custom units** of their own ("sack" = 50 kg);
  - **decimals** shown for conversions that aren't exact (default 2), and symbols
    ("5 lb") or names ("5 pounds").
- **Exactness:** an amount that converts exactly is shown exactly ("0.715 kg");
  one that doesn't (grams into pounds) is rounded for display only.
- **Entry:** players can type amounts in any unit of the right kind, by symbol,
  name, their own name or a custom unit; a bare number is read in their first unit.

**Presets set by Claude, for the user to review:**

| Preset | Weight | Liquids | Length | Area |
| --- | --- | --- | --- | --- |
| Metric (default) | kg, t from 1,000 kg | l | m, km from 1 km | m², ha from 1 ha |
| Canadian mix | lb and oz | ml, l from 1 l | ft and in, km from 1 km | acres |
| US customary | lb and oz, short tons from 2,000 lb | qt and fl oz, gal from 1 gal | ft and in, mi from 1 mi | sq ft, acres from 1 acre |
| British imperial | lb and oz, st and lb from 1 st, long tons | pints, gallons from 1 gal | yd and ft, mi from 1 mi | acres |

### Food and eating

| Food | Energy |
| --- | --- |
| Barley grain | 3,500 kcal per kg |
| Wheat grain | 3,300 kcal per kg |
| Oats | 3,800 kcal per kg |
| Dried peas or beans | 3,400 kcal per kg |
| Bread (from 1 kg flour) | about 1.4 kg of bread |

Daily need, by person:

| Person | kcal per day |
| --- | --- |
| Adult, heavy labour | 3,200 |
| Adult, ordinary work | 2,500 |
| Adult, resting or idle | 2,000 |
| Child (5 to 12) | 1,600 |
| Small child (under 5) | 1,100 |
| Elder | 2,000 |

- People eat at mealtimes (two meals a day by default). Each meal takes the grams
  needed for that person's share of the day's energy, so 1 kg of barley feeds one
  adult doing ordinary work for about 1.4 days. A small household doesn't use a
  whole sack at a meal; it uses exactly the grams it eats.
- **Hunger** is the day's energy received compared with need:
  - **Fed:** at least 90% of need.
  - **Hungry:** under 70%; work goes at three quarters of the normal pace.
  - **Weak:** under 50% for 2 days running; no heavy work.
- **Starving** (adopted, with warnings): after 5 days running under 50% of need,
  a person falls ill. They can do no work and need 100% of need for 3 days to
  recover. After 10 more days under 50% while ill, they die. The player is warned
  when someone becomes weak, when they fall ill, and 2 days before death is
  possible. Every step is recorded with its cause.

### Construction recipes

Labour is in person-hours with the right tools. Materials are consumed when the work
completes and reserved while it is in progress.

| Structure | Materials | Labour | Tools |
| --- | --- | --- | --- |
| Lean-to shelter (2 people, temporary) | timber 80 kg, brush or thatch 60 kg | 8 h | axe |
| Wattle-and-daub hut (4 x 5 m, household of 2 to 5) | timber 450 kg, wattle rods 250 kg, daub earth 2,500 kg, thatch 700 kg | 160 h | axe, billhook, spade |
| Stone footing for the hut | fieldstone 2,000 kg | 30 h | spade |
| Wattle fence (per 10 m) | stakes 25 kg timber, wattle rods 60 kg | 6 h | billhook |
| Raised granary (2 x 2 m) | timber 200 kg, thatch 150 kg | 40 h | axe |
| Garden plot (100 m², dug) | none | 12 h | spade |
| Hearth (stone) | fieldstone 300 kg, clay 100 kg | 6 h | none |

### Gathering and processing (one adult with the right tool)

| Work | Rate per hour | Tool |
| --- | --- | --- |
| Fell and dress timber | 25 kg | axe |
| Cut wattle rods | 15 kg | billhook |
| Cut thatch or reed | 20 kg | sickle |
| Dig earth or clay | 400 kg | spade |
| Gather fieldstone (short carry) | 150 kg | none |
| Forage (season-dependent, finite per area) | 0.3 kg of food | none |
| Grind grain to flour (hand quern) | 1.5 kg | quern |
| Carry on foot (load limit) | 25 kg per person per trip | none |

### Tools, weapons and equipment

| Item | Materials | Made by | Wear |
| --- | --- | --- | --- |
| Axe | iron 1.3 kg, ash haft 0.9 kg | smith | regrind after 600 h of use |
| Billhook | iron 0.8 kg, wood 0.3 kg | smith | 600 h |
| Spade (iron-shod) | iron 0.5 kg, wood 1.5 kg | smith and carpenter | 800 h |
| Sickle | iron 0.3 kg, wood 0.1 kg | smith | 400 h |
| Knife | iron 0.2 kg, wood or horn 0.05 kg | smith | 1,000 h |
| Hand quern | stone 25 kg | mason | lasts years |
| Spear | iron 0.4 kg, ash shaft 1.6 kg | smith and carpenter | n/a |
| Bow | yew stave 0.8 kg, linen string | bowyer | n/a |
| Arrows (12) | wood 0.4 kg, iron 0.1 kg, feathers | fletcher and smith | lost or broken in use |

Iron items need a smith, a forge and iron. In the Rise start nobody has those,
so they come by trade or in starting supplies.

### Farming

| Crop | Seed rate | Yield | Growing time | Labour per 100 m² |
| --- | --- | --- | --- | --- |
| Barley | 1.5 kg per 100 m² | 4x seed (6 kg) | about 100 days | dig 12 h, sow 1 h, tend 6 h, harvest and thresh 10 h |
| Peas or beans | 2 kg per 100 m² | 3x seed | about 80 days | similar |

Feeding one adult for a year takes about 260 kg of grain, roughly 4,500 m² of
barley. That's why Rise households need several fields, foraging, trade or help:
the arithmetic itself creates the pressure, and nothing has to be invented.

### Play scale

Real growing seasons and field sizes would make play slow. Following the user's
direction to find a middle ground, the data has one published play-scale table:

| Quantity | Real figure | Play scale |
| --- | --- | --- |
| Barley growing time | about 100 days | **30 days** |
| Peas or beans growing time | about 80 days | **24 days** |
| Barley yield | 4x seed | **8x seed** (12 kg per 100 m²) |
| Foraging | 0.3 kg food per hour | **0.6 kg per hour**, finite per area, renewing each season |
| Fell and dress timber | 25 kg per hour | **40 kg per hour** |
| A year of grain for one adult | about 4,500 m² of barley | about **2,200 m²**, harvested about 4 times a year in play |

Masses, energy, recipes and daily needs stay at their real values. Only time
and yield are scaled, so the arithmetic stays honest and the scale is visible to
players. Players also get "wait a day" and "wait until something happens".

---

## 2. People model

Every character is a full record in the Core:

- **Identity:** name, age, sex, household, home.
- **Family:** spouse, parents, children and siblings, as two-way links.
- **Friends and standing:** a per-pair affinity from -100 to 100, changed only by
  recorded events (help given, debts kept or broken, refusals, gifts).
- **Personality:** a few traits from 0 to 100, such as generosity, caution,
  diligence, sociability and pride. They are fixed at setup and shape decisions
  through published rules.
- **Job:** an occupation with a workplace, working hours, inputs, outputs and tools
  (for example woodcutter: timber; farmer: grain; steward: records and relief).
  This is how each household gets its own supplies.
- **Needs:** energy (food), rest, and later warmth and company.
- **Routine:** a daily schedule of sleep, meals, work, errands and social time,
  which needs and events can override (a hungry person looks for food first).
- **Possessions:** household stock, tools and personal items, all conserved.
- **Knowledge:** only what they have seen, been told or done (existing
  actor-scoped records).

### How characters decide

- Every hour, each non-player character follows their routine.
- At decision points (a need unmet, a request received, an offer, a debt due),
  a published rule chooses from their options, using their needs, traits, family
  and affinities, obligations and what they know.
- Each decision is recorded with its reason, so it can be explained and replayed.
- The engine decides. AI never chooses what a character does.

### Exchange

- Households trade by barter against a value table (for example 1 kg barley is
  worth 2 kg timber), help family and friends first, lend with obligations, and
  remember broken promises (the Oren rule, generalised).

---

## 3. Free text: write it, the game plays it

The player writes speech and actions in their own words. The pipeline:

1. **Interpret.** The text becomes structured intents:
   - **Speech:** the words, addressee and tone. The player's words are quoted as
     written.
   - **Actions:** a verb, targets, manner and order, each with a confidence.
   - The interpreter is an AI model constrained to the engine's action grammar, with
     a rule-based parser as fallback. It only proposes.
2. **Ask only when needed.** If the meaning is unclear, the game asks one short
   question. A clear action runs directly. A risky or irreversible one (giving away
   most of your food, striking someone) is confirmed first.
3. **Attempt, not outcome.** The interpreter separates what the character tries
   ("punch him in the mouth") from what the player hopes follows ("teeth flying
   across the room"). Only the attempt goes to the engine. The hoped-for outcome
   is kept as the character's intention, which narration may voice, but it is
   never recorded as fact.
4. **Others can intervene.** Before the attempt resolves, everyone present who
   notices it gets a reaction chance, decided by their own rules: step back, block,
   strike first, shout, grab an arm, run. Their reactions can stop, change or
   pre-empt the attempt. Movement, distance and readiness matter (someone across
   the room can't stop a punch in time).
5. **Resolve.** Each intent that survives is checked against the world (who and
   what is present, tools, stock, time, rights, condition) and resolved by verb
   resolvers: move, look, take, give, trade, eat, make, gather, build, work, rest,
   speak, ask, promise, threaten, push, strike, grapple, flee. A contested action
   compares the people involved: condition (fed, rested, injured), relevant skill
   or experience, size and reach, equipment, position and surprise. The result
   is whatever the rules produce: a miss, a glancing blow, a split lip, a broken
   tooth, a fall. Effects are recorded as injuries with real consequences (pain,
   reduced work, healing time). An action the engine can't simulate yet is
   recorded as attempted, with no invented effect.
6. **Write the scene.** Narration combines the player's own words with what
   actually happened, including interruptions, failures and other characters'
   responses. If the punch is caught, the scene says so. The player's quoted speech
   is kept as written, because saying something always happens, even if nobody
   listens.
7. **Consequences persist.** Witnesses remember. Affinities change. The person
   struck may fight back, flee, call for the steward or bear a grudge, according
   to their traits and relationships.

Split of work:

- **Engine (Fulcrum):** the action grammar, verb resolvers, NPC responses and the
  rule-based parser.
- **Web app (Emergent):** the AI interpreter call, the clarifying-question interface
  and scene narration, all against the engine's interpretation API.

---

## Build order

| Phase | What | Who |
| --- | --- | --- |
| 1 | Material model: units, food energy, recipes, tools, gathering and farming data with validation | Engine |
| 2 | People model: families, affinities, traits, jobs, routines, hourly NPC decisions | Engine |
| 3 | Rise rebuilt on both: Greywater Reach as a hamlet of about 15 people in 4 households; sowing and harvest; herders on the path; Mira, Elin and Rowan living their own days | Engine |
| 4 | Free text: action grammar, attempt and intention split, reactions and interruption, contested resolution, injuries, rule-based parser, interpretation API | Engine |
| 5 | AI interpreter, clarifying questions and scene narration | Emergent |

Existing games keep their current rules. The new model arrives as a new Rise
model version, so old saves never change meaning.

---

## Built so far (1 December 2026)

### Phase 1: material model

- `data/materials.json` holds every quantity above. `runtime/materials.py`
  validates it and does the arithmetic: meals planned in exact grams by need,
  hunger status, recipes with exactly what's missing, gathering and crops at play
  scale, and readable amounts.
- `runtime/chance.py`: the replayable weighted draw for contests (not used yet).
- Barter values (`value_in_barley`) and the travelling trader are also in the data.

### Phase 2: people model

`runtime/people.py`, with the cast in `data/greywater_cast.json` and occupations
and routine in `data/jobs.json`.

**The cast.** Greywater Reach has 11 people in 4 households, each with an age,
need, job, five traits, two-way family links and affinities:
- Elin (steward), her son Tam (woodcutter) and her mother Ada.
- Oren (woodcutter), his wife Sela (farmer) and their children Nell (9) and Pip (4).
- Mira (forager) and her brother Jory (hurdle-maker).
- Bram (thatcher) and his wife Wenna (farmer).

**Every hour, each character:**
- sleeps 22:00 to 06:00;
- eats at 07:00 and 18:00 from the household stock, the exact grams their share of
  the day's need takes;
- works their job hours for real output, which needs the right tools (a woodcutter
  without an axe produces nothing). Hunger slows work to 75%; weakness or illness
  stops it.

**Rules (each decision is recorded with its reason):**
- **Foraging (`help-seeking-1`):** a household with under 5 days of food forages
  instead of its usual work. Wild food in each area is finite and regrows daily
  toward a cap.
- **Asking for help (`help-seeking-1`):** a household with under a day of food
  asks others, kin first, then friends (affinity 20 or more). The asker is its most
  sociable adult. The giver is the other household's most generous adult, who gives
  a day of food when they hold over 5 days and their generosity plus half the
  affinity (plus 30 for kin) reaches 60. A gift raises affinity by 10; a refusal
  lowers it by 3.
- **Fields:** each farming household works its fields in this order: harvest ripe
  crops, tend growing ones, sow empty ones. A field is sown only when seed is spare
  beyond 3 days of food. Yield follows the play scale and drops with poor tending,
  to no less than 25%. A household with no farmer turns its adults to the harvest
  when a crop is ripe.
- **The trader:** visits every 7 days. They buy timber, wattle and thatch above
  what each household keeps, at 80% of the published value, up to a finite weekly
  demand, and pay in barley. The hungriest household trades first.
- **Health:** follows the adopted starvation steps, with warnings: weak after 2
  starving days, ill after 5, a warning 2 days before death, death after 10 starving
  days while ill.

**Results:** with fields and the trader, Greywater Reach sustains itself for half
a year with food rising and falling around harvests. With neither, it starves in
about 55 days.

**Next: Phase 3.** Embed the people model in the Core as the Rise world, with the
founder household as player characters. Add the herders and Elin's daily walk;
give Rowan his own day (Mira, Oren and the others already have theirs). Turn on
the player's sowing, building with recipes, trading and help-asking.

### Generated settlements and stress testing (1 December 2026)

- `runtime/settlement_gen.py` builds seeded settlements of any size:
  - households of realistic shapes, kin across households and friendships;
  - wealth classes: poor 40%, modest 40%, comfortable 15%, wealthy 5%;
  - a job mix with its tools, stores and fields sized to need.
- `tools/stress_people.py` runs one under scenario conditions (harvest percent,
  no trader, thin stores).
- **Results:** 1,100 people live a year in about 23 s with no deaths in an
  ordinary year. Famine scenarios kill, always with warnings first.

### More decisions about people (user, 1 December 2026)

- **Who eats first (`meal-share-1`):** set by the household's adults' traits:
  children first, workers first, or equal by need.
- **Relief (`relief-1`):** a tenth of every harvest goes to a commons store, and the
  steward's relief comes from it.
- **When nobody helps (`desperate-1`):**
  - work a day for a richer household, for food;
  - leave for the market town for 14 days and return with food;
  - steal at night, caught or not by a replayable weighted draw, leaving a grudge
    and a record.
- **Credit (`credit-1`):** the trader sells grain on credit. It is repaid from
  sales or in grain; unpaid after 8 visits it goes bad and the steward is told.

### Buildings and roads (user direction, 1 December 2026)

`data/buildings.json` and `runtime/buildings.py` hold 33 buildings. Each has a real
recipe (materials, fittings such as anvils, millstones and bells, labour, tools),
a footprint, a capacity, what it provides and yearly upkeep:

| Kind | Buildings |
| --- | --- |
| Homes, by wealth | poor: hovel; modest: cottage; comfortable: longhouse with byre; wealthy: timber-framed house, stone hall |
| Workplaces | smithy, carpenter's workshop, pottery and kiln, bakehouse, brewhouse, watermill, windmill, tannery, weaving shed, barn, granary, byre, sheepfold, quarry, charcoal clamp |
| Shops | market stall, market place, chandler's shop, butcher's shop, alehouse, inn |
| Community | well, chapel, parish church (with bell), steward's house with tithe store, pound, timber footbridge, stone bridge |

There are five road tiers, each with a cost and upkeep per 100 m and a travel
speed: footpath, cart track, metalled road, paved street and causeway.

**Settlement tiers** set what each place has:

| Tier | Size | Has |
| --- | --- | --- |
| Hamlet | up to 80 people | a well and farm buildings |
| Village | up to 400 people | adds a chapel, steward's house, pound, alehouse, smithy, bakehouse, mill and others |
| Town | larger | adds a parish church, market place, inn, shops, crafts, and metalled and paved roads |

The generator lays out each settlement: a home for every household chosen by its
wealth and size, the required community buildings, and workplaces for the jobs
present.

### Next

1. **Production chains for the shop and workshop trades.** Smith, carpenter,
   miller, baker, brewer, potter, weaver, tanner, butcher, innkeeper, priest and
   chandler, each turning real inputs into real goods in their building, plus money
   or barter at shops and the market.
2. **Construction and upkeep as work.** Buildings decay without upkeep, people
   repair and build them from real materials, and roads affect travel.
3. **Phase 3:** Rise on all of this, with larger starting casts.

### Money, foods, markets and barter (user direction, 1 December 2026)

**Money in line with the setting.** `data/currencies.json` and `runtime/money.py`.
Money is a whole number of the setting's smallest coin (material `money`), so
it's conserved like any stock. Each currency has a price level (coins per 1 kg of
barley's worth), and every price follows the value table.

| Currency | Coins | Example prices |
| --- | --- | --- |
| Medieval English | £1 = 20s = 240d = 960 farthings | a quarter of barley (about 200 kg) costs 4s 2d; 1 kg of cheese 1½d; an axe about 4d |
| Roman Republic | aureus, denarius, sestertius, as, quadrans | a modius of wheat costs about 2 sestertii 1 as |
| Fantasy crowns | gold crown, silver mark, copper bit | |

Generated households start with coins by wealth class.

**Many foods.**
- Foods: wheat, rye, oats, barley, pulses, flour and bread; cabbage, onions and
  turnips; apples; cheese, butter, eggs and milk; salt pork and fresh meat; dried
  fish; honey; foraged food.
- Each has its energy, a food group and a daily spoilage rate: stored grain loses
  about 10% a year, greens 5% a day.
- Feeding is measured in energy across everything a household holds; barley is
  only the yardstick for value.
- Meals mix an equal share from each food group present, freshest first within a
  group. A day eating from only one group is recorded as monotonous, with no
  health effect yet.
- Farmers grow different crops (wheat, rye, barley, oats, pulses), and most
  households keep a vegetable garden (cabbage, onions or turnips).

**Trade.**
- **The trader:** brings grain, salt pork, dried fish and cheese to sell for money,
  and a purse to buy surplus timber, wattle and thatch at 80% of value.
  Households under 20 days of food buy from them. Credit is now in money.
- **Weekly market (villages and towns):**
  - households over 40 days of food bring their surplus;
  - the shortest of food buy first, preferring food groups they lack;
  - each seller is paid for what was taken;
  - unsold food goes home.
- **Barter (user rule):** goods and food are exchanged for an **equal value** of
  another good at the published values, never an equal quantity. 1 kg of cheese
  is worth 6 kg of barley, and 100 kg of timber is worth 6 kg of barley.
  Households short of money barter surplus timber, wattle, thatch, planks, iron,
  wood or stone, or food of a group they hold plenty of. Each swap is rounded so
  the seller is never short.

**Results:**
- A generated village of 312 people lives a year with no deaths: 524 sales, 493
  purchases, 96 barters.
- In a quarter-harvest year with no outside trader, 211 of 312 die: the village
  depends on outside supply in a bad year.

### Seeds, production, tools and upkeep (1 December 2026)

`runtime/production.py` and `data/production.json`.

- **Seeds (`seed-1`).**
  - Each household has a seed store that meals never touch.
  - At harvest, grain and pulse farmers keep back next season's seed.
  - Vegetable gardens left partly to seed give real seed: cabbage seed, onion
    sets, turnip seed.
  - Sowing takes seed from the store, then from spare crop, then buys it, from
    neighbours or the trader.
  - A starving household with no help eats its seed corn as a last resort. It is
    recorded, and the next sowing is lost.
- **Production chains (`craft-1`).** Each trade works in its building, while it has
  inputs and its stock is below target:

  | Trade | Turns | Into |
  | --- | --- | --- |
  | Miller (watermill) | 60 kg of grain an hour | 51 kg of flour |
  | Baker (bakehouse) | flour and brushwood | bread, about 1.4 kg per kg of flour |
  | Brewer (brewhouse) | barley | malt, then ale at about 4 l per kg of malt |
  | Collier (charcoal clamp) | wood | charcoal, about 5:1 |
  | Carpenter (carpentry) | timber | planks and offcut wood |
  | Quarryman and mason (quarry) | the quarry | stone, then dressed stone |
  | Smith (smithy) | iron, wood and charcoal (4 kg per kg of iron), 3 hours per kg of iron | the tools that are wanted |

  Tradespeople fetch fuel themselves when short. The generator staffs each
  workshop in a settlement's layout and gives it starting inputs.
- **Supply (`supply-1`).**
  - Producers and households buy what they lack from whoever has it spare, for
    money at published prices. A household keeps 30 days of food, and a producer
    keeps working stock, before anything counts as spare.
  - The trader also brings iron, tools and seed.
- **Tools (`tools-1`).**
  - Tools wear out after their working hours: an axe after 600 hours, a sickle
    after 400.
  - The household then buys a replacement from the smith, a neighbour or the
    trader. Worn-out tools raise demand at the smithy.
- **Upkeep (`upkeep-1`).**
  - Homes lose about all their condition in a year without upkeep.
  - Below 70%, the household repairs with its yearly upkeep materials and labour,
    in proportion to the condition restored. It buys materials it lacks, or digs,
    cuts and fells them itself, paying in labour time.
  - Below 40%, food spoils twice as fast. Below 15%, the home is ruinous.

**Results:**
- A 312-person village has a year of no deaths: 1.1 t of flour, 670 kg of bread,
  30 tools made, 114 worn out and 183 repairs. Homes average about 70% condition.
- In a famine year with no outside trade, 14 households eat their seed corn.
- The 1,210-person town runs a year in about 41 s.

**Known gaps:**
- No livestock yet, so no wool, hides, meat, milk, cheese or eggs are produced,
  and weavers, tanners and butchers have no inputs.
- Community buildings decay but nobody maintains them; that should be the
  steward's job, paid from the commons store.
- Kin and neighbours don't yet help households with no able adult repair their
  homes.
- Prices are fixed and don't move with scarcity.
- Each workshop has one tradesperson.

### Livestock, roles, growth and community institutions (1 December 2026)

**Livestock (`livestock-1`)** in `runtime/animals.py` and `data/animals.json`.
- Seven kinds: cattle, oxen, sheep, goats, pigs, hens and horses.
- Animals are counted stock, with a birth time for each so ages are known.
- **Feeding:** grazing on the common pasture in season (m² per head) or hay in
  winter. Pigs eat woodland forage, then household scraps, roots or grain. Hens
  and horses also eat grain.
- **Products, while fed and cared for:** milk after births, eggs, and wool on
  shearing day.
- **Breeding, ageing and death:** animals breed at species rates and die of old
  age, or after 10 underfed days.
- **Herders** tend the herds and make hay. Any household with grazing animals makes
  hay in summer when its field work is done.
- **Slaughter:** in autumn, households cull above their herd target, and small
  stock monthly. Slaughter gives meat, hides and tallow. A hungry household may
  kill an animal to eat.
- **New trades for the products:** dairy (milk and salt into cheese and butter),
  butcher (salting meat), tanner (hides and bark into leather), and spinner and
  weaver (wool into yarn, then cloth).

**More buildings and roles.**
- Twelve new buildings: handyman's yard, dairy, henhouse, pigsty, stable,
  shepherd's hut, healer's cottage, moot hall, schoolroom, almshouse, watch house
  and warehouse.
- New jobs, including the handyman, healer, schoolteacher and constable.
- **The handyman (`handyman-1`):**
  - repairs other households' homes at twice a household's pace, paid a skilled
    day wage plus materials (wages: labourer 6 kg and skilled 12 kg of barley's
    worth a day, about 1½d and 3d);
  - is hired by households with no able adult, or comfortably-off households with
    money, and by the council for community buildings;
  - works on community building projects when there are no repairs, paid from the
    treasury.

**Growth (`life-1`)** in `runtime/demography.py`. Uncertain events use the
replayable chance draw.
- **Births:** about 28% a year for a married woman aged 18 to 42.
- **Deaths by age:** about a quarter of children die before 5; adults about 1% a
  year, rising steeply in old age.
- **Coming of age:** at 13, children take up a parent's trade or farming; at 65,
  people become elders.
- **Marriage:** monthly, fondness raises the odds. A couple forms a new household
  with wedding portions of food, money and tools. They clear a field beside the
  family's, with seed from the family's store, and move into a vacant home or lodge
  with family while they build one.
- **When nobody is left:** a household's goods and animals pass to kin, and its home
  falls vacant.
- **Result:** a village of 312 is 317 three years later (about 0.5% a year).

**Construction (`build-1`)** in `runtime/construction.py`.
- Projects for new homes and community buildings use the catalogue's recipes.
- Materials come into a project account from the owner's stores, by purchase, or
  by gathering. Tools can be borrowed from kin.
- Labour accumulates from the owners, from neighbours the council asks to help (a
  day a week), and from paid handymen on community work.
- A finished building joins the layout.

**Institutions (`council-1`)** in `runtime/governance.py`.
- **Offices by size:**

  | Settlement | Leader | Council |
  | --- | --- | --- |
  | Hamlet | headman | none |
  | Village | village chief | 3 |
  | Town | mayor | 5, plus one seat per 500 people above 400, at most 12 |

- **Choosing:** heads of households choose by standing (others' fondness, age,
  pride, caution, wealth). They choose yearly, when the settlement changes tier,
  and when a seat falls empty. A newly founded office is announced.
- **Monthly meetings:** each councillor proposes from what they see and their
  character:
  - repair the worst community building;
  - build what the settlement's tier lacks (a moot hall if pride runs high);
  - help families build homes;
  - raise or lower the tithe.

  The leader approves up to two, ranked by support and their own traits, as far
  as the treasury can pay. Every meeting is minuted: proposals, who supported
  them, and the decision.
- **The treasury:** takes a twentieth of market sales and fines from caught
  thieves, and sells the commons store's surplus over 60 days at market.

### The labour market and a living margin (needs C3.2 and C3.13, 1 December 2026)

**Fix: herders now eat.** Herders work 06:00 to 18:00 and were missing both
mealtimes, which caused every hungry day in the stress runs (about 4,200
person-days a year in a 120-household town). Everyone in the settlement now comes
home to eat. In famine runs the first deaths moved from day 199 to day 220.

**Decisions (user, 1 December 2026):**

- **Hiring: day labour plus servants** (option B of three).
- **Wages are paid in the setting's money, never food,** unless the agreement for
  a day's task was itself for food or other goods (the existing work-for-food rule,
  `desperate-1`). **Servants are fed by their masters.**
- **Wages: 6 kg of barley's worth a day, 8 kg at harvest,** and servants get their
  meals plus 1.5 kg a day (option B of three).
- **Those who cannot work** are provided for by kin, with a supplement from the
  steward's stores. If that is not enough, they may go to an almshouse, if one has
  room.

**Profile `labour-1`** (opt-in: `rules.labour = "labour-1"`; without it nothing
changes). Code in `runtime/labour.py`, numbers in `data/labour.json`.

- **The hiring call**, each morning at 06:00. Adults whose own work stood idle for
  3 or more hours the day before offer a day's work, those from households with
  under 20 days of food first. Households already foraging because they are short
  keep foraging for themselves. Officers, children and elders never seek work.
- **Who hires:** a household whose outstanding work (ripe crops to bring in,
  tending due so far, sowing with seed in hand, and its own building projects)
  would take its own farmers more than 3 days. It takes up to 4 labourers a day,
  only while it holds the cash to pay them. Labourers work 08:00 to 16:00 in the
  employer's fields and projects with the employer's tools, and go home when the
  work runs out.
- **Wages:** 6 kg of barley's worth a day, 8 kg at harvest, paid at day's end in
  money, pro rata for the hours worked. Fractions of a coin carry over to the next
  payment. Wages not covered stay owed.
- **Servants:** each comfortable household keeps 1 and each wealthy household 2,
  taken monthly from unmarried adults of poor households that keep at least one
  other able adult at home. A servant eats at the master's table and works the
  master's fields and projects, or gathers for the household. Wages are 1.5 kg of
  barley's worth a day, paid in money every 91 days. A servant who cannot be paid
  is let go.
- **Care,** weekly, for households with no adult able to work and under 12 days
  of food. Kin give what they can while keeping 20 days of their own. The steward's
  commons store tops up the rest to 12 days, giving food that keeps. If they still
  hold under 5 days and an almshouse has room (12 places), they move in, and the
  treasury buys their food at published prices from households with over 40 days.

**Numbers Claude set, for review:** 3 idle hours, 20 days, 3 days of outstanding work, 4 labourers, the
servant quota, wage and quarter day, unmarried servants from households that keep
another worker, 12 days of care, 5 days for the almshouse, and the treasury
paying for the almshouse.

**Results** (one year, ordinary harvest, compared with the same settlement without
the profile; all runs conserve every stock):

| Settlement | Poor households: days under 5 days of food | Households over 10% of days short | Bad debts | Poor households' money at year end (median) |
| --- | --- | --- | --- | --- |
| Hamlet, 20 households | 26.6% → 13.0% | 7 → 3 of 20 | 4 → 2 | 0 → 8 farthings |
| Village, 64 households | 21.2% → 6.5% | 10 → 5 of 64 | 9 → 3 | 0 → 13 farthings |
| Town, 124 households | 17.5% → 2.7% | 24 → 7 of 124 | 23 → 4 | 0 → 320 farthings |
| Town, 266 households | 9.6% → 2.2% | 29 → 9 of 266 | 23 → 5 | 0 → 233 farthings |
| Town, 313 households | 10.1% → 1.8% | 35 → 11 of 313 | 31 → 10 | 0 → 343 farthings |

- In a year at 70% harvest (124 households), poor households' short days fall from
  34.9% to 13.4% and bad debts from 63 to 29, but 15 people become weak from hunger
  (none without the profile).
- In a 40% famine the results are mixed across four seeds: two are better, two
  worse. On seed 7 there are 18 deaths instead of 13, and 150 people become weak
  instead of 13. The extra hunger falls mostly on modest households whose adults
  have already gone weak. This is open for investigation.
- Not yet met: the provisional target of no household short on more than 10% of
  days. 7 of 124 households still are, mostly elders and large poor families.
  Elders' homes that fall into disrepair spoil food twice as fast, and nobody
  repairs them yet.
- Day labour moves about 39,000 kg of barley's worth in wages a year in the
  124-household town. The wealthy still keep most of their cash.
- A year takes about 15% longer to simulate with the profile.

**Direction (user, 1 December 2026):** settlements have good and bad periods, and
going hungry from time to time was not uncommon. Hunger in bad years is acceptable.
Relationships should shape who gets through: people who like their neighbours give
to them. The target for C3.13 is therefore a margin in ordinary years, not the
absence of hunger in bad ones.

### Stats, skills and traits (`abilities-1`, built 1 December 2026, PROVISIONAL)

Needs C2.1 to C2.3. Built in `runtime/abilities.py` with every number in
`data/abilities.json`. **Nothing here is adopted yet.** The stat list is user
decision U1: on 1 December 2026 the user chose to wait for ChatGPT's stat options
(G3.3), so the eight stats below are placeholders. Every other figure was set by
Claude to make the system work and is for the user to review; training figures
should later come from ChatGPT's research (G1.19).

- **Stats (placeholder list, 0 to 100):** strength, endurance, agility,
  dexterity, health, wits, perception and presence.
  - Each person has an adult *potential*: a mean of 50 with a spread of about 12,
    a strength offset of +6 for men and -6 for women (Claude's figure), and half
    of it inherited from the parents.
  - Current stats follow an age curve: about 35% of potential at 5, 70% at 13,
    full from 20, then slow decline (physical stats from 35, fine handwork from
    50, the mind from 60).
  - Heavy work raises strength and endurance by 6. Crafts raise dexterity by 6.
    Hunger (3 or more hungry days in a week) lowers strength, endurance and health
    by 5, starvation by 15, and illness lowers health by 20.
  - Stats move one point at a time toward that target, checked weekly: gaining
    a point takes 14 days, losing one takes 10 days (5 when hungry, 2 when
    starving).
- **Skills (22, 0 to 100):** farming, herding, foraging, woodcraft, thatching,
  milling, baking, brewing, carpentry, smithing, masonry, dairying, butchery,
  tanning, weaving, building, healing, letters, trading, persuasion, brawling
  and stealth. Each names its governing stats and the work it is used for.
  - **Output:** work gives `100% + 0.6% per skill point above 65 + 0.2% per
    point of governing stats above 50`, kept between 50% and 150%. A beginner
    with average stats works at about 61%, a master at about 121%. The reference
    of 65 is set so that the average generated worker in their own trade works at
    100%, as before (measured: 101% on two 120-household villages). Gathering
    output, farm labour, hay, herding care, building labour, repairs, crafts
    (with inputs used in proportion) and smithing time all follow it.
  - **Learning:** the next point costs `48 hours x 1.045^skill` of practice. At
    about 1,500 working hours a year, that is about 20 after a year, 35 after
    three, 50 after about six and the high 70s after twenty or more.
    Practice counts at 70% plus 0.6% per point of wits, adjusted by curiosity,
    patience and ambition.
  - **Disuse:** after 90 days unused, a skill loses a point every 60 days, down
    to 60% of its best.
  - **Children:** from 8 to 15, children practise 2 hours a day at the trade of
    the household's most skilled working adult; a better teacher teaches faster.
    From 6 to 12, where a teacher lives and is well, they also learn letters for
    2 hours a day. This gives the teacher a real effect (part of C2.13).
  - **Starting casts:** everyone from 8 has some farming and foraging, and each
    adult has their trade's skill from years of work since 14.
  - **Authored values:** stats, skills or traits written in a cast are kept, and
    only missing ones are filled in.
- **Traits (13, 0 to 100):** generosity, diligence, caution, sociability and
  pride, plus courage, honesty, temper, ambition, piety, loyalty, curiosity and
  patience.
  - Children take half from the average of their parents (with noise) and half
    from chance.
  - At 13, each trait moves 20% of the way toward the household's grown-ups
    (upbringing).
  - **Used now:**
    - Only people with honesty under 45 steal.
    - Loyalty adds or removes up to 10 points of willingness to help kin and
      friends.
    - Curiosity, patience and ambition speed learning.
    - Stealth lowers the odds of a thief being caught, and the sharpest watcher's
      perception raises them (15 hundredths of a percent per point).
  - **Waiting for later work:** courage and temper wait for contests (C5.1),
    piety for faith (C2.12), and ambition's goals for C2.10.
- **Starting values** use replayable draws keyed to the cast, so the same cast
  always gives the same people.
- **For the app:** `abilities.describe(world, person)` gives labelled stats,
  skills with bands (novice to master) and traits for the household and people
  views (E1.1, E1.2). `abilities.carry_limit_g(person)` scales the carry limit
  by strength and endurance, ready for transport (C3.6).

**What the simulation shows (stress runs, 120 households, one year, seed 7 and
seed 5).** These were compared with the same runs before abilities-1:

- Deaths, final health and population were unchanged.
- The number of households under 5 days of food at year end rose from 21 to 22
  (seed 7) and from 12 to 15 (seed 5).
- Food given between households rose by about 10%.
- In a half-harvest year (seed 7) the households under 5 days fell from 103
  to 93.
- Run time rose by about 10 to 30% (15.5 to 20.1 s for seed 7). The new rules
  take about a fifth of the hourly loop.
- Thefts drop. In a 30-household famine with half stores there were 7 thefts
  before abilities-1 and none after, because of the honesty limit. Theft still
  happens in the 40-household famine test.
- Non-farming households harvest more slowly (about 85% of a farmer's pace), so
  two Greywater test timings moved from 12 to 14 days.
- The 30-household famine test was on a knife-edge: it had 2 deaths before
  abilities-1 and none after. It now uses half stores, where the rules give 26
  deaths before abilities-1 and 28 after.

### Small saves and community work (1 December 2026)

**Bounded logs (`logs-1`)** in `runtime/logs.py` and `data/logs.json`. An
engineering setting, not a game rule; the numbers are Claude's, for the user to
review.
- Transfers, decisions, notices and crimes are kept in full for the last **7 days**.
- Older entries fold into **monthly summaries** (30-day months): transfers by reason
  and material (total quantity and count), decisions and other notices by kind,
  crimes by kind and whether the thief was caught.
- Births, deaths, marriages, new offices, defaults and crimes are kept in full for
  good in a **chronicle**.
- The stock ledger, lifetime decision counts and every person's state are
  unchanged. Totals for any reason over the whole run stay available.
- **Result:** a year of a 120-household village saves at about **1 MB instead of
  15.6 MB**; three years about 1.5 MB; a year of a 1,258-person town about 2.4 MB.

**Community work: a monthly work day and paid labourers (`workday-1`,
`labour-hire-1`)** in `runtime/community.py` and `data/production.json`
(`community_work`). **Adopted by the user, 1 December 2026** (monthly work day plus
paid labourers). The day of the month, the hours, the food threshold, the hiring
limit and the 50% line below are Claude's numbers, for the user to review.
- **The work day:** on day 20 of each 30 (five days after the council meets) the
  leader calls a work day if a community building is below 70% or a community
  project is open. Each household holding at least 5 days of food sends its most
  diligent able adult, unpaid, from 8 to 16. People building their own home are
  excused.
- **Paid labourers:** on other days, while a community project is open or a
  community building has fallen below 50%, and the treasury can pay, the leader
  hires up to 4 able adults from households with under 20 days of food (or poor
  households). The treasury pays each in money, never food (user rule, 1 December
  2026: wages are in the currency unless a task was agreed for goods): a
  labourer's day wage, the published value of 6 kg of barley (1½d in the medieval
  English setting), for the hours worked, at the end of the working day. The
  monthly work day is unpaid. If the work is done,
  they go back to their own work and are paid only for the hours worked.
- **The work:** the repair already under way, then the worst community building
  below 70%, then open community projects. A repair spends the building's yearly
  upkeep materials and labour in proportion to the condition restored, like a home
  repair: the treasury buys what it lacks, and the worker gathers what can be
  gathered (paid in labour time). A building the handyman was queued for but hasn't
  begun can be taken over.
- If no one can supply a material, the building can't be repaired; the leader
  records why and tries again a month later.

**Lime, gravel and lead (`local-supply-1`). User decision, 1 December 2026:**
local work for lime and gravel, the trader for lead. The figures are Claude's, for
the user and research (G1.4, G1.6) to review.
- **Gravel** is dug like stone or earth, with a spade: about 250 kg an hour.
- **Lime** is burned in a kiln from gathered stone and brushwood: about 1.8 kg of
  stone and 1 kg of brushwood per kg of lime, plus 3 minutes of kiln work per kg.
  Whoever needs lime gathers the inputs and burns it, paying in labour time.
- **Lead** comes only from outside: the trader brings 5 kg a visit (more for larger
  places), and while the trader is there the treasury buys what community repairs
  need, as far as it can pay.

**Results (stress runs, seed 7, with all of the above):**
- 120 households, 1 year: all 33 community buildings kept up, averaging 71% at the
  end of the year (before: 31 of 33 fell to 1%).
- 120 households, 3 years: average 72%, none below 50%. Before this change the
  3-year run crashed (see Fixed).
- 1,258-person town, 1 year: 52 community buildings averaging 71%, none below 50%;
  its council's dairy and pigsty were built.
- 15-household hamlet, 2 years: 7 community buildings averaging 76%.
- Projects: before, four council projects stalled all year. Now approved projects
  finish, but in the 120-household village the council started none this year:
  it deferred them because the treasury couldn't pay.
- Food: an ordinary year has 13 deaths before and after. A famine year (half
  harvest, no trader) has 309 deaths against 299 before, about 3% more; the work
  day and lime burning take some labour from food. In a harder famine (no
  harvest, 30 households) the first deaths now come between day 240 and 280
  rather than before day 200.
- A 1,258-person town runs a year in about 60 to 67 s.

**Fixed:** at the weekly market, a purchase too small to count as food (a gram of
milk) wasn't credited to its seller, so the stall's books drifted by a gram and a
later market crashed. This crashed every three-year run of the 120-household
village.

**Known gaps:**
- The treasury is small: market tolls and fines only. Council building projects
  are often deferred for want of money.
- Community buildings still have no effect when run down.
- The work day doesn't yet weigh food against upkeep in a famine beyond the 5-day
  rule.
### Cooked meals (`cook-split-1`, user, 1 December 2026)

`runtime/cooking.py` and `data/cooking.json`. Asked for by the user: food parts were
tracked, but not meals put together.

**Adopted rule (user, 1 December 2026):** staples must be cooked, with a split.
- Grain, flour, and peas and beans can be soaked in water with no fuel as a basic
  dish ("soaked grain, cold porridge"). Eaten that way they give **half** their
  energy.
- Raw meat, salt pork, dried fish and eggs give **nothing** uncooked.
- Bread, cheese, butter, apples, honey, milk, ale, vegetables and foraged food
  are eaten as they are.

The user first chose "staples must be cooked" (kept as profile `cook-required-1`),
then asked for the split above (`cook-split-1`). The other profiles,
`cook-half-1` (every staple at half value raw) and `cook-variety-1` (energy
unchanged), are kept for comparison. Worlds and saves built without a profile keep
**`raw-1`**, the old rule, and behave exactly as before.
A world opts in through its cast's rules (`"rules": {"cooking": "cook-split-1"}`),
or `tools/stress_people.py --cooking cook-split-1`.

**Hearth meals.** At each mealtime, if the household has fuel and someone able to
cook is at home, the staples the meal uses, and any vegetables, go into one pot.
The dish is named by what is in it:

| Dish | When the pot holds | Water per kg of staples |
| --- | --- | --- |
| Stew | meat, salt pork or fish | 1 l |
| Pottage | grain or pulses with vegetables | 2 l |
| Pease pottage | peas or beans | 2 l |
| Porridge | oats, barley, wheat or rye | 3 l |
| Oatcakes and flatbread | flour | 0.5 l |
| Cooked eggs | eggs | none |

- The ingredients are used in exact grams. Water is drawn from the well. The dish
  is made and eaten at once, so nothing is left over to spoil.
- Each cooked meal takes **1.5 kg of brushwood** and **one person's hour**:
  - someone at home who isn't at work that hour cooks if there is one, oldest
    first, aged 10 or over;
  - otherwise a worker loses that working hour.
- A household with fuel for fewer than **4 meals** sends someone to gather
  brushwood for an hour (20 kg) that morning.
- Under a cooking profile, a household that starts with no fuel gets a woodpile
  worth **10 meals**.

**Baked goods.** The baker bakes them in the bakehouse in batches of four, after
the bread is at its target, and sells them:

| Good | Per piece | Makes | Keeps |
| --- | --- | --- | --- |
| Meat pie | 1 kg flour, 300 g butter, 1 kg meat, 200 g onions | 2.5 kg | 4 days |
| Apple pie | 1 kg flour, 300 g butter, 1.2 kg apples, 100 g honey | 2.6 kg | 4 days |
| Honey cake | 1 kg flour, 300 g butter, 400 g eggs, 300 g honey | 2 kg | 10 days |

Comfortable and wealthy households buy 250 g of pie or cake per person each week.
Everyone else will on feast days once the calendar (C1.7) exists.

**Numbers set by Claude, for the user to review:** all the recipes, waters, fuel
per meal, the cook's hour, the minimum age of 10, the 4-meal fuel threshold, the
10-meal starting woodpile, the pies' and cakes' energy, keeping time and value,
and the weekly treat.

**Results (one year each):**
- Village of 124 households (502 people), ordinary year: the same 13 deaths as
  without cooking. About 300 t of cooked food: mostly pottage (133 t) and porridge
  (105 t), then pease pottage (31 t), stew (21 t) and flatbread (7 t). Only 11 of
  about 90,000 household meals were soaked grain, eaten with no fuel or no cook.
- Town of 318 households (1,258 people): the same 32 deaths as without cooking,
  and 353 soaked-grain meals.
- `raw-1` gives exactly the same results as before this change.
- Famine (half harvest, no trader, 502 people): 299 deaths without cooking, 300
  with staples-must-be-cooked and 303 with the split. Soaked grain takes twice the
  grain for the same food, so a starving household that can't cook burns through
  its store faster.
- **No pies or cakes are made.** The generated settlements produce no butter,
  honey or apples, and the village baker has no money to buy ingredients. Pies and
  cakes need orchards, beekeeping or dairying, or the trader to bring them, and a
  baker who can afford ingredients (the labour market, C3.2).
- Cooking slows a year's run by about 15%.

### A steady state that lasts years (need C3.13, profile `trade-1`, 2 December 2026)

**Standard checks.** `tools/stress_people.py --years 3` now runs whole years and
prints a money report for each year: coin held by each wealth class, the treasury
and the steward's store, the change in total coin, what the trader paid the
village and what the village paid the trader, and each class's share of days
short of food (under 5 days) in that year. The standard checks are 1 year and
3 years on an ordinary harvest, and the famine case `--harvest 40 --no-trader`.
The trader's flows are kept as running totals in the world (`trade_flows`).

**Where the money went** (80 households, seed 7, `labour-1`, no other profile):

| Year | Total coin at year end | Trader paid the village | Village paid the trader | Poor: days short |
| --- | --- | --- | --- | --- |
| start | 49,580 | | | |
| 1 | 72,057 | 49,907 | 27,430 | 9.4% |
| 2 | 67,126 | 49,966 | 54,897 | 22.9% |
| 3 | 60,200 | 52,136 | 59,062 | 24.8% |

- The village does earn from outside: the trader buys about 50,000 farthings of
  timber, wattle and thatch a year, every year.
- The coin went out on **cheese**. Buyers took food with the shortest shelf life
  first, which at the trader is cheese: about 9 tonnes a year at six times
  barley's price for about the same energy. Nearly all of the village's food
  spending at the trader was cheese.
- Comfortable households lose coin every year (29,352 to 7,674): they pay day
  wages and servants, and the extra food that work grows has almost no buyer.
- 2,584 farthings of heirless coin sat unused in the steward's food store.

**Decision (user, 2 December 2026): adopt both parts of `trade-1`**, thrifty buying
and heirless coin to the treasury (option A of three; the others were thrifty buying
only, or neither). The two trader options stay off.

**Decision (user, 2 December 2026): the steady-state target** (option A of three).
Over a 3-year run on an ordinary harvest, total coin may grow but never falls by more
than 10% in any year, and poor households are short of food (under 5 days) on fewer
than 12% of days in every year. The others were a strict band (coin within 10% over
3 years) and a food-only target (poor under 8%). With `trade-1` the 80-household
check meets it: coin rises every year; poor short 5.4%, 7.5% and 6.9%.

**Profile `trade-1`** (opt-in: `rules.economy = "trade-1"`; without it
nothing changes). Code in `runtime/economy.py`, numbers in `data/economy.json`.
- **Thrifty buying (on):** a household short of food buys the most energy for its
  money first (oats, rye, barley before fish, cheese and salt pork). At market, the
  week of variety it wants is still bought by missing food group first.
- **Heirless coin to the treasury (on):** the treasury spends it on wages and repairs.
- **The trader buys grain beyond 60 days of a household's own food (option, off).**
- **The trader buys worked and animal goods (option, off):** wool, yarn, cloth,
  hides, leather, tallow and planks above what a household keeps for its crafts,
  at 80% of value, with a capped demand each visit.

**Numbers Claude set, for review:** everything in `data/economy.json`: the keep
amounts and per-visit demand for each good, 60 days and the grain demand, and the
trader paying 80% for the new goods as for timber.

**Decision record fix.** Every recorded decision now carries an explicit kind
(such as `foraged`, `council_decided`, `caught_stealing`), so reports no longer
count decisions under words like "the", "was" and "household". Records saved
before this fall back to their first word.

**Results** (80 households, seed 7, `labour-1`; one settlement on its own, not a
region; every run conserves every stock). Totals are farthings.

| Run | Total coin: start → year 1 → 2 → 3 | Trader net to village, year 3 | Poor: days short, years 1/2/3 | Comfortable coin, start → year 3 | Deaths in 3 years |
| --- | --- | --- | --- | --- | --- |
| Without `trade-1` | 49,580 → 72,057 → 67,126 → 60,200 | −6,926 | 9.4 / 22.9 / 24.8% | 29,352 → 7,674 | 19 |
| `trade-1` | 49,580 → 94,425 → 132,781 → 173,359 | +40,578 | 5.4 / 7.5 / 6.9% | 29,352 → 14,800 | 19 |
| `trade-1` + grain option | → 95,992 → 133,467 → 174,358 | +40,891 | 5.7 / 9.1 / 6.8% | → 16,531 | 19 |
| `plots-1` only (other branch) | → 88,373 → 123,427 → 159,325 | +35,898 | 1.8 / 3.8 / 4.9% | → 19,197 | 19 |
| `plots-1` + `trade-1` | → 97,403 → 144,647 → 192,403 | +47,756 | 0.9 / 1.2 / 1.6% | → 8,038 | 19 |

- Bad debts over 3 years fall from 24 to 13 (to 6 with plots as well).
- **Money now grows instead of draining**, by about a third a year by year 3.
  Prices are fixed, so this does no harm yet, but nothing takes coin out of the
  village except the trader (no rents, dues or taxes: C4.3, C4.4).
- **Comfortable households still lose coin** under every variant. Over 3 years
  with `trade-1` they pay out about 18,000 in day wages, 6,000 to servants and
  9,500 for the miller's wheat, and take in about 18,000 at market and 9,000 from
  the trader. The village miller buys grain and makes about 7 tonnes of flour a
  year, but almost nobody buys flour. Keeping a cash reserve before hiring (tried
  at 30 and 90 days of wages) barely helps comfortable households and makes poor
  households short more often (12.6–13.2% in year 2), so it is not proposed.
- **Famine** (`--harvest 40 --no-trader`, `cook-split-1`, 1 year): 244 deaths
  without the profile, 265 with it. With thrifty buying the first buyers at market
  (the poorest) take the cheap grain, and the modest households who buy later die
  more often (88 → 113). With `plots-1` as well: 7 deaths either way. Bad years are
  priority 2 (an almshouse, and options for how deadly a 40% harvest should be).
- A 3-year run of 80 households takes about 45 seconds; `trade-1` adds nothing
  measurable.

**Open point (coordinator's check after 3.5.9.2, recorded 2 December 2026, not fixed
yet).** Under `trade-1` coin piles up: the trader pays the village about 40,000 to
45,000 farthings net a year, so coin reaches about 3.5 times its start in three
years, while comfortable households still fall from 29,352 to 14,800 and poor and
modest households gain. It meets the adopted target, which allows growth, but it
matters for prices that move (C3.1) and trade between settlements (R4). It is
re-tested once the settlement sits in a region (R3).

**Home plots at R3 (from the same check).** When `plots-1` is reworked under the
user's rule of plots by circumstance (C3.16): fix the settlement farm, which empties
the treasury (at 0 from year 1, 99 farmhands hired and all quit unpaid, and no
community project finished), and check that plots don't make bad years too gentle
(a 40% harvest kills 7 with plots against 244 without, though poor households are
still short on 51% of days).

### Regions: R1, the region on its own (`region-1`, 2 December 2026)

`runtime/region.py`, `data/region.json`, `tools/stress_region.py`, tests in
`tests/test_region.py`. Asked for by the user (2 December 2026: **regions first**):
before any settlement, the land it will live in. Needs C1.6, C1.7, C1.8 and C5.4.

**Opt-in.** Nothing in current play reads the region. A region exists only when
something asks for one with the profile `region-1`, so every existing world, save
and rule profile behaves exactly as before. Settlements join it at R3.

**What a region is.** A square of land cells, 1 km² each, made from a seed. The same
seed and size always give the same region, and the same years replay exactly:
the map comes from its own seeded random source (as the settlement generator does),
and each day's weather and each year's kind come from `chance.py`, one draw per
question, so nothing is rerolled. Every stock is a whole number of base units
(square metres, grams, heads). Before day 0 the land runs for 30 years with its own
draws, so the story starts in a settled region rather than a freshly drawn one.

#### Region sizes (U7)

**Adopted (user, 2 December 2026): option A, three sizes: dale 25 km², hundred
100 km² and march 400 km².** The shire stays in the data for tests only.

The options offered:

The engine handles any square size. These are the candidates, with rough real-world
guides (approximate, not calibrated: an English parish averaged about 15 km², a
hundred about 100 to 200 km², market towns stood about 10 to 12 km apart, and a
county averaged about 3,000 km²):

| Size | Area | Across | Rough equivalent |
| --- | --- | --- | --- |
| Dale | 25 km² | 5 km | a few parishes; one valley |
| Hundred | 100 km² | 10 km | a market town and the villages within a morning's walk |
| March | 400 km² | 20 km | several market towns |
| Shire | 1,600 km² | 40 km | a small county (Rutland is 382 km², Bedfordshire about 1,200) |

- **Option A (Claude's recommendation): three sizes, dale, hundred and march**
  (25, 100 and 400 km²), each four times the last. A march is about as large as a
  region of separate settlements can be before detail by distance (C1.5) and the
  speed target (C1.9) are built.
- **Option B:** option A plus the shire (1,600 km²) for later, once C1.5 and C1.9 make
  dozens of settlements affordable.
- **Option C:** one standard size, the hundred (100 km²), with variety coming from the
  land rather than the size.

How many settlements each size can hold, and the size levels for the de-facto
leader, come from R2.

#### The land

Each region has a **kind**, drawn from its seed, that sets its overall mix of land.
Within it, each cell's share follows its terrain: height, slope, soil, and how much
water drains through it.

| Kind (chance) | Fit for the plough | Rough grazing | Woodland | Heath and moor | Marsh and fen | Water | Rock |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lowland vale (50%) | 36% | 19% | 31% | 4% | 8% | 0.6% | 1% |
| Upland dale and fell (25%) | 10% | 26% | 18% | 34% | 5% | 0.5% | 7% |
| Wooded country (25%) | 16% | 12% | 58% | 7% | 6% | 0.5% | 1% |

(Averages over 30 marches, before the variation below.) Since R2, each region's
mix also varies by up to 30% either way around its kind's, drawn once from its seed,
so two vales are not alike (`kind_mix_variation_permille`, Claude's number). The R1
check was rerun after this change: 40 of 40 regions still settled. In an empty region nobody has ploughed anything, so
"fit for the plough" means open grassland on good, well-drained, gentle ground,
lying as grass until a settlement breaks it. Good soil under woodland is kept on
each cell (`soil`), so clearing woodland can add fields later.

**Rivers and meres.** Water runs downhill from cell to cell. Each region also has a
river entering from beyond its edge (its catchment drawn by kind: 80 to 900 km² in a
vale, 10 to 160 in the uplands). A cell with 3 km² or more draining through it has a
stream, wider as more land drains through it (1.5 m per square root of km², up to
60 m). A hollow with no way out holds a mere. About 37 cells in every 100 have a
stream or river.

#### Resources and how they vary

Finite deposits stay where they are until someone digs them (none do at R1):

| Deposit | Where | Per 100 km² (median over 30 marches) |
| --- | --- | --- |
| Building stone | bare rock (13 t per m²) and steep high moor | about 14 million t in a vale or wooded country, 94 million t in the uplands |
| Clay | about a third of low, wet cells, a pit of 2 to 8 ha each | about 500,000 t |
| Iron ore | bog ore in 15% of marsh cells; ironstone in 4% of high cells | 5,000 to 160,000 t, very uneven |
| Peat (dried) | marsh, and moor on the highest third of the land | 2.4 to 4 million t |
| Salt | a brine spring in 30% of vales, 8 to 10% of other regions | 20 to 80 t a year, refilling yearly |

Resources that regrow, at the rates below, each scaled by the year's growth:

| Resource | Rule | Per 100 km² (median) |
| --- | --- | --- |
| Standing timber | up to 150 t per ha of woodland; grows about 3 t per ha a year at half that, little when near it | 260,000 t (upland) to 850,000 t (wooded) |
| Fallen wood and brush (firewood) | 1.5 t per ha of woodland falls each year; a quarter of what lies rots each year | 10,000 to 32,000 t lying |
| Wild food (greens, berries, nuts, mushrooms, roots) | 40 kg per ha of woodland a year, 20 on heath and marsh, 10 on grass; most in late summer and autumn, none in winter; spoils if not gathered in its month | 185 to 280 t a year |
| Fish | up to 150 kg per ha of water; grows half again a year when depleted, in warm months | about 8 t |

#### Wild animals

Each species has a capacity: how many the land holds in an ordinary year, from
heads per 100 km² of each kind of land. Medians per 100 km² over 30 marches:

| Species | Vale | Upland | Wooded | How they live |
| --- | --- | --- | --- | --- |
| Red deer | 400 | 380 | 560 | 0.7 calves per hind in June; 10% die a year of age and illness |
| Roe deer | 700 | 490 | 870 | 1.6 kids per doe in May; 20% |
| Wild boar | 210 | 160 | 280 | 4.5 piglets per sow in April; 35% |
| Brown hare | 1,390 | 1,090 | 830 | three litters of 1.8, March to July; 30% |
| Wildfowl | 620 | 390 | 430 | 5 young per hen in May; 30% |
| Wolf | 2 | 3 | 3 | a litter of 5 for 15% of wolves (the breeding pairs), if fed; 20% |
| Fox | 170 | 140 | 155 | 4 cubs per vixen in April; 40% |

- **Births slow as the land fills:** young are multiplied by 1 − (heads ÷
  capacity)³ for deer, and 1 − heads ÷ capacity for the fast breeders (boar, hares,
  wildfowl), so a big litter doesn't overshoot.
- **The lean month.** In February, half of any excess over this year's capacity
  dies. Grazers' capacity moves with last year's growth: a 60% year gives 76%.
- **Hunters.** Wolves need 3 kg of meat a day and foxes 400 g. Wolves find 5% of it
  and foxes 70% as small prey and carrion that isn't counted; the rest they take
  from deer, boar, hares and wildfowl, by preference times numbers. All hunters
  together take at most 3% of a prey species a month. A hunter that eats under half
  its need risks dying of hunger, and breeds less when poorly fed. Wolves and foxes
  are held by territory, not by the year's growth.
- **Wanderers.** Each January, if a species is under a quarter of its capacity, and
  the land holds at least 2, a few wander in from beyond the region's edge (2 to 6
  by species).
- Every year, each species gets a record with its numbers and the reason for each
  birth and death, in plain words.

A dale (25 km²) is too small to hold a wolf. A hundred holds 2 or 3, not a pack.

#### Seasons and weather

A 365-day calendar from 1 January, with twelve months and four seasons. Each day
has a temperature (the month's mean, plus the year's kind, plus a spell that
carries over from day to day), whether it rains and how much, and the soil's water
(rain in, evaporation out by temperature, up to 100 mm held). Growth each day
depends on warmth (none below 5 °C, full at 15 °C) and soil water (down to 35% when
dry, half when waterlogged). A year's **growth index** compares its growth with an
ordinary year's.

| Kind of year | Chance | Change | Growth (average and range over 20 years) |
| --- | --- | --- | --- |
| Good | 20% | 0.5 °C warmer, 5% more rain | 107% (88 to 130) |
| Ordinary | 50% | | 98% (78 to 123) |
| Poor and wet | 10% | 1.6 °C colder, 25% more rain | 92% (82 to 106) |
| Poor and dry | 10% | 0.4 °C warmer, 22% less rain | 79% (67 to 97) |
| Bad: cold and endless rain | 6% | 2 °C colder, half again the rain | 79% (70 to 92) |
| Bad: drought | 4% | 0.8 °C warmer, 40% less rain | 62% (51 to 73) |

An ordinary year averages 9.6 °C and about 770 mm of rain. These are placeholders
for a lowland temperate climate until ChatGPT's G1.17 figures replace them. The
weather drives regrowth and wildlife now; crops, spoilage, travel, illness and fuel
join at R3.

#### The check: 10 empty years for every size

`python3 -B tools/stress_region.py --seeds 1,2,3,4,5,6,7,8,9,10 --summary` (four sizes
times ten seeds, ten years each). A species counts as **settled** if at every year's
end it is between a quarter and one and a half times its capacity (Claude's test,
for review).

- **40 of 40 regions settled.** No species died out or exploded in any of them.
- Grazers end each year at 50% to 120% of capacity, falling after poor and bad years
  and recovering after good ones. The deepest falls were in a shire that drew three
  droughts in a row: deer dropped from about 93% to 60% of capacity, then began to
  recover.
- Hares and wildfowl sit lower (50% to 98%), because foxes keep them down.
- Wolves and foxes stay at 90% to 110% of their territory capacity. In a hundred,
  2 or 3 wolves move between 50% and 150% of a capacity of 2.
- Standing timber creeps up about 1% in ten years as the woods near their limit.
  Fallen wood swings by up to a quarter with the years. Fish stay at what the water
  holds; when a test takes three quarters of them, they regrow in a few years.
- Finite deposits are unchanged, with nobody digging.
- Fifty-year runs of a hundred and a march also stayed settled, with drift of
  ±13% at most.
- **Speed and size:** ten years of a shire take about 0.1 s, plus 0.4 s to make it
  and run its 30 settling years. Saves are 53 KB for a dale, 76 KB for a hundred,
  165 KB for a march and 520 KB for a shire.

**What R1 does not do yet:** nobody lives in the region, so nothing is dug, felled,
gathered, fished or hunted, and no land is cleared (R3). Travel and distances come
at R4. Hunters are held by a fixed territory, so they never boom or crash. The
freezing-day count uses the day's mean temperature, so it counts freezing days, not
nights with a frost (about 8 a year).

**Numbers set by Claude, for the user to review (all in `data/region.json`):** the three kinds, their chances and their mix of
land; how terrain shares the land; stream and river widths and meres; every deposit's
amount and chance; timber's maximum and growth, fallen wood, wild food yields by land
and month, and fish; every species' capacity on each kind of land, births, birth
month, death rate, carcass, the crowding rule, the lean month and the half of the
excess that dies there, the weather effect of 60%, hunters' food needs, own foraging
and prey preferences, the 3% monthly hunting limit, hunger deaths, and the
wanderers; the 30 settling years; the 30% variation around a kind's mix; all the weather figures (monthly temperatures,
spells, rain chances and amounts, soil water, evaporation, growth thresholds, kinds
of year); and the settled test of a quarter to one and a half times capacity.

### Regions: R2, what a region can support (`region-1`, 2 December 2026)

`runtime/region_support.py`, the `support` section of `data/region.json`,
`tools/support_region.py`, tests in `tests/test_region_support.py`. An estimate
over a whole year, not a simulation; it changes no region and no world.

**Region sizes adopted (user, 2 December 2026, U7): dale 25 km², hundred 100 km²,
march 400 km²; later the same day, the user added the duchy, 120 by 120 km
(14,400 km²), as the largest.** The shire (1,600 km²) stays as a size between them. The people figures below are for the first three, ten seeds each.

#### How many people the land feeds and warms

- **Need:** 2,059 kcal a person a day: the engine's daily needs averaged over a
  generated settlement's ages and jobs.
- **Grain:** land fit for the plough gives 93 kcal a square metre a year, about
  1.2 people a hectare. That comes from the real yields in `materials.json` (each
  crop four times its seed, once a year; not the faster play-scale harvests) and
  the settlement generator's crop mix. A third lies fallow, and 15% is lost to
  spoilage and pests.
- **Animals:** oxen need 0.2 m² of pasture for each m² of ploughland, taken first.
  The rest of the grazing feeds cows, sheep and goats: 30 kcal a m² on good pasture,
  8 on heath and moor, 6 on marsh and 2 in woodland.
- **Wild food:** 30% of wild food is gathered. Grazing animals are taken at 15% of
  the land's capacity a year, and fish at 30% of what the water holds.
- **Fuel:** 650 kg of wood a person a year. Managed woodland gives 4.5 t a hectare
  a year (fallen wood plus timber's best growth). Peat counts at 80% of wood,
  spread over 300 years.
- **"As found"** uses the land as it is. **"Cleared"** turns woodland on good,
  gentle ground (soil 450 or more, slope under 40 m a km) into fields, best soil
  first, until woodland is down to 15% of the region. A **drought year** is the
  as-found land at 60% growth.

People the land can carry, at bare need (lowest, median and highest over the seeds):

| Size | Kind | As found | Per km² | Cleared | Drought year |
| --- | --- | --- | --- | --- | --- |
| Dale | vale | 1,035 to 1,351 (1,264) | 41 to 54 | 1,310 to 1,578 | 622 to 810 |
| Dale | upland | 603 to 699 (646) | 24 to 27 | unchanged | 362 to 419 |
| Dale | wooded | 607 to 649 | 24 to 25 | 864 to 941 | 364 to 390 |
| Hundred | vale | 4,237 to 6,104 (5,139) | 42 to 61 | 5,750 to 6,922 | 2,544 to 3,663 |
| Hundred | upland | 2,881 to 3,111 | 28 to 31 | unchanged | 1,730 to 1,867 |
| Hundred | wooded | 2,324 to 2,987 | 23 to 29 | 4,070 to 4,085 | 1,395 to 1,795 |
| March | vale | 19,766 to 24,572 (21,216) | 49 to 61 | 25,358 to 28,546 | 11,866 to 14,747 |
| March | upland | 11,161 to 12,243 (11,790) | 27 to 30 | 11,932 to 12,243 | 6,702 to 7,352 |
| March | wooded | 9,409 to 12,506 (9,486) | 23 to 31 | 26,594 to 28,952 | 5,649 to 7,509 |

- **Food is always the limit.** Every region has fuel for about 7 to 22 times the people
  its food can feed.
- In a vale, grain gives about 85% of the food. In the uplands, animals give half.
  Wild food, game and fish together give 2 to 6%.
- Clearing helps wooded country most (a wooded march nearly triples). Upland woods
  stand on poor or steep ground, so clearing adds almost nothing there.
- For comparison, England had about 15 people per km² in 1086 and perhaps 35 at its
  medieval peak around 1300. Those figures include towns, lords, rents and bad
  years, so a bare-need maximum of 25 to 60 per km² as found is about what to expect.

#### Where settlements can stand, and how many fit

**Adopted (user, 2 December 2026):**
- **At its largest, a region can be a duchy,** holding several cities and,
  spread out among them, towns, small and large villages, and hamlets.
- **Size levels:** hamlet, small village, large village, town and city. The people
  bounds are Claude's, for review: hamlet up to 50, small village up to 200, large
  village up to 500, town up to 2,000, and city above that.
- **The founding rule:** settlements stand at least 4 km apart. A larger
  settlement gets more land, so a new settlement must stand further from an older
  one's centre.

**How the founding rule works.** A settlement claims a circle of land around its
centre. Its area is the settlement's people, times the land it takes to feed and
warm one person in that region, times 1.5: half again its need, for commons, woods
and growth (**adopted by the user, 2 December 2026**; the other numbers here are
Claude's, for review). A new settlement must stand at least 4 km from every
centre, and its own claim must not overlap any other's. A newly founded settlement
counts as 30 people, so between small places the 4 km is what decides. Beside a
town of 3,000 in a vale, a newcomer must stand about 5 to 6 km away.

A site also needs water in or beside its cell. Sites are taken best first, judged
by the land within 2 km. A settlement feeds from land within 3 km of its centre,
about 40 minutes' walk.

Results (lowest, median and highest over six seeds):

| Size | The cap: settlements that can be founded | If each grows to its land first | People in them | Hamlets / small villages / large villages / towns / cities (median) |
| --- | --- | --- | --- | --- |
| Dale, 25 km² | 1 to 2 (1) | 1 to 2 | 600 to 1,120 | 0 / 0 / 0 / 1 / 0 |
| Hundred, 100 km² | 4 to 7 (5) | 4 to 6 (5) | 1,400 to 2,600 | 1 / 2 / 1 / 1 / 0 |
| March, 400 km² | 19 to 22 (21) | 15 to 20 (19) | 4,900 to 10,600 | 3 / 8 / 3 / 6 / 0 |
| Shire, 1,600 km² | 76 to 82 (77) | 66 to 73 (70) | 19,000 to 39,000 | 9 / 29 / 11 / 19 / 0 (up to 3) |
| Duchy, 14,400 km² | 656 to 668 (661) | 578 to 588 (587) | 164,000 to 334,000 | 70 / 237 / 110 / 189 / 0 (up to 8) |

- Under the 4 km rule a dale holds only one or two settlements, because its first
  settlement takes the middle.

**Spacing raised (user, 2 December 2026, 11:53 PM Halifax):** "More spacing
actually, those places are very close together and don't leave room for them to
plausibly grow without amalgamation.. Let's do 5km base space between settlement
centers. Starting Settlements begin 10km apart as possible." So the founding rule's
minimum is now **5 km** between centres (`min_spacing_km`), and the settlements on
the map at the start stand **10 km** apart wherever the land allows
(`start_spacing_km`; closer, down to 5 km, only when no 10 km site is left). The
table above was made under 4 km. Under 5 km (ten seeds, lowest, median, highest):

| Size | The cap | If each grows first | People in them |
| --- | --- | --- | --- |
| Dale | 1 | 1 | 600 to 1,350 |
| Hundred | 4 to 5 (4) | 4 to 5 (4) | 1,160 to 3,000 |
| March | 12 to 15 (14) | 12 to 15 (14) | 3,500 to 11,000 |
| Shire | 49 to 54 (52) | 49 to 54 (52) | 17,700 to 37,500 |
| Duchy | 430 to 447 (436) | 424 to 443 (436) | 152,000 to 343,000 |
- **Cities hardly appear from their own land.** Within 3 km's walk a site rarely
  feeds more than 2,000 people. A city needs food brought from further away:
  trade, markets and roads (R4). So the several cities of a duchy come at R4.
- Settlements that grow to fill their land hold about 40% of the land's bare-need
  maximum, because each claims half again what it uses and some land lies out of
  anyone's reach.
- How much land a larger settlement claims changes how many fit. At exactly its
  need (instead of half again) a march holds a median of 21 grown settlements, and
  at twice its need 15 (the user chose half again).

**The duchy is 120 by 120 km, 14,400 km² (user, 2 December 2026).** For comparison,
Normandy and Brittany were about 30,000 km² each, Brabant about 10,000, and the county
palatine of Lancaster about 4,800. A duchy is generated (with its 30 settling years)
in about 3 seconds and runs ten years in under 1 second; its save is about 4.3 MB,
the one save that is no longer small. Its 10-year empty check: 4 of 4 duchies
settled, every species between 55% and 102% of capacity. Simulating its 600 or so
settlements in full needs detail by distance (C1.5) and the speed work (C1.9).

**Numbers set by Claude, for the user to review (all in `data/region.json`,
`support`):** the 120-household mix used for need; a third left fallow; 15% grain
lost; oxen's pasture; grazing food by land; 650 kg of fuel a person; woodland's
4.5 t a hectare a year; peat at 80% over 300 years; the 30% of wild food gathered;
the 15% game take and 1,500 kcal a kg; the 30% fish take and 1,000 kcal a kg; the
clearing rule (soil 450, 40 m a km, 15% woodland kept); the 3 km reach, the 20-person
minimum and water within one cell; the spacing options; and the level options.

**What R2 does not do:** it doesn't simulate anyone; the figures assume bare need,
no hunger, no trade and no lords' share. Settlements are placed into regions at R3.


### The first duchy (`region-1`, asked for by the user, 2 December 2026)

**The request (user, 2 December 2026):** "let's make our first actual Duchy to use.
Topography, Climate, biome, and Populate Flora, Fauna, and resources, natural paths
made by animals, streams/rivers. A real area of land. Then 12 Hamlets, 5 small
villages, 3 large villages, 2 towns, and a site set centrally intended for the
founding of a city (that doesn't exist yet)." "A real area of land" is read as a
concrete, fixed map at true scale (120 by 120 km in 1 km² cells), the same every
time it is built. It is not a copy of a real place; that could be offered later.

**What was built.**
- **Mixed country** (`generate(..., kind='mixed')`, `region.json` `mixed_kind`). A
  duchy is not one kind of land. Two broad zone maps say how upland and how wooded
  each part is, and each cell blends the vale, upland and forest kinds by them.
  Broad valleys and ridges are added to the height. Single-kind regions are
  unchanged (checked against the previous commit).
- **Rivers and meres.** Water leaves the duchy only by the lowest quarter of its
  border. Hollows fill until they spill (no water is trapped), streams join into
  rivers, and a hollow 20 m deep or more holds a mere. Each river cell records where
  it flows to. Rivers can enter from beyond the border (1,500 to 6,000 km² of
  catchment).
- **Climate.** Temperature falls 0.6 °C for every 100 m of height
  (`lapse_dc_per_100m`); weather is as in R1.
- **Plants** (`region.json` `flora`). Each kind of land carries a named plant
  community chosen by wetness, height and soil (for example oak and ash wood on good
  low soil, birch and pine on poor high ground, alder carr by water). For now this
  is description: plants don't yet change yields (that comes with R3).
- **Animals and resources** as in R1: red and roe deer, boar, hare, wildfowl, wolves
  and foxes; stone, clay, iron, peat, a salt spring, timber, fallen wood, wild food
  and fish.
- **Animal trails** (`runtime/region_trails.py`, `region.json` `trails`). Paths by
  least effort over the land (slope, and crag, marsh and water are hard going): from
  the best grazing in each 5 km block to the nearest water, between neighbouring
  grazing grounds, and up to 12 red-deer routes from summer high ground down to
  winter woods. Roads can follow them later (R4).
- **The duchy plan** (`data/duchies/first-duchy.json`) and `runtime/duchy.py`:
  `build()` makes the duchy and places its settlements; `cast()` makes the people of
  any one settlement with the settlement generator, from its own seed, when it is
  played. `tools/make_duchy.py` draws the map and writes a summary.

**How settlements are placed.** First the city site: the cell within 20 km of the
middle, on a river at least 10 m wide, with the most land within reach; land for
2,500 people is kept around it. Then towns, large villages, small villages and
hamlets, each on the best-fed watered cell that obeys the founding rule (5 km apart
and outside every other settlement's land), stands 10 km from every other
settlement and the city site wherever the land allows (user, 2 December 2026), is 6 km or more from the border, leaves
towns 35 km from each other and the city site, and has enough unclaimed land within
3 km to feed its people.

**The first duchy as built (seed `first-duchy`).** 14,400 km², 55 to 537 m high.
Land: 24% fit for the plough, 18% rough grazing, 37% woodland, 13% heath and moor,
5% marsh and fen, 2% rock. Widest river 60 m; 91 mere cells; a salt spring; about
5,000 km² crossed by trails. Wildlife at day 0: about 53,000 red deer, 85,000 roe
deer, 26,000 boar, 410 wolves. Its land as found could feed about 565,000 people.

| Settlement | Level | People | Households | km from city site |
|---|---|---|---|---|
| (city site) | kept for a city | land for 2,500 | none yet | 0 |
| Wolding | town | 1,021 | 269 | 61 |
| Norhurst | town | 1,574 | 415 | 63 |
| Henmere | large village | 429 | 113 | 50 |
| Thornden | large village | 244 | 64 | 32 |
| Saltmere | large village | 222 | 58 | 59 |
| Wilstead, Chalworth, Gatfield, Cromstow, Astmere | small villages | 168, 155, 122, 93, 61 | 44, 40, 32, 24, 16 | 16 to 62 |
| Haling, Gatmere, Gatcombe, Penfield, Shelwell, Henthorpe, Stanhurst, Walbury, Crommere, Sheldon, Whitfield, Shelton | hamlets | 21 to 49 | 5 to 12 | 10 to 72 |

About 4,500 people in all. With 10 km spacing (user, 2 December 2026) every
settlement stands 10 km or more from every other and from the city site, so they now
spread across the north, west and south-east. The middle of the east is hill and
wood and holds no one at the start; that is open country for later founding. The save is about 6.9 MB with trails.

**Numbers set by Claude, for the user to review:** the zone maps (sizes 48 and
24 km, 30% upland, 35% wooded); the broad height (60, 30 and 15 km waves, 600, 300
and 100 m); water leaving by the lowest 25% of the border; 20 m for a mere; rivers
entering with 1,500 to 6,000 km² behind them; a 60% chance of a salt spring; 0.6 °C
cooler per 100 m; the plant communities and their limits; trail costs (base 10,
slope 0.3 per m a km, rock 40, water 25, marsh 12, woodland 4, heath 2) and 5 km
grazing blocks, 12 deer routes from the top quarter of the heights; the people
ranges (town 800 to 2,000, large village 220 to 500, small village 60 to 200, hamlet
20 to 50); the city site rule (within 20 km of the middle, a river 10 m or wider,
land for 2,500 kept); 35 km between towns; 6 km from the border; and every name,
including "the First Duchy", all placeholders for the user to replace.

**What this does not do yet:** nobody lives day to day in these settlements until
R3; there are no roads, markets or trade between them (R4); the city can't grow from
its own land and needs trade (R4).

### Regions: R3, a settlement in its region (`region-settle-1`, 2 December 2026, PROVISIONAL)

Built overnight on the user's instruction (2 December 2026, "Work on staging all
possible WorldWard work for the next 8 hours without stopping, I'll approve things in
the morning"). The profile is opt-in; nothing earlier changes meaning. Every number
is Claude's, for review; the harvest rule was adopted by the user on 2 December 2026 (fully, 40% to 140%).

`runtime/region_settlement.py`, `data/region_settlement.json`,
`tools/stress_region_settlement.py`, `tests/test_region_settlement.py`. A settlement
from the duchy (its own seed and households, `duchy.cast`) stands on its own cell
and lives on the land within 3 km (about 29 km²). Each day the region runs one day,
then the settlement.

- **What people take from the land comes out of the region's stocks within reach,**
  nearest cell first, in whole grams: timber, wattle and bark from standing timber;
  brushwood from fallen wood; stone from the stone deposits. Reed for thatch and hay
  are yearly allowances from the fen and the pasture within reach (600 g a m² of fen;
  300 g a m² of pasture and 40 g of heath), scaled by last year's growth. When nothing
  is left within reach, nobody can take it (`people.land_take`; without a region the
  land stays unlimited, as before). Timber and fallen wood grow back by R1's rules.
- **Wild food** in the woods, reedbeds and field edges is what the land within reach
  offers that month at that year's growth, of which people find 30% (R2's figure).
  So nothing is gathered in January and February, and most in September. Before, the
  settlement's woods gave the same amount every day of the year.
- **Common pasture** is limited to the grazing within reach (pasture, and half of
  the heath and moor).
- **Harvests follow the region's weather. ADOPTED by the user, 2 December 2026
  (7:10 AM Halifax): "Yes, fully (40% to 140%)"**, option A (`growth_index`). Options were: A each harvest scaled by the year's growth so far,
  40% to 140% (recommended, built as `growth_index`); B the same held between 70%
  and 120% (`softened`); C fixed, as before (`fixed`).
- A scenario can set a year's weather (`forced_year_kinds`, recorded as "set by the
  scenario being tested"), for the bad-year check.

**Results** (the first duchy, with `labour-1`, `cook-split-1` and `trade-1`; every
run conserves every stock):

| Run | People | Deaths | Poor: days short | Coin over the run | Notes |
| --- | --- | --- | --- | --- | --- |
| Henmere (large village), 1 year, on its own | 457 | 7 | 3.6% | +78% | the old fixed land |
| Henmere, 1 year, in its region | 457 | 7 | 3.3% | +74% | a poor, dry year (68% growth) |
| Henmere, 3 years, in its region | 482 | 36 | 4.7% | 99,060 to 283,763 farthings (+27% to +74% a year) | treasury 21,303 at the end |
| Henmere, drought year (bad_dry, 61% growth), no trader | 457 | 7 | 16.8% | 0% | the region's real bad year |
| Henmere, famine check (40% all year, no trader), on its own | 455 | 312 | 41.9% | 0% | |
| Henmere, famine check, in its region | 452 | 374 | 36.6% | 0% | less wild food than the old fixed land |
| Haling (hamlet, 25 people), 1 year | 25 | 0 | 19.5% | +16% | one poor household short 58% of days |
| Norhurst (town, 1,607 people), 1 year | 1,607 | 35 | 4.8% | +52% | 177 s for the year |

- **The steady-state target holds in the region** over 3 years: coin never falls,
  and the poor are short on 4.7% of days (target under 12%). But coin keeps piling up
  (the trade-1 open point): it nearly triples in 3 years.
- **A village of 457 hardly notices its land.** Its wood, stone and grazing are far
  more than it uses. The difference from the old fixed land is the wild food, which
  is now seasonal and smaller.
- **A town does notice it.** Norhurst felled 6,500 t of timber in a year, about 5% of
  all the standing timber within 3 km, and old woods grow back slowly. At that rate
  its woods would be gone in under 20 years. Its woodcutters fell all day whether
  the timber is needed or not, so most of it piles up unused; a felling rule (only
  what is needed or can be sold) is a question for later.
- **The region's drought year is much milder than the old famine check** (61% growth
  against a 40% harvest all year): 7 deaths against 312 to 374. The famine check
  kills most of the village with or without the region. Plots (`plots-1`) changed
  that to 7 deaths before; they join next.
- **The bad-year check. ADOPTED by the user, 2 December 2026 (7:11 AM Halifax): "Both: drought mild, 40% a
  true famine".** The engine is tested against both: the region's own drought year
  should be survivable with only mild losses, and the old 40% harvest all year is a
  true famine, where heavy deaths are expected.
- **In the town, roofs go unrepaired because the reed runs out.** Norhurst's
  community buildings fell to 39% in a year in its region, against 71% on its own.
  The cause: its thatchers cut the year's reed allowance (about 790 t from 1.3 km² of
  fen within reach) in the first weeks, much of it sold to the trader, and after
  that 133 to 149 repairs were blocked for want of thatch. Real thatch was mostly
  straw from the grain harvest, which the engine doesn't yet make. A question for
  the user: straw from the harvest as thatch, a reserve of reed kept for the
  settlement's own roofs, or leave it as a real limit.
- **The town's herds have too little grazing:** they would use 959 ha, and there are
  304 ha of grazing within 3 km, so the common pasture is cut to that.
- A save with the duchy is about 7 MB.

**Not yet:** hunting and fishing (no rule yet for people taking game and fish);
other settlements and their reach (R4); fields are play-scale (several crops a year)
and so take far less land than real ones, which is recorded but not limited.

### Home plots and settlement farms (`plots-1`, user, 1 December 2026)

`runtime/plots.py` and `data/plots.json`. The user's idea, after Manor Lords: homes have
sidelines worked alongside the household's main job, and settlements can own
farmland and animals and pay people to work them.

**Adopted rules (user, 1 December 2026, option A of three on each question):**

1. **A fixed allowance by home.** Each kind of home may keep, on its back plot:

   | Home | Garden | Hens | Pigs | Goats | Cows | Apple trees | Beehives |
   | --- | --- | --- | --- | --- | --- | --- | --- |
   | Hovel | 100 m² | 6 | 0 | 1 | 0 | 0 | 0 |
   | Cottage | 200 m² | 12 | 1 | 2 | 0 | 2 | 1 |
   | Longhouse | 400 m² | 16 | 2 | 4 | 2 | 6 | 2 |
   | Timber house | 600 m² | 20 | 4 | 4 | 2 | 12 | 4 |
   | Manor hall | 1,500 m² | 30 | 8 | 6 | 4 | 30 | 8 |

   Larger herds (sheep flocks, oxen, horses, more cattle) stay pasture farming.
2. **Chores: whoever is at home first, then workers.** Elders, children aged 8 and
   over, and adults outside their working hours do the plot's work, oldest first.
   A worker gives up a working hour only when the chores that must be done today
   are more than the household's free hours left today. Animal care is real work
   under this profile, instead of the old two free hours a day per adult.
3. **Settlement farms pay money wages and the settlement keeps the produce.**
   Farmhands, swineherds and cowherds are standing places, filled monthly at the
   adopted wages (6 kg of barley's worth a day, 8 kg at harvest), paid in money
   for the hours worked.
4. **Villages and towns start with a farm, and the council grows it.** Hamlets have
   none. The council may grow the farm when the funds hold 90 days of wages for the
   larger farm:

   | Settlement | Fields | Animals | Workers |
   | --- | --- | --- | --- |
   | Village | 2,500 m² of wheat | 12 pigs | 2 farmhands, 1 swineherd |
   | Town | 7,500 m² of wheat | 30 pigs, 8 cows | 6 farmhands, 1 swineherd, 1 cowherd |

   Each growth adds 1,250 m² of wheat (seed bought by the treasury), 6 to the pig
   herd's target and one farmhand's place, up to 7,500 m² in a village and
   20,000 m² in a town. It is a council proposal like any other, minuted.

5. **The farm sells its produce and keeps its own purse** (user, 1 December 2026,
   option A of three).
   - The purse starts with 60 days of the farm's wages.
   - The farm offers all its food at the weekly market. The steward's store takes the
     usual harvest tithe from it, like any farm.
   - Wages come from the purse, then the treasury.
   - Once a month, takings above 90 days of wages go to the treasury.

   The alternative (`produce: "store"`, with the farm's account set to
   `commons-store`) puts the produce into the steward's store, which only sells
   beyond 60 days of the settlement's food. In tests, that left the treasury empty in
   about 25 days, and the workers left unpaid before the first harvest.

**What the profile does:**
- **Building the world:** each household's home animals are raised to its
  allowance, with winter hay for any added grazers, and the common pasture grows to
  match. Its garden becomes beds of 100 m² (cabbage, onions, turnips in turn) with
  their seed. Established homes start with bearing trees and their hives; new
  households start with none.
- **Orchards:** a tree bears from its 5th year, about 40 kg of apples a year. Picking
  (3 hours a tree) is done between days 240 and 300, and the apples come in as they
  are picked. Pruning (1 hour a tree) is done in the first 60 days of the year. An
  unpruned orchard gives 75%.
- **Hives:** about 80 seconds of care a hive a day. Honey is taken between days 200
  and 240 (2 hours a hive), about 8 kg a hive, scaled by how well the hives were
  looked after that year.
- **Butter at home:** milk beyond half a litre per person is churned in batches of
  at least 4 litres (milk keeps about two days). About 22 litres make 1 kg, taking
  2 hours per kilogram.
- **Cull:** home hens, pigs and goats are culled to the home's allowance, and the
  farm's animals to the farm's herd target.
- **Farm workers:** each month, empty places go to adults aged 16 to 59 from poor
  and modest households, shortest of food first. The candidates are farmers,
  foragers, woodcutters, hurdlers and thatchers who are not officers or servants,
  and never a household's only farmer. From 08:00 to 16:00:
  - herders tend the farm's animals first, then make hay in summer when winter hay
    is short;
  - farmhands work the fields (harvest, tend, sow) first;
  - then anyone churns the farm's milk.

  An hour with no farm work is spent on their own work, unpaid. A worker unpaid
  for 14 days leaves. The treasury replaces the farm's worn-out tools.

**Numbers Claude set, for the user to review (after the features are in):** all the
allowance amounts, bed size and garden crops, tree and hive yields and hours, the
pruning penalty, the butter ratio, batch and drinking reserve, the chore ages and
hours, the farm sizes and staffing, the 60 days of starting wages, the 90-day
growth reserve and growth steps, hiring rules, and the 14-day quitting rule.

**Results** (one year each, with `labour-1` and `cook-split-1`, compared with the
same settlement without `plots-1`; every run conserves every stock):

| Settlement | Poor households: days under 5 days of food | Households over 10% of days short | Bad debts | Deaths |
| --- | --- | --- | --- | --- |
| Hamlet, 20 households | 14.3% → 2.3% | 3 → 1 | 2 → 1 | 1 → 1 |
| Town, 124 households | 4.2% → 2.2% | 8 → 5 | 5 → 5 | 16 → 16 |
| Town, 124 households, 70% harvest | 18.0% → 8.3% | 48 → 13 | 47 → 17 | 16 → 16 |
| Town, 318 households | 2.1% → 0.7% | 13 → 6 | 13 → 9 | 32 → 32 |

**Readiness checks** (2 December 2026: 80 households, seed 7, with `labour-1` and
`cook-split-1`, as in the coordinator's checks; without → with `plots-1`):

| Run | Deaths | Poor households: days short | Households over 10% of days short | Bad debts | Median money at the end (comfortable / modest / poor, farthings) |
| --- | --- | --- | --- | --- | --- |
| 1 year | 7 → 7 | 12.1% → 2.9% | 12 → 4 | 9 → 4 | 1,955 / 427 / 8 → 1,777 / 322 / 160 |
| 3 years | 19 → 19 | 20.1% → 4.3% | 23 → 8 | 23 → 9 | 4 / 6 / 0 → 1,615 / 913 / 29 |
| Famine (40% harvest, no trader, 1 year) | 244 → 7 | 49.5% → 52.0% | 82 → 77 | 0 → 0 | — |

- **Over three years** the plots stop the slide the coordinator found: comfortable
  and modest households keep their money instead of ending with almost none.
- **In the famine** people are still hungry about as often, but almost nobody dies.
  This is mostly the gardens. They use the existing vegetable figures (100 m² of
  cabbage gives about 300 kg a month at play scale), and every home now has 100 to
  600 m² of them, where before 70% of homes had 100 m². A 40% harvest is now
  probably too gentle, which is a balancing question for the user.
- No pies or cakes in the 80-household village; bread rises from 271 kg to 609 kg.

- **What the plots produce** in the 124-household town in a year: 22.6 t of apples,
  1.6 t of honey and 2.4 t of butter (2 kg without the profile). Eggs rise from
  4.1 t to 5.8 t, and fresh meat from 15.9 t to 37.4 t.
- **Chores** take about 165,000 hours a year, done by people at home. Workers give
  about 7,200 hours, about 4%.
- **The settlement farm does not pay its way yet.** The town's farm worked about
  8,600 hours and paid 5.1 t of barley's worth in wages. It ended the year owing
  2.3 t, and workers quit 56 times as pay ran out.
  - Its grain and meat sell only to households that are short of food or want
    variety at the weekly market, and the trader buys no food.
  - These runs simulate one settlement on its own (user note, 1 December 2026). There
    are no neighbouring settlements making up a region, and no player settlement, to
    buy the farm's surplus. In a region the farm would have more buyers.
  - At today's yields a paid farmhand also grows less than their wage (about 4.9 kg
    of barley, or 6.5 kg of wheat, against a 6 kg wage).

  The user's direction is to balance once the features are in (1 December 2026).
- **Pies and cakes are now baked in the 318-household town:** 530 kg of meat pie,
  468 kg of apple pie and 320 kg of honey cake, against none without the profile.
  In the 124-household town there are still none. Its baker bakes pies only once the
  bread is at its target, and the bread never reaches it. Bread there fell from
  561 kg to 285 kg with the profile, cause not yet found.
- A year takes about 1.9 times as long to simulate with the profile (124
  households: 55 s against 29 s), because many more people now do real work each
  hour.

**Known gaps:**
- Trees and hives belong to the household record, not the building. A household
  that moves home or dies takes them with it.
- New households get no trees or hives and no starting animals.
- Starting herds give no milk until their first births (as before this profile).

### Home plots by circumstance (`plots-2`, 2 December 2026, PROVISIONAL)

The user's rule (2 December 2026): what a household keeps on its home plot depends on
its circumstances, and `plots-1`'s allowance by home becomes the upper limit. Built
overnight as the opt-in profile `plots-2` (`data/plots.json`); `plots-1` keeps its
meaning. Every number is Claude's, for review. `plots-1` (branch
`project-thread-6oxmye`) was merged into this branch first.

**What a home keeps** is its allowance, cut by each circumstance in turn:
- **affluence:** poor and new households keep half the allowance in animals, trees
  and hives, modest ones three-quarters, comfortable and wealthy the full allowance
  (gardens are not cut by wealth);
- **hands:** with fewer than 2 members aged 8 to 69 to do chores, half the pigs,
  goats, cows and hives;
- **settlement size:** in a large village 90% of the garden, pigs and cows; in a town
  70%; in a city 50%;
- **the site** (in a region): hives need at least 5% woodland within reach, pigs 2%
  (forage and pannage); otherwise none;
- **permission:** pigs on the common are allowed by custom; if not, half the pigs
  (outside hamlets); a cap on home animals can be set (none now). Not yet a council
  decision;
- **being able to support it:** a household under 5 days of food for 14 days running
  halves its animals, and one with under 75% of its winter hay after the grazing
  season halves its goats and cows. The usual cull sells or slaughters the rest.
- Every home keeps at least one garden bed.

Each home's limits are reviewed every 30 days, and every change is recorded with its
reasons. Below its limit a herd grows by its own births; above it, it is culled.
**Being able to build it** is only partly in: new households start with no trees or
hives, as before, but building a sty, hen-house or hives with materials and labour
is not yet modelled.

**The settlement farm** (fix for `plots-1`'s farm emptying the treasury). **ADOPTED by
the user, 2 December 2026 (7:10 AM Halifax): "Only from the farm's own purse"**, option
A. Options were: A wages only from the farm's own
purse, and it hires only the workers the purse can pay for 30 days (built); B purse
then treasury, as in `plots-1`, with a reserve kept for community work; C farm
workers paid a share of the produce. Under A the council grows the farm only when its
purse holds 90 days of the larger wage bill.

**Results** (Henmere, 457 people, in its region, with `labour-1`, `cook-split-1` and
`trade-1`; every run conserves every stock):

| Run | Deaths | Poor: days short | Treasury at the end | Coin |
| --- | --- | --- | --- | --- |
| 1 year, no plots | 7 | 3.3% | 8,283 | +74% |
| 1 year, `plots-1` | 7 | 3.0% | **0** (workers quit unpaid 8 times) | +75% |
| 1 year, `plots-2` | 7 | 2.4% | 7,889 | +77% |
| 3 years, `plots-2` | 36 | 3.2% | 12,370 | +77%, +43%, +31% |
| Drought year (61%), no trader, `plots-2` | 7 | 4.5% | 6,650 | 0% |
| Famine check (40% all year, no trader), no plots | 374 | 36.6% | 6,855 | 0% |
| Famine check, `plots-2` | 97 | 47.1% | 7,621 | 0% |
| Norhurst (town, 1,607), 1 year, `plots-2` | 35 | 2.5% | 28,852 | +65% |

- **The treasury no longer empties.** With `plots-1` it was at 0 by the year's end;
  with `plots-2` it keeps about 7,900 after a year and 12,400 after three.
- **But the farm itself stalls.** Its purse pays 60 days of wages (2.9 t of barley's
  worth), then runs dry before its takings cover the wages; its 8 workers quit, it
  hires nobody after that, and over three years its pigs and cows die out. It still
  owes its first workers 496 kg. At today's yields a farmhand grows less than their
  wage (found in `plots-1`), so a farm that must pay its way cannot. That is a
  balancing question for the user (yields, wages or the farm's size).
- **Homes keep less, and bad years bite harder than under `plots-1`:** the famine
  check kills 97 of 457 (21%), between `plots-1`'s 7 (with the old forage) and 374
  without plots. Limits changed 69 times in an ordinary year and 307 times in the
  famine, as hungry households cut their animals.
- Over three years comfortable households' coin halves (32,792 to 15,888) while the
  poor's grows (512 to 103,460): wages and servants move coin downwards, and coin in
  all keeps piling up (the trade-1 open point).
- In the town, a year takes 270 s with `plots-2` (177 s without).

### Regions: R4, several settlements, roads and trade (2 December 2026, PROVISIONAL)

Built overnight, after R3. Opt-in; nothing earlier changes meaning. Every number is
Claude's, for review; the trade rule waits for the user's choice.

- **The whole duchy lives at once** (`region_settlement.found_all`, `advance_all`;
  `tools/stress_duchy.py`). Each settlement is made from its own seed and households
  and stands on its own cell. The region runs once a day, then every settlement.
  Where two reaches overlap, each cell belongs to the nearer settlement (with 10 km
  between starting settlements they don't overlap in the first duchy).
- **Roads** (`runtime/region_roads.py`, `region.json` "roads"; drawn on the map).
  Each settlement is joined to its nearest settlement of a larger level, and the
  towns and the city site to each other. Each road follows the least effort over the
  land, like the animal trails, and ground already crossed by trails costs 70% of
  its usual effort, so roads tend to follow them. Walking speed is 4.5 km an hour on
  easy ground, slower in proportion to the effort. The first duchy has 23 roads,
  654 km in all: for example Henmere to Wolding 15 km (2.8 hours), the city site to
  Norhurst 69 km (16.4 hours), Wolding to Norhurst 129 km (27 hours). Which places
  are joined is Claude's choice, for review.
- **The leader rule** (adopted by the user, 2 December 2026): the first settlement
  to be 2 size levels bigger than every other becomes the region's de-facto leader
  (`region_roads.leader`). The first duchy has none: its two towns are the same level.
  The city site counts once it has people.
- **Trade between settlements** (`runtime/region_trade.py`,
  `data/region_trade.json`, profile `carrier-1`). **ADOPTED by the user, 2 December 2026 (7:11 AM Halifax):
  "Carriers on the roads"**, option A. Options were: A carriers on the roads (recommended, built); B households walk to the
  weekly market of any village or town within a day's walk; C each settlement keeps
  its own abstract trader. Under A each town is a hub, and every other settlement
  belongs to the town nearest by road. Each carrier has a lasting stock of goods and
  coin. Weekly, at its hub, it sells beyond the region what is not food and not an
  import (and food beyond two visits' worth) at 80% of the published price, then
  buys outside goods (salt, iron, lead, preserved food, tools, seed, grain) up to one
  ordinary visit's worth for each settlement it serves, keeping a reserve of coin.
  Then it visits each settlement of its circuit as that settlement's trader. Time on
  the road within the week is not counted. Goods and coin are conserved across the
  settlements and the carriers.

**Results: the first duchy for one year** (22 settlements, 4,526 people, a poor, dry
year; `labour-1`, `cook-split-1`, `trade-1`; every run conserves every stock):

| Run | Deaths | Poor: days short | Coin | Time |
| --- | --- | --- | --- | --- |
| Each settlement with its own trader | 88 | 4.3% | 967,160 to 1,499,766 (+55%) | 425 s |
| With carriers (`carrier-1`) | 88 | 4.3% | 967,160 to 1,501,484 (+55%) | 423 s |
| Own traders, with `plots-2` | 88 | 1.8% | 982,280 to 1,644,204 (+67%) | 670 s |

| Three years, with `plots-2` and carriers | 282 | 3.0% | 982,280 to 2,890,778 (2.9 times) | 36 min |

- Most deaths are of age; the same 88 in every one-year run.
- **Over three years the whole duchy meets the steady-state target:** coin never
  falls, and the poor are short on 3.0% of days (no settlement above 6.7%). But coin
  nearly triples: the carriers took 2.17 million farthings from beyond the region,
  for timber above all (Wolding felled 12,200 t and Norhurst 18,800 t in three
  years), and paid out 0.26 million.
- **Hamlets are where the poor go short:** Stanhurst 28% of days, Haling 20%,
  Gatcombe 15% without plots; with `plots-2` none is above 6%.
- **The coin pile-up is the region selling wood abroad.** With carriers the coin
  still rises 55%: the carriers sold 720,000 farthings of goods beyond the region in
  the year, almost all timber, wattle and thatch, and bought 184,000 of outside goods.
  The difference is what the settlements gained. The old trader did the same
  (his demand at fixed prices was the source of the new coin). A remedy is for the
  user: moving prices when supply is high (C3.1), a cap on what outsiders buy, or a
  felling rule (woodcutters cut only what is needed or can be sold).
- **Carriers change little yet,** because under `trade-1` as adopted the trader buys
  only timber, wattle and thatch, so no food moves between settlements. Grain trade
  between them would need `trade-1`'s grain option, which is off.
- **Speed:** a year of the whole duchy takes about 7 minutes (11 with `plots-2`). For
  play this needs detail by distance (C1.5) and the speed work (C1.9).

**Not yet:** migration between settlements (a rule for the user), the carrier's
travel time, new settlements founded during play, and the city.

**Earlier profiles keep their meaning** (checked 2 December 2026): a settlement on
its own, without any of the new profiles, gives exactly the same stocks, people,
households and ledger after 40 days on this branch as on main (3.5.9.2), for an
ordinary 120-household run with `labour-1`, `cook-split-1` and `trade-1`, a plain
40-household run, and the famine case.

**Speed work (C1.9, 2 December 2026).** Two changes, neither of which changes any
result (checked by comparing every stock, person and ledger line before and after,
for an ordinary 120-household run, a `plots-2` run, a plain run and a 420-household
town):
- A whole duchy can run its settlements side by side on several processor cores
  (`tools/stress_duchy.py --workers N`). Without carriers each settlement touches only
  its own land, so the results are the same as running them one after another. A year
  is about 2.3 times faster; the largest town sets the pace.
- Each household's fields are looked up directly instead of searching every field in
  the settlement. A 420-household town runs 32% faster (20 days in 10.0 s, against 14.7 s).
The rest of the time is now spread thinly over the hourly work, so the next real step
is detail by distance (C1.5): settlements far from the player run day by day instead
of hour by hour. That needs the user's rule on what is simplified.

### Detail by distance: daily summary (C1.5, 2 December 2026)

**ADOPTED by the user, 2 December 2026 (7:11 AM Halifax): "Daily summary when far away".** The 10 km and the
9 o'clock start of the working block stay Claude's numbers, for review.

Built overnight on the card's recommended option, so it can be tried; **the user
chooses** (options: full detail everywhere, daily summary when far away, weekly
summary, paused until the player nears). Opt-in: nothing changes unless a region
run says where the player is (`region_settlement.set_focus`, or
`tools/stress_duchy.py --focus <settlement id>`). Without that, every result is
exactly as before (checked by fingerprint on four runs).

**What it does.** A settlement more than 10 km from the player lives each person's
waking day in two blocks instead of sixteen separate hours: their working hours at
one go (starting at 9 o'clock when that falls within their job's hours), then the
rest of the waking day (chores, plots, idleness). The same rules run, with an hour
standing for the block's length; meals, markets, the trader, theft at night, births
and deaths still happen at their usual hours; every stock is still counted. A
planned hour of fuel gathering comes off the start of the block. Hired labourers
are paid for the hours of their block, at most a day's wage. Each change of detail
is recorded with its reason.

**Claude's numbers, for review:** the 10 km distance (`region_settlement.json`
'detail') and the 9 o'clock start of the working block (`jobs.json`
'daily_summary').

**What the runs show** (120 households, `labour-1`, `cook-split-1`, `trade-1`,
one year, full detail against daily summary):

| Run | Deaths | Poor short of food (% of days) | Coin change | Time |
| --- | --- | --- | --- | --- |
| Ordinary year, full | 13 | 1.7 | +64% | 30 s |
| Ordinary year, summary | 13 | 2.4 | +66% | 20 s |
| With `plots-2`, full | 13 | 0.4 | +66% | 47 s |
| With `plots-2`, summary | 13 | 1.7 | +66% | 26 s |
| Famine (40%, no trader), full | 353 | 36.5 | 0% | 34 s |
| Famine, summary | 380 | 35.5 | 0% | 27 s |

So the summary runs about 1.5 to 1.8 times faster, and a summarised settlement
behaves much like a full one: the same deaths in an ordinary year, coin within two
points, the poor a little more often short, hired hours about 10% higher, and
about 8% more deaths in a famine. **Speed is well short of my earlier estimate of
ten times:** meals, cooking and the records kept for each meal now cost as much as
the work itself. Going further would mean settling meals once a day too (a weekly
summary would need a different design), which is the user's call.

**The whole duchy** (22 settlements, 4,526 people, one year), with the player at
Henmere and the other 21 settlements in daily summary, shared over 4 processor
cores: **117 seconds** (against 425 s for the same year in full detail on one core
before this work), 88 deaths (88 in full detail), the poor short on 4.5% of days
(4.3% in full detail).

### R5 preparation: the player's grant within the cap (2 December 2026)

**ADOPTED by the user, 2 December 2026 (7:11 AM Halifax): "Any lawful site the player picks".**

The adopted region rules leave room under each region's cap for the player's
grant. Where the grant may be is the user's choice (card in the thread): any lawful
site the player picks (recommended, **built as provisional**), the best free site
only, only sites 10 km from every settlement, or a manor inside an existing village
(not built: it needs rules on how much land and from whom).

**As built** (`runtime/region_grant.py`, `region.json` 'grant'): a grant is the site
of a new settlement of 30 people (`founded_people`). A place the player names is
granted if it obeys the founding rule (5 km from every centre, outside every claim,
room for its own claim) and has water in or beside its cell; otherwise it is refused
with the reason. With no place named, the best free site is offered. Once no lawful
site is left the region is at its cap and every grant is refused. Each grant and
refusal is recorded in the region's records. `region_grant.room` counts how many more
settlements the cap still allows, the same way the cap is counted (best sites first,
each newly founded). The other two built rules are one line in the data file.

**What it shows in the first duchy:** beside its 22 settlements and the city site,
the founding rule still allows **430** more settlements, so the grant has wide room.
The best free site is in the far north, cell (56, 2), where the land within 3 km
would feed about 2,000 people. A place 2 km from Henmere is refused as too close.

**Not yet:** founding the settlement at the granted site with the player's people
(the R3 `found` call does that once the player's household is chosen), and the
grant's rights and duties (what the player owes, and who may take it back).

### The user's rules of 2 December 2026, 7:20 AM Halifax (`region-settle-2`, `plots-2`)

Four cards, each answered with the recommended option and built the same morning. A
settlement placed in its region now uses profile `region-settle-2` (`region-settle-1` is
kept unchanged for anyone who names it). The numbers are Claude's, for review
(`region_settlement.json`, `plots.json`).

1. **Straw from the harvest is thatch** (ADOPTED). When wheat, barley, rye or oats are
   harvested, the household also keeps about 1 kg of straw as thatch for each kg of grain.
   Result: Norhurst's community buildings stood at 71% after a year in its region, against
   39% before, when the reed ran out.
2. **The settlement farm hires only at sowing and harvest** (ADOPTED). Farmhands are taken on
   only while a farm field waits to be sown or harvested, and let go when every field is
   growing. The herders stay all year (Claude's reading: animals need daily care). Result:
   **the farm still stalls.** Over three years at Henmere it hired 13 times and paid 2.9 t
   of barley's worth in wages. Its places were left empty 961 times because its purse could
   not cover a month's wages, and at the end it had no workers and 91 kg of wages owed. Its
   0.75 ha of play-scale wheat cannot fund six hands at the adopted wage. This is a balancing
   question (yields, wage or farm size) for when the features are in.
3. **Moving wood prices and need-based felling** (ADOPTED). The trader pays its usual price
   for the first tonne (times the settlement's market size) of timber, wattle or thatch a
   settlement sells in 30 days, then 10% less for each further whole tonne, never below 20%.
   A woodcutter, hurdler or thatcher stops cutting once the household holds what it keeps
   plus one visit's order, and gathers food instead. Result: Henmere's coin still grows, but
   less: +38%, +24% and +20% in its three years (2.1 times in all, against 3.3 times
   before). The poor were short on 3.0% of days and 36 people died, so the steady-state
   targets hold except for the coin rule (no more than a 10% fall a year is met; the
   growth is the remaining question).
4. **Migration, both kinds** (ADOPTED; `runtime/region_migration.py`). A household with under
   5 days of food on 30 days running moves, with its food, coin, seed and tools, to the
   nearest settlement within a day's walk (30 km) that has spare land or work. That means
   under 10% of its households short and fewer people than its land feeds. Its animals pass
   to kin and its home falls vacant. An unmarried person aged 16 to 25 in a household of two
   or more has a 1 in 20 chance on their birthday of leaving for marriage or service, to a
   settlement with work within a day's walk, larger places drawing more. They take a
   wedding portion (30 days of food and a quarter of the household's coin) and join the
   household there with the most food per head. Officers, servants, farm workers, players and
   anyone away stay. What movers carry leaves one settlement's books and enters the other's,
   so each still conserves every stock. Whole-duchy runs split over several processes have
   no migration, because it joins settlements every day.

**The whole duchy for a year with all four rules** (22 settlements, `plots-2`, migration
on, one process, 404 s): 86 deaths (88 before), the poor short on 1.5% of days (1.8%
before), coin up 40%. 26 moves: 21 hungry households and 5 young adults. **Two things to
watch.** Some hungry households move back and forth: Norhurst to Astmere and back, and
Astmere and Shelton both ways. The destination test (under 10% of households short) does
not promise that the newcomers will eat. Young adults left far less often than 1 in 20 a
year would suggest, because few places pass the "has work" test.

**Newcomers get help first** (ADOPTED by the user, 2 December 2026, 8:55 AM Halifax; profile
`region-settle-3`, now the default for new settlements; `region-settle-2` keeps its old
meaning). A household that has just moved in is not counted toward moving on again for its
first 90 days there (Claude's number, for review): those days count as fed while it gets the
settlement's usual help (kin, then the steward, then the almshouse), and its count of hungry
days starts from nothing afterwards. Other options offered: stay until the first harvest or
180 days; never go back to the place left within 3 years; keep as is. **Result**, the same
duchy year: 16 moves instead of 26 (12 hungry households, 4 young adults), no household moved
straight back, 86 deaths (unchanged) and the poor short on 1.6% of days (1.5% before). One
household that moved from s2 to s10 on day 236 went back on day 355, 120 days later,
after the 90 days were up and still hungry.

### Contests, injuries and free text (proposals, 2 December 2026, NOT adopted)

Preparation for R5. Two opt-in prototypes in new files; current play is unchanged.

- **How deadly contests are (U2):** four profiles, `contest-1-forgiving`,
  `contest-1-grounded` (Claude recommends), `contest-1-harsh` and
  `contest-1-intent`, measured over 4,000 fights per situation. Full options and
  tables: `CONTESTS_AND_INJURIES_OPTIONS.md`. Code: `runtime/contests.py`, data:
  `data/contests.json`, measurement: `tools/contest_deadliness.py`. Under Grounded, a
  fist fight ends in a death about 1 time in 500 and a knife against bare hands about
  1 in 8 untended (1 in 13 with a healer).
- **Free text, engine side (C6.3):** interpretation format, action grammar, review
  (ready, one question, confirm, rejected), reactions with timing and distance,
  resolution through contests, and the what-happened record. Design and rule choices
  F1 to F4: `FREE_TEXT_ENGINE_DESIGN.md`. Code: `runtime/freetext.py`, data:
  `data/freetext.json`, profile `freetext-1`.
- **For review (all Claude's numbers):** everything in `data/contests.json` and
  `data/freetext.json`, listed with what each does in the two documents above: blow
  odds (55% base, 1% a point, 5% to 95%), condition penalties, position and reach,
  injury tables per option, yield and down limits, the day-3 crisis with a warning
  the day before, healer effects, closed-wound shares, reaction time (0.9 s), running
  speed (5 m/s average), wind-ups (punch 0.7 s, drawing a weapon 1.5 s), and the trait
  limits for stepping in (courage 40), striking first (temper 65), fleeing (courage
  under 30) and hitting back (temper 50).
- **Adopted (user, 2 December 2026):** U2 is **Grounded** (`contest-1-grounded`),
  and F1 to F4 are option 1 each: a warning in words before a risky attempt, no
  odds shown; every action in a turn in order, with a stopped attempt or a downed
  character ending the turn; the other person responds once after a blow;
  bystanders step in by their own rules. The figures inside remain Claude's, for
  review against research (G1.11, G1.20).
- *Earlier note, now superseded by the adoption above:* **Provisional overnight (2 December 2026):** Grounded
  is the provisional U2 profile for casts that select `freetext-1` without naming
  one, and F1 to F4 are built with Claude's recommended option each (warning words,
  all clauses in order, respond once, bystanders by their own rules); the other
  options are built too and are one line each in `data/freetext.json`.

### Pies and cakes: feast days and baking to order (`feast-1`, user, 2 December 2026)

`runtime/feasts.py` and `data/feasts.json`. **Adopted rule (user, 2 December 2026):** the user chose "Adopt feast-1 as built" over three alternatives: weekly orders only with no feast days until the calendar exists; orders without new trader goods; or keeping the old rule. The profile stays opt-in.
Worlds and saves without the profile keep **`none-1`** and behave exactly as
before (a 1-year run with no profiles, and one with `cook-split-1`, `labour-1` and
`trade-1`, give results identical to main). Opt in with
`"rules": {"feasts": "feast-1"}` (needs a cooking profile), or
`tools/stress_people.py --feasts feast-1`.

**Why no pies or cakes were ever baked** (cooked meals, above):
- Generated villages make no butter, honey or apples, and the trader brought none.
- The baker had no coin to buy ingredients, and nothing told it anyone wanted a pie.
- When it did try, it bought four batches of meat that spoiled while butter was missing.
- There were no feast days, so only comfortable and wealthy households wanted pies.

**What `feast-1` does:**
- **Orders.** Comfortable and wealthy households order 250 g of pie or cake per person each
  week while the trader is in the village. They no longer buy from whoever has one spare.
- **Feast days.** For each of 8 feasts, every household that can spare the coin orders
  250 g per person at the trader's last visit before it (or at 09:00 two days before when
  no trader comes): Easter, Whitsun, Midsummer, Lammas, Michaelmas, All Saints,
  Christmas and Twelfth Night. With no calendar yet (C1.7), day 0 of a world is taken as
  Lady Day (25 March) and Easter and Whitsun are fixed dates.
- **A household orders only if** it still has coin for 30 days of barley after paying.
  Poor and modest households prefer meat pie, then apple pie, then honey cake.
  Comfortable households prefer meat pie, then honey cake; wealthy prefer honey cake.
- **The baker takes an order only when it can fill it:**
  - every ingredient is in the bakehouse or can be bought there and then, from the
    trader's cart or from households with some to spare;
  - perishable ingredients are bought with enough over to cover what spoils before the
    order is due;
  - it has the oven time: orders booked within 60% of its working hours before they are
    due, at one full batch an hour.
- **Payment and holding.** The household pays the published price when it orders. The
  baker buys the ingredients at once and holds them for the order. They are kept out of
  its household's meals, out of the market, out of sales to neighbours and away from
  bread.
- **Baking.** Ordered pies are baked before bread, the soonest due first, in batches no
  bigger than the orders need. Feast pies are baked from two days before the feast. Each
  batch is delivered as it comes out of the oven.
- **Refunds.** Whatever is not baked in time (36 hours for a weekly order, the end of the
  feast day for a feast) is paid back from the baker's coin. If the baker is short of
  coin, it hands over the ingredients it bought for the unbaked part. Anything still
  owed is counted as `unrefunded_coins`, not hidden.
- **The trader brings more.** Per unit of the trader's scale (one per 11 people), each
  visit: 400 g butter, 200 g honey and 200 g eggs, and 1 kg apples from early September to
  early December. The baker keeps 2.4 kg butter and 1.2 kg honey in store.
- **Salt-pork pies.** A meat pie can be made from the trader's salt pork when there is
  no fresh meat. Four pies of 2.25 kg, each 1 kg flour, 300 g butter, 750 g salt pork and
  200 g onions.
- **Reports.** Every order, delivery and refund is recorded with its reason. A household
  that wanted a pie but could not order one is counted by reason ("no ingredients:
  butter, honey", "the baker is fully booked", "cannot spare the coin").

**Not built** (by instruction): dairying, orchards, beekeeping and household plots. Butter,
honey, eggs and apples come only from the trader under this profile.

**Numbers set by Claude, for the user to review:** everything in `data/feasts.json`. That
covers the 8 feast days and their dates, Lady Day as day 0, 250 g per person, the 30-day
coin rule, who orders weekly, the preferences, the 60% booking limit, the refund times,
the trader's butter, honey, eggs and apples, the baker's stores and the salt-pork pie.

**Results** (seed 7, `cook-split-1`, `labour-1`, `trade-1`; every run conserves every
stock):

| Run | Baked (meat pie / apple pie / honey cake) | Ordered → delivered | Deaths | Poor days short | Total coin change |
| --- | --- | --- | --- | --- | --- |
| Village, 124 households, 1 year, without `feast-1` | 0 / 0 / 0 | – | 13 | 1.7% | +64.3% |
| Village, 1 year, `feast-1` | 633 / 73 / 557 kg | 1,395 → 1,262 kg (90%) | 13 | 1.5% | +61.5% |
| Village, 3 years, `feast-1` | 1,861 / 132 / 1,819 kg | 4,138 → 3,811 kg (92%) | 39 (39 without) | 1.5 / 2.6 / 2.9% | +61.5 / +33.2 / +26.3% |
| Town, 334 households, 1 year, `feast-1` | 1,102 / 18 / 213 kg | 2,064 → 1,332 kg (65%) | 40 (40 without) | 2.7% (2.8% without) | +79.4% (+81.3% without) |
| Famine (`--harvest 40 --no-trader`), 1 year, `feast-1` | none | no orders | 375 (353 without) | – | – |

- **The steady-state target still holds** with `feast-1`: coin never falls in any
  year, and no class is short on more than 4% of days in any of 3 years.
- **Comfortable households spend their coin on pies.** They hold 16,889 farthings at the
  end of year 1 against 21,512 without, and in year 3 are short on 4.0% of days against
  2.0% without.
- **Why households could not order** (village, 1 year), most common first:
  - the baker could not afford the ingredients at the published price (412). Small
    orders cost more in rounded-up ingredient purchases than the pie sells for: a
    250 g pie sells for 1 farthing.
  - not enough coin to spare (194);
  - the baker was fully booked (165).
- **Refunds** (village, 1 year): 154 orders were not fully baked in time. 16 farthings
  were paid back in coin and 372 in ingredients; 73 were not paid back at all (spoiled
  ingredients, and the gap between the pie's price and its ingredients' cost). In the
  town, 784 farthings were not paid back: one baker for 1,300 people is often fully
  booked, and honey cakes there mostly could not be baked in time.
- **Famine:** with no trader there is no butter, honey or salt pork, so nobody can order
  and nothing is baked. The reasons are recorded. Deaths are 375 against 353 without the
  profile on seed 7. On seeds 8, 9 and 10 they are 370 vs 364, 353 vs 375 and 266 vs
  295. The difference is chance (the baker buys differently, which changes later
  draws), not a pie effect.
- **Apple pies** are made only in autumn, and only when a household's first choice can't
  be made: 73 kg in year 1.
- **Pies spoil quickly** (25% a day after baking; Claude's number from cooked meals): 93 kg
  of meat pie spoiled in year 1 out of 633 kg. That is batch overshoot and partial
  batches; delivered pies are eaten first.
- Saved size grows by about 60 KB a year (1,762 KB against 1,702 KB at one year).

### The first duchy over 25 years (asked for by the user, 2 December 2026)

The user asked for a duchy with a city and a spread of lesser settlements, run for 25
years. `tools/duchy_years.py` runs it: the first duchy (120 x 120 km), the city site filled
with 2,500 people by the settlement generator, both towns, the 3 large villages, the 5
small villages and the 12 hamlets. Every adopted rule is on: `labour-1`, `cook-split-1`,
`trade-1`, `plots-2`, `feast-1`, `region-settle-3` and `carrier-1`. With no player, every
settlement runs in daily summary.

**What the run showed** (6,827 people at the start; the full report with every year is the
artifact "The First Duchy over 25 years", and the yearly files are in the project files
under `duchy-25-years/`):

- 9,219 people after 25 years: 6,705 births and 3,837 deaths, 145 of them from hunger.
  107 of the hunger deaths were in Henmere in year 6, an ordinary year, after a wave of
  hungry newcomers arrived.
- Poor households were short of food on 2.5% of days in year 1 and 12.4% in year 25,
  just over the 12% target.
- Coin grew tenfold, from 1.5 million to 14.8 million farthings. Carriers sold 26.7
  million worth of goods beyond the duchy and bought 6.7 million.
- Community buildings in the hamlets fell to 0% (44 of 424 by year 25). Hamlets have no
  treasury, while the larger treasuries grew to 1.46 million.
- Hungry families bounced between settlements: about 17,000 moves in 25 years. Movers
  arrived with one bare field and nothing else, went hungry again and moved on.
- The city never drew migrants and never went hungry. Its food came from unlimited
  outside trade and play-scale cabbage, not from its countryside.
- Found by the run and fixed (bugs, in `region-settle-4`): households made by weddings had
  no wealth class; settlement levels were never re-read (Henmere and Thornden reached
  town size by headcount); and two moves to one place on the same day were each counted
  as if the other had not happened.
- Still open (balancing): the settlement farm stops working in year 3; play-scale yields
  make land a weak limit; a year now takes about 9 to 20 minutes to run.
- A speed fix for buying repair materials (`production.procure`) gives identical results
  and is about 40% faster.

### Fixes from the 25-year run (`region-settle-4`, `carrier-2`, `trade-2`, 2 December 2026, PROVISIONAL)

These are the recommended options on the user's five cards of 2 December 2026, built as
new opt-in profiles so they can be tried. **Adopted so far:** how hungry families move, "Take animals, seed, get land", and how the city gets its food, "Village grain, outside
food limited", coin piling up, "Price falls as hubs sell more", and new settlements, "Overflow founds a
hamlet" (user, 2 December 2026, 7:55 PM Halifax), and hamlet buildings, "1 farthing a month per
household" (user, 8:57 PM Halifax). With that answer the user added a rule: when an official orders
a new settlement, the founding settlement's council votes whether to sponsor it; if it votes yes, it
decides what it can supply, how often, and the start-up help. Who may order a founding is on a card; the recommended
option is built while the user decides: the crowded place's own leader orders it, and a player founding
on a grant may ask a nearby council. The vote and the amounts are Claude's numbers, for review:

- Each councillor votes yes if their generosity is above their caution, or if the commons store holds
  120 days of food for the place and the treasury 12 months of the monthly help. Most votes win; the
  leader breaks a tie; a hamlet's headman decides alone. Every vote is minuted with each councillor's vote.
- Start-up help: up to 60 days of food for the founders from the commons store, never leaving under
  60 days for the place itself, shared by need, and a tenth of the treasury in coin.
- Then 1 penny a month per household of the new place, into its treasury, for up to 3 years. The
  council votes again each month, and the help stops when the vote fails or the treasury cannot pay.
- **Who may order a founding (user, 2 December 2026, 10:41 PM Halifax, in words):** "The Duke or an
  officer of his court can submit an order for a region to found a new settlement, this could mean each
  settlement contributing what it can. The largest settlement has founding permission authority." Not
  built yet: the duke's court waits for outside authority (C4.4). **Permission (user, 2 December 2026,
  10:46 PM Halifax, "Its council votes"):** the largest settlement's council votes on each founding
  (yes if more generous than cautious, or it has plenty); if yes, the councils within a day's walk vote
  on what to give. **Built (3 December 2026).** Claude's numbers, for review: the givers are every
  settlement within 30 km of the new site, nearest first; the start-up food is shared out until the
  founders have been given 60 days in all; each giver that votes yes also gives a tenth of its treasury;
  the monthly help (1 penny a month per household of the new place) is split among the givers. Until then the built version (the crowded place's own leader orders it, and a
  player may ask) stands in.
- In Rise the founder asks in person (`ask_help` at the council's settlement), at most once in 30 days.
  In the test game, Greywater Reach's council voted no.

Rise (`rise-world-1`) now uses these adopted profiles (`region-settle-4`, `carrier-2`, `trade-2`) by default. The adopted profiles
(`region-settle-3`, `carrier-1`, `trade-1`) are unchanged, and a game on them gives the
same results as before, byte for byte.

| Card | Recommended option, as built | Profile | Claude's numbers |
| --- | --- | --- | --- |
| How hungry families move | Movers take their animals, seed and goods, and move into an empty home where there is one. A place counts work it cannot fill as room (4 people per unfilled worker over the last 30 days). Moves on the same day count together. | `region-settle-4` | 4 people per worker, 30 days |
| How the city gets its food | Carriers buy village grain beyond 60 days' food (`trader_buys_grain`). Food from beyond the duchy is capped at one ordinary visit's worth per 100 people served. Carriers keep food for 4 visits. | `trade-2`, `carrier-2` | 100 people per visit, 4 visits |
| Coin piling up | Buyers beyond the border pay 10% less for each 10 tonnes of a good a hub sold them that year, never below 20% | `carrier-2` | 10 t, 10%, floor 20% |
| Hamlet buildings | Every household in a place without a market pays 1 farthing a month into the treasury | `region-settle-4` | 1 farthing a month |
| New settlements | At the start of a year, a place over what its land feeds with 5 or more hungry households sends 5 households to found a hamlet on the best lawful site within a day's walk (30 km). They take their people, kin, goods, seed and animals. A road joins it to the nearest larger place, and the carriers redraw their rounds. | `region-settle-4` | 5 hungry households, 5 founders |

Also in `region-settle-4` (bug fixes the user does not need to choose): new households take
the groom's wealth class; settlement levels are re-read at the start of each year and
never fall back; a player character is never married off by the simulation.

A new settlement founded during play starts with what its founders carried and nothing
else: no garden beds, home animals, hay or settlement farm appear from nowhere
(`founded_during_play`). Every founding and move conserves people, goods and animals; the
tests check it.

**First try of the proposed run (found and fixed, 2 December 2026).** In year 2 the first
two new hamlets were founded by the 5 hungriest households of the city, with under 5 days
of food each, on 1 January, when there is no wild food. All 36 founders starved within a
month, and 63 hungry newcomers joined the new hamlet before anything had been harvested.
Two changes, both Claude's numbers for review:

- The founders are the 5 untied households with the most food, each with at least 60
  days of it. The hungry stay where the adopted care (kin, steward, almshouse) reaches them,
  and the homes the founders leave are free for them. If fewer than 5 households have 60
  days of food, no hamlet is founded that year and the reason is recorded.
- A settlement founded during play takes no newcomers in its first 365 days. The player's
  own grant in Rise counts as founded on day 0.

Founding stays at the year's start, because each settlement's seasons run on its own clock.

**Second try (found and fixed, 2 December 2026).** By year 2 the carriers had no coin left, and the
city's poor were short of food on 18% of days, with 9 deaths from hunger. Two bugs stopped the adopted
options from working as chosen:

- Grain the carriers bought from villages for the city was sold beyond the border at the falling
  price. Under `carrier-2` food is no longer sold abroad: village grain feeds the duchy.
- A carrier kept buying goods at the usual price and selling them abroad at the fallen one, losing
  coin on every load. Under `carrier-2` it offers a settlement no more for a good than outside buyers
  now pay it for that good.

The adopted profiles are unchanged: a 12-day duchy check gives the same result, byte for byte.

**The rerun on the adopted rules, 25 years (finished 3 December 2026, code as released in 3.5.9.6).**
The duchy starved: 6,827 people became 5,896, and 3,054 died of hunger (145 on the old rules). Year kinds:
15 ordinary, 4 good, 4 poor, 2 bad.

- Two famines, each started by a bad year: the city lost 814 people in year 7; after a recovery (years 18 to
  22, poor short on 7% to 8% of days), Henmere lost 315 in year 24 and Norhurst 639 in year 25.
- Coin drains out of the duchy: abroad it earns 160,000 to 200,000 farthings a year after the price drop,
  while the carriers spend 280,000 to 370,000 on outside goods. Coin fell from 1.77 million to 0.51 million by
  year 14.
- Carriers sit on about 400,000 farthings and tens of tonnes of grain while people starve (they buy village
  grain at 80% and sell at full price). 97% of the city's household coin was in the richest tenth.
- In bad years the city cannot get food: outside food is capped at one visit per 100 people, and villages keep
  60 days for themselves.
- One founding (year 3, five single people); afterwards no crowded place had 5 households with 60 days of food.
- Families still move 300 to 880 times a year. Hamlet buildings at 0%: 16 of 444 (44 on the old rules).

**The user's answers (3 December 2026, 8:47 AM Halifax), built as profile `carrier-3`:**

- Coin draining away, "Both": outside buyers pay 10% less per 50 tonnes a hub sold them that year, never
  below 50% (was per 10 t, floor 20%); and carriers buy outside goods only with coin they earned abroad
  that year, plus one ordinary visit's purse.
- Food in bad years, "Both": the cap on food from beyond the duchy doubles in a poor year and lifts in a
  bad one (outside food at full outside prices); and food a carrier has held unsold for 4 visits sells 10%
  cheaper at each visit after, down to 50% (Claude's numbers from the card, for review).

`carrier-2` keeps its meaning. Rise (`rise-world-1`) now uses `carrier-3`.

**25 years on `carrier-3` (3 December 2026).** 6,827 people became 8,843; 359 died of hunger (3,054 on
`carrier-2`, 145 on the original rules). The worst year was 7 (bad and wet): 201 hunger deaths, against 986.
Poor households were short on at most 17.5% of days (the year after a bad year) and on 5% to 10% in
ordinary years. Coin never fell more than 6.2% in a year, but grew fourfold (tenfold on the original rules),
and the carriers ended holding about 1.4 million farthings. Five hamlets were founded, all named "New City",
because the duchy has no place names yet. Families still move about 800 times a year. Hamlet buildings at
0%: 8 of 472. Files: project files, `duchy-25-years-carrier-3/`. The yearly files and a summary are in the project files
under `duchy-25-years-proposed/`.

### Stabilising the duchy (4 December 2026; proposals NOT adopted)

The user's direction of 4 December 2026: stop building new systems and make the First Duchy survive 25
years, with a pass/fail bar run before every release. This branch starts from the `carrier-3` fixes and the
everyday verbs. It finds the causes of the three problems left open by the 25-year run on `carrier-3`.

- **Hamlets all named "New City" (bug, fixed).** The founding code looked up place names in the wrong
  file, under the wrong key, so every founding fell back to "New" plus the founding settlement's name. New
  settlements now take a name built from the duchy's own place-name parts, never one already in use.
- **Coin grew fourfold.** Every year the carriers sold about 16,000 tonnes of timber, thatch and wattle
  beyond the duchy (11,000 t of timber in year 1), and brought back about 25 tonnes of goods. Outside
  buyers took everything at no less than half price, so the duchy's coin grew by the difference. Nothing in
  the rules limits how much a carrier can sell abroad. The treasuries also grow (113,000 to 1.37 million
  farthings), because they have little to spend on.
- **Families moved too often.** In the first year, hungry families who moved arrived with no coin and
  almost no food. 77% to 86% of them were still short of food in their new home, so after the 90 days of
  help they moved again. On `carrier-3`, some people moved 7 times in 3 years (Henmere and Saltmere
  traded the same families back and forth).

**Proposed (Claude's numbers, for the user's choice in the weekly batch):**

- `carrier-4`: outside buyers at a hub take, each year, goods worth no more than that hub's carrier spent
  beyond the duchy that year, plus 5%. A carrier also stops buying goods other than food from settlements
  once its cart holds 4 ordinary visits' worth, so it does not pay out coin for goods nobody will take.
- `carrier-4b` (an alternative): thatch and wattle are never sold beyond the duchy. Tried for one year:
  timber alone still made coin grow 21%, so it is not recommended.
- `region-settle-5`: a household that moved because it was hungry stays a full year (was 90 days) before
  it can move again, so it sees a harvest in its new home.
- Release pass/fail bars A, B and C (`data/release_bar.json`, recommended B; the user chooses), checked by
  `tools/duchy_bar.py`. The 25-year run on `carrier-3` fails all three: in year 7, 2.85% of people died of
  hunger.

**3 years with `carrier-4` and `region-settle-5`, against `carrier-3` and `region-settle-4`:** coin 1.52M to
1.52M (to 2.42M); hunger deaths 0 (11); people moving in 170, 291 and 228 a year (206, 650 and 433). In year
2, the settlements' coin fell 10.4%, just over the 10% target: the coin went into the carriers' purses, which
grew by 175,000. Carriers still keep their profit and have little to spend it on (open).

**Further causes found by the long run (4 to 5 December 2026), proposed in `region-settle-5`, not adopted:**

- `carrier-4` first try hurt the poor in bad years: in the bad year 4 poor households were short on 24.5% of days
  (11.8% on `carrier-3`), because the poor live through bad years by selling gathered timber, thatch and wattle.
  So the outside limit and the cart limit now lift in poor and bad years, as the user's outside food cap does.
- Newcomer floods: in bad years hungry families pour into one place (Thornden took 166 newcomers in year 7 and
  119 people died of hunger there). Proposed: a place takes newcomers only while those who came in the last 365
  days are under 10% of its people (a place with none can always take one household). Without it, year 7 had
  261 hunger deaths; with it, 47.
- No help for able-bodied poor: the adopted care (kin, steward, almshouse) is for households with nobody able to
  work, and paid community work happens only when buildings need repair, so families starved beside full
  treasuries (Henmere, year 6: 67 hunger deaths, 20,334 farthings in its treasury). Proposed relief work: while a
  household with an able adult holds under 5 days of food and the treasury can pay, the leader hires one adult from
  it for the day at a labourer's wage, on repairs or else on roads and ditches.

**20 years with `carrier-4` and `region-settle-5` (all of the above).** 6,827 people became 8,527 by year 20; 47
died of hunger in 20 years (352 in the same 20 years on `carrier-3`); the worst year was the bad year 7, with 20
(201 on `carrier-3`). Coin went from 1.52 million to 2.20 million (5.88 million by year 20 on `carrier-3`).
About 300 people moved in a year (about 800). Nine hamlets were founded, each with its own name. The proposed
bar A passes; bar B fails, because treasuries ran dry by year 8 and poor households were then short on up to
18.7% of days in ordinary years (years 12, 13 and 17), though almost nobody died. Years 21 to 25 were not run:
the cloud run stopped at its time limit (about 10 to 17 minutes a year). Files: project files, `duchy-stabilise/`.

**The user's choices on the stabilising decisions (8 December 2026, 10:00 PM Halifax):**

- Decision 1, coin: option 2, nearly balanced trade (`carrier-4` adopted; `carrier-4b` not adopted).
- Decision 2, moving: option 3 with a 2-year stay: a household that moved because it was hungry stays 730 days
  (the user's number; 365 was proposed) before it can move again, and a place takes newcomers only while those who
  came in the last 365 days are under 10% of its people (Claude's number, for review). In `region-settle-5`.
- Decision 3, help for hungry families who can work: option 2, relief work paid by the treasury (the 5 days of food
  is Claude's number, for review). In `region-settle-5`.
- Decision 4, the release bar: bar B ("hard but not fatal", `data/release_bar.json`, every number Claude's, for
  review). Before every release, run `python -B tools/duchy_years.py --proposed --carrier carrier-4 --settle
  region-settle-5 --years 25 --out DIR` and then `python -B tools/duchy_bar.py DIR`, which exits 1 when bar B fails.
  The 20-year run (with the proposed 365-day stay) passed bar A but failed bar B on poor households short of food
  in years 12, 13 and 17, after the treasuries ran dry.

New Rise games (`rise-world-1`) now use `region-settle-5` and `carrier-4`; a saved game keeps the profiles it
started with, and `region-settle-4` and `carrier-3` keep their meaning. The 25-year run with the 2-year stay has
not been run yet (long runs go on the user's computer).

**What wears the duchy down (10 December 2026).** The 25-year run on the user's computer (1-year stay) failed every
bar: 156 hunger deaths in year 24 and 445 in year 25, poor households short of food on 27-32% of days in years 23-25.
The adopted version (2-year stay), run in the cloud, failed bar B already in year 12 (poor short 17.7%). Three things
wear the duchy down from year 1: the home-plot cuts of `plots-2` multiply and round down, so herds ratchet to nothing
(cows 437 to 11 by year 20) and nothing ever makes a new ox; the treasuries take in only about 29,000 farthings a year
across the duchy (year 14: hamlet due 17,017, heirless coin 4,906, market tolls 4,118, market sales 3,069) and are
empty by year 8; and households with no farmer in the small places go hungry (22% short) even after full harvests.
Options were put to the user in the doc "Duchy wear-down: rule options".

**The user's answers (10 December 2026, 6:28 PM Halifax):**

- Animals: "Livestock need other uses, cows produce milk, produce offspring, are slaughtered for beef. Oxen are used
  to pull carts. Goats and Sheep for Milk and wool, etc, etc. Settlements can build barns, stables, hitching posts,
  etc, etc." Livestock uses and farm buildings are to be designed as options with numbers, described in this
  engine's own terms. Until then the home-plot cuts are
  built as the recommended option 1B (`plots-3`, PROPOSED, not chosen): only the largest cut applies, and a home keeps
  at least 1 of each animal its allowance gives it (Claude's floor).
- Treasuries: taxes ("There are only two things in life that are certain.... death... and... TAXESSSSSSSS"), taken
  as option 2D: every household pays 1 farthing a month to its settlement's treasury, everywhere, if it has it (the
  hamlet rate of 2 December), and carriers pay a toll of 5% of the coin that changes hands at each visit to that
  settlement's treasury (5% is Claude's number, for review). In `region-settle-6` and `carrier-5`.
- Hamlets: "Largest settlements are gonna learn the hard way that being the largest and the boss, means supporting
  and coordinating the smaller ones." Built in `region-settle-6`: each month the largest settlement's treasury must
  send each smaller settlement in the region the coin for relief work for its hungry households that its own
  treasury cannot cover: 10 days of a labourer's wage per hungry household, up to half of the largest settlement's
  treasury in a month (10 days and half are Claude's numbers, for review). There is no vote: it is the duty of the
  largest.

**What livestock are for: the user's choices (10 December 2026, 6:50 PM Halifax, "3 / 2 / 1 / 1/2/3").** To be built
as the opt-in profile `livestock-2` (`livestock-1` keeps its meaning); every number below is Claude's, for review.

- 4a, option 3, where new oxen come from: both. Half of all calves are bulls; a household short of its team raises
  one as an ox (ready at 3 years, the age already in the data) and the rest go to market or slaughter. Carriers also
  bring grown oxen and horses from beyond the duchy to sell at markets.
- 4b, option 2, what oxen and horses do: carts and ploughs. Each carrier's cart needs a pair of oxen or one horse,
  and the carrier buys new beasts from settlements as its own age; without a team the cart stops. A farm with an ox
  team needs half the ploughing work.
- 4c, option 1, shelter: a home with a byre may keep 2 more cows or oxen, a sheepfold lets a household keep a flock
  of up to 20 sheep, and a pigsty 2 more pigs. Homes without shelter keep what they keep today.
- 4d, options 1, 2 and 3, barns and hitching posts: a settlement with a barn makes hay together on a work day and
  shares it out in winter to households that run short; a barn also adds storage to the home that builds it; a
  market with hitching posts and a stable lets carriers stay overnight and call every 5 days instead of 7.

Built (10 December 2026) as `livestock-2` (`data/animals.json`, opted into with `rules.livestock`) and `carrier-6`
(`data/region_trade.json`); not yet run in a duchy simulation (the user asked for no simulations for now), and new
Rise games do not use them yet. What each part does, and where it falls short:

- Calves: every second calf is a bull and joins the household's oxen; a team of 2 grown oxen is kept and young bulls
  beyond it are slaughtered in the slaughter season, youngest first.
- Ploughs: a household with a team of 2 grown oxen needs half the sowing work.
- Oxen and horses from carriers: each week at its hub a carrier buys up to 1 ox and 1 horse from beyond the duchy and
  carries them for sale; at a visit, a household that works a field but lacks its team buys one grown ox if it holds
  20 days of food and the coin. No one buys horses yet except the carriers themselves.
- Carts: a carrier sets out with a pair of oxen; a cart moves only behind 2 grown oxen or 1 grown horse. A carrier
  short of its team first uses a beast it carries for sale, then buys grown oxen at its hub from households with
  more than their own team. With no team the cart stands idle and the round is missed.
- Shelter: a household that owns a byre may keep 2 more cows, a pigsty 2 more pigs. Every byre, pigsty and sheepfold
  in a generated settlement belongs to the community today, and nothing yet makes a household build one, so this
  has no effect until a rule for building them is chosen. The sheepfold's flock of 20 sheep is already every
  household's sheep target, so the sheepfold adds nothing.
- Barns: a settlement with a community barn holds a hay day on its monthly work day in the grazing season while the
  barns have room (30 t each); each household that can spare an adult with a sickle sends one, unpaid. In winter
  households whose grazing animals have no hay that day get a day's hay from the barn. A barn's storage for the home
  that builds it (4d option 2) has no effect: the engine does not limit storage yet.
- Quick calls: the engine has no hitching-post building, so a hub whose market place also has a stable stands for
  both, and its carrier's round runs every 5 days instead of 7.

**Realistic herds by class (10 December 2026, 9:58 PM Halifax, the user: "Plot sizes need to be balanced for
realistic capacities. A poor family having 20 sheep makes little sense").** Options in the doc's Decision 5. Built
while the user decides, as `livestock-3` (PROPOSED, not chosen): `livestock-2` with caps by wealth class for every
animal (poor / modest / comfortable / wealthy: sheep 4/20/40/80, cows 1/2/3/6, oxen 0/2/4/4, pigs 2/4/4/10, goats
2/3/4/6, hens 6/12/16/20; Claude's numbers, read from manor records in C. Dyer, *Peasants Making History*). Fields
stay play-scale (recommended option 5b-1).

The user's answer (10 December 2026, 10:11 PM Halifax): "1+2. Lower class citizens with a larger plot can hold more,
if they can afford more." Built into `livestock-3`: a household keeps the larger of its class cap and what the land
it works carries (per 10 hectares of field: 40 sheep, 5 cows, 5 oxen; Claude's numbers, from yardland stints), but
more than its class cap only while it holds all the winter hay its grazing animals need (Claude's reading of
"afford"). With play-scale fields (about 650 m2) the land rarely carries more than the class cap; whether fields
become realistic acreage is asked separately. Not yet chosen as the default for new games, and not yet simulated.

**Realistic land (10 December 2026).** The user chose realistic land as its own step (10:13 PM Halifax), agreed that
the City buys most of its food ("that's how cities tend to be"), and chose Decision 6 options 6a-1, 6b-1 and 6c-2
("1 / 1 / 2", 10:44 PM). Built as `land-1` (`data/land.json`, `runtime/land.py`, opted into with `rules.land`;
every number Claude's, for review):

**Realistic land, second answer (11 December 2026, 4:39 PM Halifax).** The user answered Decision 6 again: "1.5, so if properly worked they can survive without issue. Worked diligently and they could have surplus. / 1 / 2". Read as 6a halfway between options 1 and 2, with 6b-1 and 6c-2 unchanged. Built as the new opt-in rule `land-2` (land-1 keeps its meaning): a farming household holds its class's land, but never less than the land whose grain, after seed, feeds its members for a year plus 30% when fully tended. The 30% is Claude's number (it was 6a-2's measure), for review. In a generated village of 120 households, poor farming households hold 1 to 4.1 ha (2.4 ha on average) under land-2, in place of 1 ha each; other classes are unchanged. Unit-tested only; not simulated when written.

**Carrier-6 fault found and fixed (13 December 2026).** The 25-year run of 11 December on the user's computer (region-settle-6, carrier-6, livestock-3, land-1) failed bar B: poor households short on about 20% of days in most years, and coin grew twelvefold. The coin growth was a fault in carrier-6, not a rule: with a market place and stable a carrier calls every 5 days, but each settlement still held its market on the old 7-day round, so the carrier's goods were mostly turned away and the old outside trader (with a new purse and outside food each visit) came instead. Fixed: under carrier-6 a settlement deals with its carrier on whatever day the carrier calls, and no outside trader comes in its place, also when the carrier stands idle for want of a team. Earlier carrier profiles are unchanged. The 11 December run's coin and food figures should not be relied on.

**Town jobs for families the land cannot hold (13 December 2026, 7:54 PM Halifax).** A year-long trace on the fixed rules showed that about 7 in 10 of all days short of food fell on City households without land: the City has about 1,325 ha of ploughland for 705 farmers, so about 230 farming households got no holding and found no work. Asked what they should live on, the user answered: "A, B, and C. Those jobs should have came with their associated buildings, not to mention guards, administrative officials, and more. So people can become tradespeople, be hired to work others land, or move if they are unable to do the first two." Built as the opt-in rule `land-3` (land-1 and land-2 keep their meaning): when a world is laid out, farming households left without land take a town job: a craft (with a new workshop of its kind for every 3 households in the trade), day labour, guard (constable) or official (the new job of clerk of the moot). Guards and officials draw the adopted skilled day wage from the treasury each day, as far as it holds coin. Field labour rises from 12 to 25 working days a hectare a year so that larger holdings need hired hands. Moving was already in the adopted rules (hungry households move to where there is land or work). Claude's numbers, for review: the shares (70% craft, 20% labour, 5% guards, 5% officials: the recommended option on the card of 13 December, not yet chosen), the weights among trades, 3 households to a workshop, the clerk's hours, and the field labour. Known gaps: there is no rule yet for who buys so many craft goods, and the engine has only twelve trades.

**The duchy test runs in stages (13 December 2026, 8:08 PM Halifax).** The user: "the Duchy test will be ran in stages from now on. Ran in a 5 year test, examined and then continued for 10 years, examined and then continued two 5 year increments." And, at 7:59 PM, on what the test is for: it "is used purely for testing reasons, if it keeps failing then things don't work in tandem". So the run stops at years 5, 15, 20 and 25 (`tools/duchy_years.py --staged`, marks in `data/release_bar.json`), prints the years so far with the bar check, and carries on only when started again. The bar is a health check of how the systems work together; it does not hold a release back.

**Town taxes and job shares (13 December 2026, 8:23 and 8:24 PM Halifax).** A 2-year check of land-3 showed town jobs alone did not help the City: 20 guards and officials cost about 88,000 farthings a year and the City treasury was empty by year 2, and the food trades had no coin for their inputs. The user chose, on two cards: "Town due and market tax" (City and town households pay 4 farthings a month, sellers pay 5% on craft and shop sales, and the City hires only as many officers as last year's income covers) and "Crafts and labour evenly" (45% crafts, 45% labourers, 5% guards, 5% officials). Built as the opt-in settlement rule `region-settle-8` (region-settle-6 plus `town_taxes`: the due and the market tax apply where the settlement's level is town or city) and in `land-3` (`officers_by_income`: at each year's start the settlement keeps as many guards and officials as last year's town due and market tax would pay for a year; the rest stand down to day labour, and landless labourers take office when income allows more). The engine has no shopkeepers yet, so the market tax falls on households that live by a craft. The 4 farthings, the 5% and the shares are Claude's numbers, chosen by the user from options. Still open: who buys the craft goods.

**What a generated settlement starts with (13 December 2026, 8:39 and 9:00 PM Halifax).** The user: "Settlements established by the game at world generation should start with X amount of currency and X amount of resources/tools/clothes/animals". Until now the treasury and the commons store started empty, a poor household started with about 11 farthings, and the engine had no clothes at all (only wool, cloth and leather). From three options the user chose "A year in hand". Built as the opt-in rule `start-1` (`rules.start`, numbers in `data/start.json`; a world without it starts as before): the treasury starts with 12 months of its running costs (community buildings' yearly upkeep at published prices and the labourer's wage, and a year's pay for guards and officials); a household that lives by a craft starts with 30 days of materials and the coin to buy 30 days more (three full shelves of its goods; fresh meat and milk, which would spoil, come as coin); a poor household starts with at least 60 farthings; and each person has 2 kg of cloth. Tools still start by job and animals by wealth class. Claude's numbers throughout, chosen by the user from options, for review. Gap: nothing wears clothes out yet, so the cloth is only a store of value.

**Beggars, alms, soup kitchens and poor houses (13 December 2026, 9:50 to 9:51 PM Halifax).** The user: "Poor that don't fall under other categories can become *Beggers* to generate farthlings to buy some food, others may give them food/farthlings and the settlements can operate poor houses / soup kitchens". On the card "Pick who gives to beggars, and how much" the user chose "Givers by generosity"; on "Pick how settlements run poor houses and soup kitchens" the user answered "D but services vary by means" (every place with a church; what it offers depends on what it can afford). Built as the opt-in rule `poor-1` (`rules.poor`, numbers in `data/poor.json`, code in `runtime/poor.py`; a world without it is unchanged). Begging: a household under 5 days of food, none of whose members was hired the day before or is in service, sends its least proud member aged 7 or over to beg, unless all are too proud (pride over 70); each household with over 30 days of food and a member whose generosity is over 60 gives 1 farthing, or a day's bread if it has no coin, once a week, to the beggar its most generous member likes best; the beggar's liking for the giver rises. No chance is used. Soup kitchen and poor house: wherever there is a church or chapel, the treasury buys food at published prices from households with plenty (as it already does for the almshouse) and gives a meal a day to every household under 2 days of food, spending at most 10% of the treasury a month. By means: with 12 farthings or more in the treasury for each household, the meal is half a day's food and the almshouse also takes families short of food and without work for 30 days, kept at 12 days of food until a member is hired; with 4 to 12 farthings the meal is a quarter of a day's food and there is no poor house; with less there are only alms. This sits after the adopted order of care (kin, then steward, then almshouse), which is unchanged for households with no adult able to work. All numbers are Claude's, for review.

**What empties the City treasury (14 December 2026).** A quarter-by-quarter trace of every farthing into and out of the City treasury (rules region-settle-8, carrier-6, livestock-3, land-3, start-1, poor-1) showed the drain is the City's own relief work (adopted 8 December: the leader hires one adult from every household under 5 days of food, as many as the treasury can pay). The treasury started with 94,538 farthings. Year 1: officers' pay about 92,000 out; tolls, dues, taxes and heirless coin about 86,000 in. From the fifth quarter relief work cost 24,587 and then 47,478 farthings a quarter, against about 20,000 a quarter of income, leaving 23,602 by the middle of year 2. Relief sent to smaller settlements was small (8,469 in six quarters). PROPOSED, not chosen (card of 14 December, recommended option): `region-settle-9` = region-settle-8 with `relief_work.within_income`: in a month the treasury spends on relief work no more than it took in the month before. Built opt-in so it can be tried; region-settle-8 is unchanged.

**Tax by class pays for relief (the user, 14 December 2026, 10:26 AM Halifax).** On the card "Choose how the City keeps relief work within what it can pay" the user chose **"Tax by class to pay for it"**: "Town due becomes 1, 4, 12 and 48 farthings a month for poor, modest, comfortable and wealthy households, and the market tax 10%. Relief stays unlimited while coin lasts." The other options were: spend on relief only last month's income (recommended; built as `region-settle-9`, NOT chosen, kept as an unadopted opt-in profile), the council resettles the workless, and leave it. Built as `region-settle-10` = region-settle-8 with `town_taxes.due_by_class_farthings_per_month` and `market_tax_percent` 10; region-settle-8 and earlier profiles are unchanged. Places below a town keep the 1-farthing due. The rates and the 10% are Claude's numbers, offered on the card and chosen by the user. Not a default for new Rise games yet.

**Custom for the crafts (the user, 15 December 2026, 12:25 PM Halifax).** A 28-day trace of the City's coin at the end of year 3 showed that craft households had almost no custom: a weaver's household took in about 20 farthings, a carpenter's 22, a smith's 25, a brewer's 34, a butcher's 37 and a baker's 46, against about 168 for a hired hand's month. Households bought grain and cooked it themselves, and cloth and leather were never used up. On the card "Choose what City households buy from craft families" the user chose **"Both: wear and bought bread"**: "Clothes, shoes and tools wear out and are replaced, and town families without land buy bread and ale instead of making their own." The other options were: things wear out only; town families buy bread and ale only; fewer craft families. Built as the opt-in rule `custom-1` (`rules.custom`, data/custom.json, runtime/custom.py); a world without it is unchanged. *Wear:* each person uses up 2 kg of cloth and 0.5 kg of leather a year, taken daily in whole grams from the household's stock; once a week a household under 30 days' wear buys up to 90 days' worth from households with some to spare, while it holds 5 days of food. A household with none goes threadbare; the days are counted and nothing else follows yet (cold, shame or health would be a further choice). There is no tailor or shoemaker, so households buy cloth and leather and make up their own. Tools already wear with use under tools-1 and that is unchanged. *Bread and ale:* in a town or city (a settlement that collects the market tax) a household with no land buys each morning bread for half its day's food and a litre of ale for each adult from the bakers and brewers, while its coin would pay for 30 such days; a baker or brewer sells down to 3 days of its own food. Every number here is Claude's (2 kg and the pair of shoes were on the card; 0.5 kg of leather, 30/90 days, 5 days, half the day's food, 1 litre, 30 days' coin and 3 days are for review). Not a default for new Rise games yet.

**Miller's toll and dearer ale (the user, 15 December 2026, 2:18 PM Halifax).** Stage 1 of the staged duchy test (years 1 to 5, with custom-1) failed the chosen bar B in year 5: the poor were short on 15.9% of days across the duchy and on 40.6% in the City, while 23 of 28 settlements stayed under 12%. Looking at the City's food trades showed why bought bread had not helped: at the published values a kilogram of grain worth about 1 farthing made flour worth about 1.1, and 12.5 farthings of barley made 40 litres of ale worth 12, so millers and brewers ran out of coin and bakers got no flour. On the card "Choose how millers and brewers make a living in towns" the user chose **"Miller's toll and dearer ale"**: "Households bring grain to the mill and the miller keeps 1 part in 16 as pay; ale sells at 0.6 farthings a litre instead of 0.3." The other options were: change prices only (flour 1.5, ale 0.6); leave prices and keep bakers only. Built as `custom-2` = custom-1 with `milling` and `price_permille` (ale 2000); custom-1 is unchanged. A baker under 60 kg of flour takes grain to the mill each morning (its own above 5 days of food, and grain it buys); the miller keeps 1 part in 16 in grain and grinds the rest at the usual 60 kg to 51 kg; a miller grinds 8 hours a day. For now only bakers bring grain, because other households cook grain whole and have no use for flour: whether they should use the mill too is a further choice. 1 in 16 and 0.6 were on the card; 60 kg, 5 days and 8 hours are Claude's numbers, for review.

**Carriers sell town goods (the user, 16 December 2026, 12:25 AM Halifax).** Stage 1 run again with custom-2 still failed bar B (poor short 17.1% in year 5, the City 41.7%; no hunger deaths). Bread and ale now sold (about 160 tonnes of bread and 170,000 litres of ale in the City over 3 years, brewers and millers solvent), but the 355 City households without land paid about twice the cost of grain for them with no new income, and the villages went without cloth on about 777,000 person-days while City weavers had no buyers, because carriers carried food, iron, tools and timber only. On the card "Choose where the City's landless families get their income" the user chose **"Carriers sell town goods, and B"**: "Carriers buy cloth, leather and ale in towns and sell them in villages at 20% more, and only families with 90 days of coin buy bread and ale." The other options were: carriers only; fewer bread buyers only; a smaller City (about 150 landless families instead of 355). Built as `carrier-7` = carrier-6 with `town_goods` (bought from their makers in a town or city at the published price, not sold beyond the duchy, sold in smaller places at 120%; the cart takes on up to two visits' worth for the people of the smaller places on its round: 40 g of cloth, 10 g of leather and 2 litres of ale a person a visit) and `custom-3` = custom-2 with `bought_food.min_coin_days` 90 and `from_carrier` (households buy cloth and leather from the cart by the wear rule, and a family with 90 days' coin buys a litre of ale an adult for each of the 7 days to the next call). carrier-6, custom-1 and custom-2 are unchanged. The 20% and the 90 days were on the card; the carrier paying the full published price, the cart amounts, two visits and 7 days are Claude's numbers, for review. **Fault found and fixed with it:** under region-settle-8 and later the market tax was first told to a settlement at the end of its first day, and settlements run side by side were told later still (at the first day they were brought home), so the two ways of running could differ in a region's first days. The tax is now made known before each day is lived (`region_growth.set_market_tax`), so a region's first day is taxed like any other and both ways agree; a new side-by-side check covers it.

**Fault fixed: trades in summarised settlements made a ninth of their goods (16 December 2026).** A settlement far from the player lives each working day as one block of hours (daily summary). Gathering, farming and the forge already counted the whole block, but a trade worked through a process (baking, brewing, milling, spinning, weaving, tanning, sawing, salting, charcoal) made one hour's batch for the whole block. Found by watching the City's weavers for a week in the staged duchy test: 18 households, 147 working hours counted, about 20 kg of cloth; the same week lived with the fix gave about 199 kg. Every duchy run before this date (all settlements summarised) therefore starved its trades of goods, which is a large part of why craft families were poor and why bread, cloth and ale were scarce. Fixed in production.craft_hour: a block of several hours makes a batch for each hour, stopping when inputs, the stock target or coin run out, exactly as hour-by-hour play does. This is a correction to the summary, not a rule change: a settlement the player is in was always right, and no rule profile's numbers changed. A test compares a weaver's five days both ways.

**What "short" measures (16 December 2026; a question for the user, nothing changed).** The steady-state target and bar B count a household as short on a day when it holds under 5 days of food in the house. Stage 1 with every rule chosen to date (region-settle-10, carrier-7, livestock-3, land-3, start-1, poor-1, custom-3, and the summary fault fixed) gave poor households short on 1.7, 5.7, 9.4, 11.6 and 17.0% of days (the City 38.8% in year 5), so bar B fails in year 5. The yearly files now also record `hungry_percent` and `poor_hungry_percent`: the share of person-days on which a person ate under 70% of their need (the engine's own 'hungry' or 'starving'). On that measure the poor went hungry on 0.0, 0.0, 0.1, 0.1 and 0.3% of days (the City's poor 1.0% in year 5), with 3 hunger deaths in five years. Town families without land buy bread each morning, take relief work, beg and eat at the kitchen: they hold little food at home but eat. The bar still uses the adopted measure; which measure it should use is the user's choice (card of 16 December).

**The duchy test counts hunger, not poverty (the user, 16 December 2026, 9:41 and 9:42 AM Halifax).** On the card "Choose what the duchy test counts as the poor going short" the user wrote "Poor people exist. It wouldn't be realistic to just erase poverty." and chose **"Days people went hungry"**: "The test passes while the poor eat under 70% of their need on fewer than 2% of days in any year". The other options were: keep food held at home (under 5 days of food counts as short); both must pass. Recorded as bar D in data/release_bar.json (bar B with `max_poor_hungry_percent_any_year` 2 in place of the food-at-home limit) and made the chosen bar; bars A, B and C keep their meaning. Standing guidance from this: the rules and the test do not aim to remove poverty. Families living hand to mouth, beggars and people leaving for somewhere better are part of the world; the test fails when the poor actually go hungry, when people die of hunger, or when coin collapses or balloons. The 2% and the 70% are Claude's numbers, for review. The steady-state target adopted earlier (poor short on under 12% of days over 3 years) was worded with the old count; whether it should also change is not decided.

**Names of the settlement rule sets (15 December 2026).** When this work was joined with the travel rule for the 4.x release, two branches had both used the name `region-settle-7`. The travel rule keeps `region-settle-7`. The town due and market tax is `region-settle-8` (region-settle-7 with town taxes, so it includes travel on the road), the unadopted relief limit is `region-settle-9`, and tax by class is `region-settle-10`. The checks made before 15 December under the old names ran without the travel rule. The paragraphs above use the new names.

- Holdings by class: households with a farmer hold poor 1 ha, modest 6 ha, comfortable 12 ha, wealthy 24 ha, as far
  as the land fit for the plough within reach allows (the last get what is left). Others keep their garden beds and
  buy their bread. A new household (a wedding, or movers) takes up 1 ha while land is left.
- Three fields: a third winter grain (wheat or rye, sown 1 October to late November, ripe 1 August), a third spring
  grain (barley, oats or pulses, sown March and April, ripe mid-August), a third fallow, grazed (its area adds to
  the common pasture). Fields turn over in mid-September. A settlement farm's fields take turns the same way.
- Real seasons, kinder yields: one grain harvest a year at 1.5 times the real yields; garden vegetables only from
  mid-March to mid-July sowings, at their real growing time. Field work: 40 hours a hectare to plough and sow, 20 to
  weed, 60 to reap and cart.
- Start: on 1 January the winter field is sown and a farming household holds its own grain until the first harvest
  plus 30 days, with seed put by for the spring sowing.

Tested by unit tests only (the user asked for no simulations); it reshapes the whole food economy, so a duchy run is
needed, with the user's go-ahead, before it becomes the default for new games.

### The Rise of... You on the living duchy (`rise-world-1`, R5, 2 December 2026, PROVISIONAL)

The Rise campaign rebuilt on the region, settlement and carrier systems
(`runtime/rise_world.py`, numbers in `data/rise_world.json`, API in
`docs/engine/RISE_WORLD_API.md`). The start is the recommended option on the user's card of
2 December 2026 ("Grant near Greywater Reach"), **adopted by the user on 2 December 2026,
7:56 PM Halifax**.

- **The world:** the first duchy with its city (2,500 people) and every settlement, all
  living. Greywater Reach is added as a hamlet: Steward Elin, Oren, Mira and Bram keep their
  people, kin and friendships, and 18 generated households live beside them (about 80
  people). Elin is its steward.
- **The start:** the player's household gets the best lawful empty site with water within a
  day's walk (30 km, adopted) of the Reach, or a lawful site the player names. It camps with
  about 30 days of grain for two adults, 20 kg of seed barley, a 1,000 m² field, an axe, a
  spade, a sickle, a knife and 60 pence. Its first project is a hovel. The company can be
  alone, with a brother (Rowan) or with a spouse and child (Hale and Wyn). These are
  Claude's numbers, for review.
- **Time:** the player's settlement runs hour by hour. At midnight the whole duchy closes the
  day: every other settlement, the carriers, migration and growth. Settlements more than
  10 km away run in daily summary (adopted). Waiting stops when the household hears of a
  death, a warning of death, ruin, hunger, an injury, a theft, an offer, newcomers or a new
  settlement (Claude's list).
- **Travel:** the founder walks by road. The trip takes the road's walking time, and the
  founder takes 3 days of food from home (Claude's number) and brings home what is left.
  While away, the founder is a visitor at the other place, and their own household runs
  without them.
- **Knowledge (C1.3):** the player learns what their household saw or was told: notices in
  their own settlement, public news where they are, and the carrier's news of its round when
  it calls. Views show only what the founder can see.
- **Free text:** `freetext-1` with option 1 for F1 to F4, and Grounded contests (adopted).
- **Everyday play (`rise-world-2`, 3 December 2026, PROVISIONAL):** free text also reads everyday
  verbs (gather, fetch water, build, sow, tend, harvest, cook, eat, buy, sell, rest), each played by
  an existing household action while the world's clock runs (`freetext-2`, `runtime/everyday.py`),
  and the carrier really calls at the player's place. An action the engine cannot read or play gets a
  question or a reason, never nothing. **Adopted by the user, 3 December 2026:** an action with no
  length lasts one hour (E1); water becomes a stored supply, 30 minutes and 20 litres a trip, cooking
  uses it first (E2, rule `water-1`); the founder can deal with the carrier from 10 AM to 4 PM on its
  visit day (E4); "I eat" means the household's next mealtime (E3). Details: FREE_TEXT_ENGINE_DESIGN.md.
- **Asking for help:** while visiting a settlement, the founder can ask its council to sponsor their
  new place (see sponsorship above). The council votes; the engine decides.
- **Commands are atomic and played once:** a request id is played only once, and a command
  that fails changes nothing. A game replays exactly from its options and log. Saves are
  gzipped JSON, about 26 MB without the city.

**Known gaps** (to do, not rules): the Reach is placed on the best free site in the duchy, so
the grant can be up to 30 km away (6 hours' walk in the test seed). Hearing is coarse:
everyone in the same place hears speech. The receipt's digest does not yet include
friendships. Saves with the city are large.

### The 24-hour clock (`clock-1`, asked for and chosen by the user, 13 December 2026)

The user, 13 December 2026: "The engine needs a built in 24hr clock for time of day and conversation time
tracking."

**What was there.** The living world counted seconds from midnight of day 0 and worked out the hour in several
places. The first Rise counted elapsed seconds from the game's start and had no time of day. Conversations in
the first Rise carried only their order and took no game time.

**What is built.** One module, `runtime/clock.py`, reads a game's own seconds as day, hour and minute. The
living world uses it as it stands (midnight start is the existing fact, not a new rule). The first Rise uses it
only when a game is started with the new opt-in profile `clock-1`, which records its rules in the save; games
without it keep their meaning exactly. In a clocked game every conversation is stamped with the time it began
and how long it took. Household, people and receipt data carry the time of day. See RISE_WORLD_API.md, "The
24-hour clock".

**The user's choices (13 December 2026, about 3:15 PM Saint John, on three decision cards).**

1. *How long a conversation takes.* Options put: (1) every exchange 5 minutes, recommended by Claude; (2) plain
   talk 2 minutes, offers and answers 10 minutes; (3) by length, 1 minute for every 30 words spoken, at least
   1 minute; (4) no time, stamped only. **The user chose option 3: "By length: 1 min per 30 words".**
   Ten minutes later he asked for "a seconds clock in for when an action would take less than a full 60
   seconds". The clock already counted whole seconds; it now also shows them ("14:05:09"). Because the rule
   as first built rounded every remark up to a full minute, a further card put: (1) count talk by the second,
   2 seconds per word, no rounding; (2) the same with a 10 second minimum; (3) keep whole minutes. **The user
   chose option 1: "Count talk by the second"**: 2 seconds a word, the same pace as 30 words a minute, so
   5 words take 10 seconds and 45 words take 1 minute 30. One detail is Claude's reading and is kept for the
   user's review: the words counted are the speaker's own (the engine holds no text for a reply). While people talk the world carries on: meals fall due, work goes on, inspections come round.
2. *Which hours are night.* Options put: (1) night 22:00 to 06:00, day otherwise; (2) four parts; (3) night
   21:00 to 05:00, day otherwise. **The user chose option 2: "Four parts of the day"**: morning 06:00 to 12:00,
   afternoon 12:00 to 18:00, evening 18:00 to 22:00, night 22:00 to 06:00. The parts name the time in every
   game, the living world included. Nothing in the engine acts on a part of the day; a rule that should (no
   work at night, for instance) would be a further choice.
3. *The hour the first Rise opens at.* Options put: (1) 00:00; (2) 06:00; (3) 08:00. **The user chose option 2:
   "06:00, dawn".** The founder arrives at dawn. Oren, who starts work 8 hours into each day, works 14:00 to
   18:00, and meals fall at 12:00, 18:00, 00:00 and 06:00. The living world still starts at midnight, as it
   always has.

The numbers are in data/clock.json. A game started with `clock-1` keeps the rules in its save; games started
without it are unchanged. Any later change to these rules is a new profile (`clock-2`), not an edit.

### Standing with the founder in the first Rise (`rise-standing-1`, chosen by the user, 13 December 2026)

Emergent asked the engine for a "relationship" on the app's People tab (12 December 2026). The first Rise had
no relationship rule, so the choice went to the user on a decision card.

**The user's choice (13 December 2026, about 7:55 PM Saint John).** Options put: (1) a standing number as in
the duchy, recommended by Claude; (2) a list of favours and wrongs with no number; (3) plain facts only
(household, kin, you owe them, they granted you land); (4) leave it empty for now. **The user chose option 1:
"Standing number, as in the duchy".**

The rule, as shown on the card:

- Each person has one standing number with the founder, from -100 to 100, starting at 0. The scale is the
  living world's per-pair affinity.
- It changes only with recorded events: they lend the founder's household grain +10 (Elin's relief, Oren's
  deal once accepted; the same as a gift in the living world); the work owed for it finished on time +10;
  finished late +5; the day passing without the work promised to Oren -20; Elin's inspection finding the
  footpath upkeep overdue -10.
- It is shown in words: cold under -20, friendly from 20, close from 60.
- It is shown to the player and decides nothing. Elin's and Oren's choices still follow their own rules.
  Letting standing change what people do would be a further choice.

Claude's numbers and readings, kept for the user's review: every change other than the +10 for grain lent, and
the three word bands, are Claude's as shown on the card; the word for -20 to 19 is "neutral"; "on time" means
before Elin's inspection found the upkeep overdue, or before Oren's deal lapsed, and "late" means after; an
offer that is heard, declined or still unanswered changes nothing.

The numbers are in data/standing.json and the code in runtime/standing.py. The number is worked out from
records the game already keeps, so nothing is added to a save and earlier games read the same. It applies to
the first Rise with its needs rules; the dated starts have no relationship rule and say so. It is published in
the people view (`fulcrum-people-1`, docs/engine/RISE_WORLD_API.md). Any later change to these numbers is a
new profile (`rise-standing-2`), not an edit.

**The living-duchy Rise (17 December 2026, edition 4.2, batch 6 task U).** The people data is now published
for Rise on the living duchy too (`rise_world.people_sheet`). No rule was added or changed. The standing
shown there is the living world's own per-pair number (how that person regards the founder), which is the
scale the user chose on 13 December ("Standing number, as in the duchy"), with the same word bands. **Claude's
readings, for the user to correct:** (1) the number is shown as the world holds it, with no list of events,
because the living world keeps none; (2) a person appears only when a record the founder received names
them (their household, a notice, word of them, an attempt on them, words said to them), so a crowd merely
in sight is not listed; (3) a person's work is shown only while they are in sight. Found while building:
a settlement's regard for a visiting founder starts again from 0 on each visit, because each visit makes a
new visitor record.

**People remember the founder between visits (`rise-world-3`, the user, 17 December 2026, 9:38 AM Halifax).**
The finding above was put to the user as: "When you visit a settlement a second time, people there forget how
they felt about you. Should they remember?" **The user answered "Yes".** Built as the new opt-in profile
`rise-world-3` (`rise-world-2` plus `visits.regard_remembered` in data/rise_world.json): when the founder
arrives at a settlement they have visited before, how each living person there regards the founder, and how
the founder regards them, is carried over unchanged from the last visit. No number is involved.
`rise-world-1` and `rise-world-2` keep their meaning (each visit starts from 0), so games already begun play
as before; `rise_world.NEW_GAME_PROFILE` names the profile an app should start new games with. **Claude's
reading, for the user to correct:** nothing fades with time away, however long; a fading rule would be a
further choice with numbers.

### Households in dated starts (user's rules, 13 and 16 December 2026; built as the opt-in profile `retinue-1`)

Given by the user on 13 December 2026, 8:46 PM Halifax, in reply to the app contract
(`docs/engine/APP_CONTRACT.md`), which said the dated starts have no household sheet. His words: "Dated
starts can have the household sheet if the character is part of someone's household retinue, or starts a
household, or joins one."

The rule as recorded:

- A character in a dated start (1415 and the others) has a household sheet in three cases: they belong to
  someone's household or retinue, they start a household of their own, or they join one.
- A character in none of these has no household sheet.

Status: recorded only. The dated starts keep no households, retinues or household stores today (a 1415 game
holds the character, their own stock and the scene). Nothing was built or changed for this entry.

Added by the user on 13 December 2026, 8:55 PM Halifax: "Retinue household depends on campaign/setting. for
example in A Scot's Tale, Eoin joins Sir Richard's Retinue though he wouldn't know everything under Sir
Richard's ownership."

- What a retinue household is and holds is set by each campaign or setting, not by one rule for every game.
- A member of someone else's retinue sees the household sheet only as far as that character knows it. Joining
  a retinue does not reveal everything its head owns. This is the engine's standing principle (characters act
  and see only on what they know) applied to the sheet.

Added by the user on 13 December 2026, 8:56 PM Halifax: "Anyone can theoretically request to join a retinue,
depending on organization there may be a process of passing along the request"

- Any character may ask to join a retinue. Asking is an attempt, as every player action is: it is never
  granted by the asking.
- Depending on the organisation, the request may have to be passed along (for example through someone in the
  retinue) before it reaches whoever decides. How many hands it passes through is set by the organisation.

Added by the user on 13 December 2026, 8:59 PM Halifax: "Stewards if the Organization has one can balance
funds/costs/income to determine ability to finance another household member and require evaluation before
admitting them, it still would in the end require the approval of either a Seneschal or the head of the
organization. Smaller organizations may be as simple as asking a member and him telling their boss"

- Where the organisation has a steward, the steward can weigh its funds, costs and income to judge whether it
  can afford another household member, and can require the newcomer to be evaluated before admission.
- The steward's judgement is not the admission. In the end it needs the approval of a seneschal or of the
  head of the organisation.
- A small organisation may be as simple as asking a member, who tells their head.

Added by the user on 13 December 2026, 9:06 PM Halifax (the steward's sum and the evaluation), his words:
"member cost for first year = provided quality and type of gear + food x 1 year + x amount of Farthlings per
day based on skill+gear(q)+veterancy (divided by 2 sets wage). Each successive year cost = Food x 1 year +
wage x 1.5 Veterancy (Year 1 is wage, year 2 is 1.5 the wage, year 3 is 2x the first years wage and so on).
Evaluation based on declared skill-set and required skill-set."

- **First-year cost of a member** = the gear the organisation provides (by its type and quality) + a year's
  food + a year's wage.
- **Daily wage**, in farthings = (skill + gear quality + veterancy) divided by 2.
- **Each later year** = a year's food + that year's wage. The wage rises with years served: year 1 is the
  wage, year 2 is 1.5 times it, year 3 is 2 times it, and so on. Gear is a first-year cost only.
- **Evaluation** compares the skills the newcomer declares with the skills the organisation requires.

The engine developer's reading, for the user to confirm before it is built (no number here is adopted yet):

- CONFIRMED by the user on 13 December 2026, 9:10 PM Halifax ("Steady rise is correct, but add in exponent
  for deeds / relationship to organization"): the wage rises by half the first-year wage each year (1, 1.5,
  2, 2.5 ...), not by multiplying every year.
- Added with that confirmation: a member's deeds and their relationship to the organisation also raise the
  wage, as a further factor on top of the steady rise. How strong that factor is, what counts as a deed, and
  whether a poor relationship can lower the wage are not set: to be put to him as options with numbers. The
  engine already keeps deeds apart from words (people view) and a standing number per person
  (`rise-standing-1`, shown only today); using either to change pay would be new behaviour.
- Added by the user on 13 December 2026, 9:40 PM Halifax: "5 increments of .75 increases instead of .5", and,
  when asked what the numbers apply to, at 9:42 PM: "Heroic/Advantageous Deeds provide a .75 wage increase
  upon recognition, that is aside from the yearly increase."
  - The yearly rise stays as confirmed: half the first-year wage each year.
  - A heroic or advantageous deed, once it is recognised, raises the member's wage by 0.75 of the wage. This
    is separate from the yearly rise and is added to it.
  - The rise comes on recognition, not on the deed itself: a deed nobody in the organisation recognises
    changes no pay (the engine's rule that people act only on what they know).
  - Asked what the 5 counts, the user answered at 9:42 PM: "levels I guess of deed." So deeds come in 5
    levels, each level a step of 0.75. He offered this as a first thought ("I guess"), so it is to be
    confirmed with the options below before building.
  - CONFIRMED by the user at 9:43 PM, who wrote the five steps out: ".75 / 1.50 / 2.25 / 3.0 / 3.75". A
    recognised deed raises the wage by its level: level 1 by 0.75 of the wage, level 2 by 1.5, level 3 by
    2.25, level 4 by 3, level 5 by 3.75.
  - He also answered "yes" at 9:43 PM to the reading put to him ("a level 1 deed adds 0.75 of the first-year
    wage and a level 5 deed adds 3.75"), so the steps are counted on the first-year wage, as the yearly rise
    is. Still to be put to him as options: what places a deed at each of the 5 levels, whether a
    member's deed rises add up or only the highest counts, who recognises a deed and how, and whether a poor
    relationship can lower pay.
- Whether "veterancy" inside the daily wage is the same count of years that also raises the wage each year,
  or a separate measure of earlier service, is not settled.
- The scales are not set: what number a skill, a gear quality and veterancy each contribute (the engine's
  skills run 0 to 100), and whether the halved sum is rounded to whole farthings up or down.
- A declared skill is the newcomer's claim. Whether the evaluation tests it (the engine deciding by the
  character's real skill, with replayable chance) or takes it on trust, and how far short of the required
  set still passes, are to be put to him as options.

Added by the user on 13 December 2026, 9:07 PM Halifax: "time for request to be passed along depends on
distance + means of transit speed + availability of courier/superior"

- How long a passed-along request takes is not a fixed number. It comes from the distance it must travel, the
  speed of the way it travels, and whether a courier and the superior are available.
- This matches the engine as it stands: roads already give travel times, and the request can wait for a
  carrier or for the person who decides to be present.

Added by the user on 13 December 2026, 9:08 PM Halifax: "organization hierarchy depend on type, size,
traditions/culture"

- Which offices an organisation has (a steward, a seneschal, others) and who answers to whom is not one fixed
  ladder. It depends on the organisation's type, its size, and its traditions or culture.
- So each organisation's ranks are data for its campaign or setting, like the retinue household itself.

Still the user's to choose before it is built, each to be put to him as options with numbers: what a retinue
member does get to see by default (their own keep and dealings only, or also what they have been shown or
told), where a campaign leaves it unsaid; how a character starts a household in a dated start and what it
costs; for joining, the points under the steward's sum above, which funds and income the cost is set against,
how long an evaluation takes, the travel speeds by means of transit where the engine has none yet, the offices for each type, size and culture of
organisation (research with sources where it is historical), and what moves the head's or seneschal's answer to yes or no. The sheet itself will be the
existing `fulcrum-household-1` field set, with the parts the character does not know left out as "not known",
never shown as empty.

#### The user's choices of 16 December 2026, and what is built (`retinue-1`)

The open details were put to the user as five cards on 16 December 2026. **ADOPTED by the user**, all times
Halifax:

1. **Wage scales, 8:34 PM: "Match 1415 pay".** In his formula (daily wage in farthings = (skill + gear quality
   + veterancy) divided by 2) skill counts as skill / 2.5 (so 0 to 40), gear counts 8 a grade, and veterancy
   counts 2 a year. An archer with skill 60, grade 2 gear and 4 years earns 24 farthings a day (6 pence); a
   man-at-arms with skill 80, grade 5 gear and 10 years earns 46. The card stated these readings and he chose
   it without correcting them: gear comes in 5 grades, veterancy is the years served before joining, counted
   up to 10, and halves round down. The 1415 Crown rates on the card (archer 6 pence, man-at-arms 12 pence a
   day) were given from the developer's memory and are not yet checked against a source.
2. **Evaluation, 8:34 PM: "Tested, near misses by chance".** The engine judges by the newcomer's real skill,
   not the claim. Real skill at or above the need passes. Up to 10 points short passes half the time, on one
   replayable draw. Lower fails.
3. **The answer, 8:35 PM: "Coin, a pass and standing".** The seneschal or the head says yes when the treasury
   holds the whole first-year cost, the evaluation is passed, and the head's standing toward the asker is 0
   or better. This is the first rule in which standing changes an outcome.
4. **The sheet, 8:35 PM: "Plus what they see or are told".** By default a retinue member sees their own pay,
   food, issued gear and duties, and the sheet fills in as the character is shown or told things. The rest
   reads "not known".
5. **Starting a household, 8:36 PM: "A roof and 30 days' food".** A dwelling the character owns, rents or was
   granted, and 30 days' food in hand for every member. No fee.

**Built** (`runtime/retinue.py`, numbers in `data/retinue.json`, tests in `tests/test_retinue.py`). A dated
start has these rules only when it is started with the character choice `retinue_profile: "retinue-1"` beside
an opening. Without it nothing changes, and games already saved are untouched.

- A character can ask a member of a retinue who stands in the same place. Asking is an attempt. The request
  is passed along hand to hand (each hand-on takes the way on foot at 4 km an hour, plus any wait the campaign
  states), the steward has the newcomer tried and works the sum, the head or seneschal decides, and word
  comes back. The player is told only what the character lives through: the trial's verdict and the answer.
- The steward's sum, the evaluation and the answer are each recorded with their numbers and their reason.
- A member is paid for each whole day served, in farthings, out of the organisation's own coin (conserved:
  what the company pays, the member holds). What the treasury cannot pay stays owed and shows as a debt.
  The wage rises by half the first-year wage each year of service.
- A member, and a character who starts a household, has the household sheet (`fulcrum-household-1`,
  campaign `core`). A character in neither has none.

**The engine developer's numbers and readings, for the user's review** (none adopted):

- A year is 365 days; a day's food for one member costs the organisation 4 farthings; a day's food in hand
  is 1,000 grams; an evaluation takes 1 hour; a head's standing toward a stranger is 0.
- "Skill" in the wage is the real skill in the post's main skill when it was tried, otherwise the declared
  one. "Gear quality" is the grade of the gear the member serves with. Where a post needs several skills, the
  worst shortfall decides the evaluation. The answer walks back the way the request went.
- The 1415 openings carry one **fictional** test company at the quay (an archer to ask, a steward, a
  captain; 20,000 farthings; the post of archer needs archery 50 and comes with grade 2 gear worth 480
  farthings). It names no real captain and is there so the rules can be played.
- A newly made dated-start character has no skills in the engine. The test opening gives them archery 55
  and 2 years of earlier service. **How dated-start characters get their skills is the user's to choose.**
- Gear and the organisation's food are counted as costs only: dated starts keep no gear or food stores yet,
  so no item is handed over. Asking takes time only in a game with the dated-start clock (2 seconds a word).

**Not built, still the user's to choose:** the deed rises (his steps 0.75 to 3.75 are recorded in the data
file but nothing applies them: what places a deed at each level, whether rises add up, who recognises one,
whether poor standing lowers pay); means of transit other than walking; the offices for each type, size and
culture of organisation; household members beyond the character; and leaving or being put out of a retinue.

### Characters across playthroughs, and the Chronicle's tabs (user, 13 December 2026)

**ADOPTED by the user on 13 December 2026, 8:00 PM Halifax**, in answer to the phone app's question whether
Timeline, Personal and People should show the same entries for a new character ("No"). In the user's words:
"characters personalities are persistent, but not across games. backstories, traits, etc, etc can all change
between playthroughs. Only historically represented characters are locked to their personalities and their
entries could be persistent so that across playthrough people can learn more about them in different ways".

Recorded as rules:

1. A character's personality is fixed for the whole of one game.
2. Invented characters are not fixed between games: their backstories, traits and the rest may differ from one
   playthrough to the next.
3. Historically represented characters are locked to their personalities in every game.

**An idea, NOT adopted:** the entries about historical characters could carry over between playthroughs, so that
players learn more about them in different ways. The user is open to it; it is not a rule and nothing has been
built. It comes back to the user as a choice (how much carries over, and whether a new game starts with it
visible).

Nothing in the engine changed for rules 1 to 3: no engine code changes a personality during a game, and a new
game builds its invented people afresh. They are recorded here so that later work keeps to them.

**The tabs (`chronicle-tabs-1`, ADOPTED by the user on 13 December 2026, 8:40 PM Halifax).** The three tabs
showed the same entries because every record a new character holds names that character. Three options were
put to the user: (A) shared moments in both Personal and People; (B) each entry in one tab only; (C) Personal
holds only facts about the character. **The user chose: "A + C + important (+70) relationships".** Recorded as:

1. Timeline is everything the character holds, in order.
2. Personal holds the facts about the character (what they hold, were given, owe or were ordered: option C) and
   what they did or agreed, including with other people (option A). Records that only describe a place are left out.
3. People holds the records that name someone else, including what that person said. A shared moment, such as
   an offer made to the character, is in both Personal and People (option A).
4. A person whose standing with the character is **70 or more** is important, and all of that person's records
   also show in Personal. The number 70 is the user's. Standing is the number of `rise-standing-1` (-100 to 100).
5. Places is one entry per place the character has records about.

This decides only which tab shows a record. The mark is in `data/chronicle.json`; `runtime/chronicle_view.py`
says who is important; the local host (`history_views.py`, `gameplay_views.py`) applies the split. A game with no
relationship rule has no important people. **Claude's reading, for the user to correct:** "A + C" is taken as
both together (Personal = facts about you plus what you did and agreed), and "important" as the +70 mark above;
70 sits above the existing word band "close" (60 and over), and no new word band was added.

**Places and readable scenes (built 14 December 2026).** `runtime/place_view.py` (`fulcrum-places-1`) lists the
places a character has records about and gives every scene a readable title and one description shape; see
`RISE_WORLD_API.md`, "Places view and readable scenes". New first-Rise receipts are stamped with the place they
were recorded at (display only; wording unchanged; older receipts keep their meaning and simply name no place).
No rule and no number is involved. **Claude's wording, for the user to review:** the readable names in
`data/places.json` ("The commons", "The clearing", "The footpath from the commons to the clearing").

### Settlements side by side (speed only, 14 December 2026)

Batch 1 of the user's batched plan (13 December 2026) asked for a duchy year to run much faster, with results
identical to today's. This changes no rule and no number, and adds none.

**What was built.** `runtime/side_by_side.py` lives the settlements' days on several processor cores at once.
`tools/duchy_years.py --workers N` uses it (`--workers 0` takes every core the computer has; the default, 1,
runs as before). A run can be stopped and carried on with a different number of cores: the saved file is the
same either way. The helpers are started the way Windows starts processes, so the same code runs on Windows.

**Why the results are the same.** Within a day, settlements touch each other in three ways only, and each is
kept exactly as it was:

- *The carrier's cart.* On a visit day a carrier goes round its circuit in order, so a circuit is lived whole,
  in order, on one core (different circuits go side by side). On other days every settlement is on its own.
- *Moving and founding.* These still happen in one place, on the whole duchy, after every settlement's day. On
  a day when nobody anywhere gets as far as choosing somewhere to move to, nothing has to cross between cores.
  On a day when somebody does, and on the first day of every month (dues, support, founding, levels), every
  settlement is brought home first and the day ends exactly as it always has.
- *The land.* Each settlement draws only on the cells within its own reach, and those travel with it.

**What was checked.** The same duchy (23 settlements, 6,819 people, `--proposed`) run for 2 years on the
released code and on this code with 4 cores: both year files match in every figure, and so does the whole saved
state (every person, stock, ledger, record and log). 45 days under `region-settle-6`, `carrier-6`, `land-1` and
`livestock-3` match too. `tests/test_side_by_side.py` repeats the comparison on a small region (two circuits,
carrier visits, a month start, hungry households moving) on every run of the suite. Not checked: a Windows
computer (the cloud machines run Linux; the Windows way of starting helpers is the one used everywhere).

**What it gives, honestly.** On a 4-core cloud machine the first year took 480 seconds before and 214 after
(2.2 times faster); the second year 517 before and 270 after (1.9 times). That is well short of the hoped-for
minute, for two reasons that more cores do not fix:

- The City holds a third of the duchy's people, and one settlement's day cannot be split. The City alone
  takes about 0.4 to 0.5 seconds a day, so about 150 to 175 seconds a year however many cores there are.
- On days when people move between settlements (about 1 day in 3 by the start of the third year) every settlement has to
  be brought home and sent out again, which costs about 0.4 seconds each time.

Three small trims that change no result are included, worth about 15% together: amounts of goods are turned
into text once and remembered, a household's food is added up without looking the food table up for every
item, and each job's working blocks in a far settlement are worked out once instead of for every person every
hour. The rest of the time is spread thinly over the hourly life of each person; there is no single slow spot
left to trim.

**What would get a year under a minute** (none of it done; the first two are the user's to choose because they
change what is simulated): a coarser way of living far settlements than two blocks a day; letting moves between
settlements happen once a week instead of any day; and, as engine work only, splitting each carrier's round so
the City's circuit need not share one core on visit days (this waits for the duchy stabilising branch, which
is changing the same lines).

### People on the road when they move (`travel-1`, the user's rule, 13 December 2026)

**The user's rule (13 December 2026, 9:27 PM Halifax, in his words):** "Distant people don't actively travel,
they are transplanted to their new settlements with necessary travel supplies deducted and are unable to act
for the length of time they are supposed to be traveling, their survival stats are frozen with them."

**What was built.** A new opt-in profile, `region-settle-7`: `region-settle-6` with this rule added. Earlier
profiles and saves are unchanged (movers still arrive and act at once there). Under `region-settle-7`, when a
household or a young adult moves to another settlement:

- they are set down in the new settlement's books at once, as before;
- their food for the journey is eaten from what they carry before anything is handed over (counted in the old
  settlement's ledger as eaten, so every gram is still accounted for);
- for the hours of the journey they are "on the road": they do no work, eat no meals, cannot be moved again,
  and their hunger and health stand still. On the hour the journey ends they come off the road, and the food
  they ate on the way counts toward that day.

**The user's choices (13 December 2026, about 9:33 PM Halifax, on two decision cards).**

1. *How long a move takes.* Options put: (1) by distance at 3 km an hour, in whole hours, at least 1, so the
   30 km day's walk takes 10 hours (recommended by Claude); (2) one full day for any move; (3) a household 2 km
   an hour and a young adult alone 4 km an hour, so 30 km takes 15 hours or 8. **The user chose option 3:
   "Families slower than one person".** Hours are whole, rounded up, and at least 1 (the rounding and the
   1-hour floor are Claude's, for review).
2. *What travel supplies are deducted.* Options put: (1) each person's ordinary daily food for the hours
   travelled, going with what they have if it is less (recommended by Claude); (2) a full day's food each for
   any move; (3) as 1 at a labourer's larger ration; (4) as 1, but no move without the journey's food. **The
   user chose option 1: "Food for the hours travelled".**

The numbers are in data/region_settlement.json, profile `region-settle-7`, `migration.travel`. Any later change
is a new profile, not an edit.

**Claude's readings, for the user's review.** "Travel supplies" is food only (water, fodder for animals and
wear on shoes are not counted). The rule is applied to every move between settlements, near the player or far;
walking the road hour by hour near the player is not built. Households sent to found a new settlement are not
yet under the rule (that code is being changed by the duchy stabilising work). (Closed on 17 December 2026 by the opt-in
profile `region-settle-11`: see "Founding parties on the road" below.) Ageing, births and deaths of age
carry on during the journey; "survival stats" is read as hunger and health.

**Checked.** `tests/test_travel.py`: the hours follow the distance; the journey's food leaves the books and
both settlements still balance; travellers cannot act and their hunger does not move until the hour they
arrive; a young adult alone walks faster than a household; a household with no food still goes; earlier profiles move as before; and side by side on several
cores gives the same result as one at a time with the rule on.

### Founding parties on the road (`travel-1` in `region-settle-11`, batch 5 task R, 17 December 2026)

**Why.** The user's travel rule of 13 December 2026 (above) was built for households and young adults who move,
but the households sent to found a new settlement still arrived and acted at once. This closes that gap.

**What was built.** A new opt-in profile, `region-settle-11`: `region-settle-10` with founding parties put under
`travel-1`. Every earlier profile and every save keeps its meaning (founders there still arrive and act at
once). Under `region-settle-11`, when households found a new settlement:

- the party is set down in the new settlement's books at once, as before;
- the journey's length is the distance from the old settlement to the new site at the party's pace, in whole
  hours rounded up, at least 1 (the same rounding as for movers);
- each household's food for those hours (each person's ordinary daily food, the user's choice of 13 December)
  is eaten from that household's own stores before anything is carried, and counted in the old settlement's
  ledger as eaten; a household with less goes with what it has;
- for the hours of the journey nobody in the party can work, eat a meal or be moved again, and their hunger
  and health stand still. On the hour the journey ends they come off the road and the food eaten on the way
  counts toward that day;
- what the party carries is unchanged from the founding rule: everything it owns, its animals and its seed;
- the founding's record and the region's list of founded settlements now give the distance and the hours.

**The party's pace: ADOPTED by the user, 17 December 2026, 9:30 AM Halifax (card).** Options put: (1) a family's pace, 2 km an
hour, so 30 km takes 15 hours (recommended by Claude, because it is the number the user already chose for a
household: "Families slower than one person"); (2) 1 km an hour, so 30 km takes 30 hours and twice the food;
(3) 2 km an hour, but 1 if any household drives livestock. **The user chose option 1:
"Family pace, 2 km an hour".** The number is `migration.travel.km_per_hour.founding_party` in
data/region_settlement.json. Any later change is a new profile, not an edit.

**Claude's readings, for the user's review.** As for movers: travel supplies are food only; ageing and deaths
of age carry on during the journey. A new one: gifts voted by sponsoring councils are put in the new
settlement's stores on the founding day, before the party arrives (nobody can use them until it does). The
party's animals and fields stand untended for the journey's hours.

**Checked.** `tests/test_founding_travel.py`: the profile is `region-settle-10` plus only this; the hours follow
the distance; the journey's food and nothing else is used up, and every settlement's books still balance; the
party cannot act and eats nothing from its stores until the hour it arrives; a party with no food still goes;
the reason is recorded; earlier profiles found as before; and after the journey the new settlement lives on
with nobody lost, the same side by side on several cores as one at a time.

### Prewritten replies for Elin and Oren (user's rule, 15 December 2026; built as `rise-replies-1`)

**The user's rule, 15 December 2026, 12:09 PM Halifax, verbatim:** "For now, the prewritten responses will
speak for Oren and Elin".

Why it came up: the first-half-hour check (`FIRST_HALF_HOUR_CHECK.md`) found that speaking to Steward Elin
or Oren got no answer at all. AI does not speak for them; the engine's own prewritten lines do.

What is built (opt-in profile `rise-replies-1`, `data/replies.json`, `runtime/replies.py`):

- When the player speaks to Elin or Oren, one of that person's prewritten lines shows they heard. It is
  recorded as a receipt in that person's name, with the clock time.
- The line is picked by one replayable draw (`chance.py`): the same request always gives the same line.
- A reply is words only. It decides nothing, moves nothing and answers no question. What Elin or Oren
  agree to is still decided only by their own actions (the grant, relief, Oren's offer, the move).
- A game started without `reply_profile` is unchanged, and so is every existing save.

**The user's choice, 15 December 2026, 12:25 PM Halifax, verbatim: "A + B + C"**, on a card offering
A (show they heard you), B (heard you, plus what to ask) and C (answer by topic). All three together are
built as a second opt-in profile, `rise-replies-2`; `rise-replies-1` (A alone) stays as it is. A reply under
`rise-replies-2` has up to three parts, in this order:

1. **Heard you.** One of the person's three lines, picked by the one replayable draw.
2. **An answer by topic.** If one of six topics is spotted in the player's words (grant, food, footpath,
   work, moving, repair, tried in that order; whole words only; one topic a reply), the person's prewritten
   line on it, such as "Oren says he will not think of moving while his repair is unfinished." Spotting a
   topic only chooses which prewritten line is shown: the player's words are never turned into an action.
3. **What to ask.** One pointer to what that person can do for the player now, if anything: for Elin the
   grant to ask for or accept, upkeep owed, or relief after a short meal; for Oren an offer waiting, work
   owed, or the move once a camp stands. A pointer promises nothing.

Claude's in `rise-replies-2`, for the user to review (all in `data/replies.json`): the wording of all
twelve topic lines and seven pointers, the six topics and the words that count as each, the order they are
tried in, one topic a reply, and which pointer is given when. Each topic line only restates what that
person's own actions already say or the adopted rules they act by, so it holds whatever the state of the game.

Claude's, for the user to review: the wording of all six lines and their number (3 each, equal weight);
recording each line as the person's deed rather than their words, since no line quotes them; and the reading
that a reply adds no time (under `clock-1` only the speaker's own words are counted, as before).

## "Why did that happen?": the reason for each result (14 December 2026, batch 2, edition 4.1)

**What was built.** Every result a player sees can now be asked "why?". The engine records its reason at
the moment it decides, and publishes it as the data set `fulcrum-reasons-1` (runtime/reasons.py, wording in
data/reasons.json, promises in APP_CONTRACT.md). No rule and no outcome changed, and no wording of an
existing result changed.

- First Rise: every receipt carries who decided (the player, a rule of the campaign, or a named character by
  their own rule) and the values the decision went by. Every conversation is explained. A refused attempt
  now tells the cause when the character could know it ("You need to be at the clearing"); before, a refusal
  gave no cause at all.
- Living duchy: every command and every attempt in a free-text command.
- A save from before this edition loads and plays on. Its old results say plainly that no reason was recorded.

**Only what the character could know.** A reason never holds another character's stores or unspoken reasons.
When Oren declines to move, the reason says that he decided for himself and did not say why.

**The user's choice on chance (14 December 2026, 10:26 AM Atlantic, on a decision card).** What a player is told about chance when a
result was uncertain. Options put: (1) words only ("The chances of that were poor."), matching his rule F1 of
2 December 2026 for warnings (recommended by Claude); (2) odds to the nearest quarter, no draw; (3) full
numbers, the chance in 100 and the draw; (4) nothing about chance. All four are built
(data/reasons.json, `chance.shown`). **The user chose option 1: "Words only".** It is in force; the other
three stay built and unused. The exact odds and draw stay in the engine's own record. The first Rise has no chance in it.

**Claude's, for the user's review.** All the sentences in data/reasons.json. The words for how likely
something was (slim, poor, about even, good, very good) sit on the risk bands already in data/freetext.json
(under 25, 45, 60 and 80 in 100), which are Claude's numbers from 2 December. The nearest-quarter rounding in
option 2.

**Not built.** Reasons in dated starts. Reasons for things that happen in the living duchy without the
player's command (deaths, births, news): the settlement's decision log knows more than one character could,
so what a character may learn of other people's reasons needs the user's rule first.

**Checked.** `tests/test_reasons.py`: three days of the first Rise (the grant, the camp, the shelter, going
short, Elin's relief, Oren's deal taken and lapsed, the ford, foraging, rest) give 187 results and every
one has a reason; five refused attempts each tell their cause and change nothing; no reason names another
household's stores; an old save loads, says "none recorded" for old results and records reasons for new ones;
every reason the engine records has wording and the reverse; a contest on the living duchy is explained in
the form in force with no number shown; reading reasons changes nothing.

### The clock in dated starts (`clock-2`, the user's rules, 13 and 14 December 2026)

Built as batch 2, task I. A dated start such as 1415 can now keep the same 24-hour clock as the first Rise.
It is a new opt-in profile, `clock-2`, in `FulcrumEngine/data/clock.json`. `clock-1` is not edited, and a
dated game started without the profile is exactly as before.

**The user's rules.**

- 13 December 2026, 8:01 PM Halifax: "conversation/speech will use rise rules, actions will be... kinda like
  dnd/pathfinder. Major actions take more seconds, minor ones take less seconds, etc". So speech takes
  2 seconds a word, as in Rise.
- 14 December 2026, 10:26 AM Halifax, on a decision card: three sizes of action, **minor 2 seconds, standard
  4 seconds, major 6 seconds; travel and work keep their real length.**

- 14 December 2026, 8:27 PM Halifax, on a decision card (options 06:00, 09:00, 12:00): **"06:00, dawn (same
  as Rise)"**. Every dated start opens at 06:00 unless its campaign names an hour. The sources for 1415
  record no hour.

- 14 December 2026, 10:09 PM Halifax: **"it's fine"**, to the list of which size each action is, which
  Claude proposed that day. The list is adopted:

   | What the player does | Without the clock | With `clock-2` |
   |---|---|---|
   | Look around a place (quay, yard, passage, desk; Henry V's view of the embarkation) | 20 s | standard, 4 s |
   | Hand over the sealed dispatch | 10 s | minor, 2 s |
   | Ask the quay worker to carry the dispatch | 15 s | speech: the 9 words of the request, 18 s |
   | Speak to someone | no time | speech, 2 s a word |
   | Walk between places | 45 s | travel, unchanged: 45 s |
   | Try the gate shortcut | 30 s | travel, unchanged: 30 s, also when the gate is shut |
   | Carry out an equipment order | no time | would be major (6 s); no dated start reaches it, so it is not timed |
   | Free text the engine cannot yet resolve | no time | no time: nothing happens |

   No action a player can take today is major.

- 14 December 2026, 10:12 PM Halifax: **"it's fine"**, in answer to Claude's note that one point had no
  rule: if a player talks while a timed look is under way, the talk takes its seconds and the look does not
  move forward. Read as: this stays as built. Claude told him this reading and asked him to say if he
  meant otherwise; on 15 December 2026, 12:08 PM Halifax, he answered "it's fine" again. Confirmed.

**How it works.** The choice is made when the game is created (`clock_profile: "clock-2"` beside the
opening). The rules are copied into the save. Each action's length is set from its size once, as the scene
is saved, and the action's own wording is brought into line ("Look around the quay for 4 seconds"), so the
game never says one length and takes another. The delivery deadline of the "against the hour" opening stays
180 seconds: with shorter looks it is easier to meet, and talking now uses it up. The clock decides nothing
else. The engine alone still decides every outcome, and no chance is involved.

**Checked.** `tests/test_clock_dated.py` (14 tests): the game opens at 06:00:00; a look takes 4 s, a
hand-over 2 s, a walk 45 s, a shut gate 30 s; asking the worker takes 18 s; five spoken words take 10 s and
are stamped with the time they began; the people data carries times; the deadline still closes the delivery;
the other dated starts and Henry V's opening take the clock; a game without the profile is unchanged; the
first Rise refuses `clock-2` and a dated start refuses `clock-1`.

### Plain words in the first Rise (batch 3 task J, 16 December 2026; built as `rise-words-1`)

Why it came up: the first-half-hour check on 4.0 (`FIRST_HALF_HOUR_CHECK.md`) found 15 wording faults:
five refusals that gave only a general message, five bare counts of seconds or internal names ("0/43200
seconds worked", "3600 elapsed seconds pass", "founder"), and five pieces of engine wording ("committed
facts", "Testimony from", "local records", "settlement action", "process boundary").

No rule is changed and none is added. This is wording only: the engine decides every result exactly as
before, and the same presses give the same stores, work, hunger and clock with the words on or off (tested).

What is built (opt-in profile `rise-words-1`, setup choice `wording_profile`, `data/wording.json`,
`runtime/wording.py`):

- A refused attempt says the reason the character could know, taken from the reasons data set
  (`fulcrum-reasons-1`), then "Nothing changed and no time passed." A cause the character could not know
  (someone else's stores or plans) is still not told; the message says plainly that it cannot be told.
- Lengths of time are given in hours and whole minutes (rounded down; under a minute says "less than a
  minute"), never in seconds. Work shows the time left. Letting time pass shows the span and, in a game with
  a clock, the clock time.
- Speech is shown as "You say:"; the action list has plain descriptions; the camp line reads "The camp has
  2 people and shelter for 2."
- A game started without `wording_profile` is unchanged, and so is every existing save and every stored
  receipt: the words are only used when a new result is written in a game that chose them.

**All of this wording is Claude's own, not the user's**, kept in `data/wording.json` for the user's review
(sent to the user as one list on 16 December 2026). The existing reason sentences in `data/reasons.json`
(also Claude's, flagged on 14 December 2026) are reused unchanged as the refusal reasons.

**Checked.** `tests/test_wording.py` (10 tests). First-half-hour check with the profile: 6 faults, down from
21; all 15 wording faults are gone and the 6 left are the stores, meals and household-sheet faults of task K.

Not covered: the words of results that the check did not flag (for example "Inputs are reserved", "No
departure or labor agreement is made", "work minutes since rest"), the dated starts, and Rise on the living
duchy.

## One sign-in across the apps (the designer's choice, 16 December 2026)

Not an engine rule: the engine never sees an account. Recorded here so the choice is kept with the others.

- **Chosen by the designer on 16 December 2026, 8:41 PM Halifax, in his words:** "Email & Password sign in
  with a forgot password tick and google sign--in". The same on the web app and the phone app.
- **Chosen by the designer on 16 December 2026, 8:46 PM Halifax (card):** the Windows app is linked to the
  account once, at the first start, and then plays offline.
- Games between devices. **Ian's rule, 16 December 2026, 8:49 PM Halifax, in his words:** "Online devices sync if you manually sync or
enable auto-sync on devices that are turned on, your offline devices or devices that are turned off or
don't have the setting enabled won't sync. Bypassing the clash of which offline copy wins further by
date-reading. Newest dated save takes precedence, can offer the player to make a second save for the
playthrough to follow a different path another time."
  My reading, for Ian to correct: games do follow the account. Each device has a "Sync now" button and an
  auto-sync setting that is off until the player turns it on. A device that is offline, switched off, or has
  auto-sync off is left alone. When two copies of the same game differ, the one saved most recently (by the
  real date and time of the save) becomes the game, and the player is offered the other copy as a second
  save, to follow that path another time. Nothing is ever thrown away without that offer.
  The plan and the work order for the app builder are outside this repository.
- **Chosen by the designer on 16 December 2026, 9:10 PM Halifax (decision card, option 1 of 2, "Real date last saved"):**
  the "newest" copy is the one with the latest real date and time of its last save, not the one furthest
  along in game time.
- **The engine's part, built 17 December 2026 (batch 4 task O, `fulcrum-carry-1`, `runtime/save_carry.py`,
  `data/save_carry.json`):** a saved game packs into one checked file and unpacks on another device with
  nothing lost; a damaged file or a file that is not ours is refused; every game carries an identity card
  (playthrough, game, copy, date of last save) so two copies can be told apart; the newest dated copy is
  taken and the other is offered as a second save, which becomes a game of its own in the same playthrough.
  Accounts, the server, the "Sync now" button and the auto-sync setting are the apps' and are not built.
  Mine, for Ian to review:
  - when one copy is simply the other played further, it is taken whatever the dates say and no second save
    is offered, because nothing would be lost (so a device with a wrong clock cannot roll a game back);
  - two different paths saved in the very same second: the one saved more often is taken;
  - a game remembers its last 200 saves for this; older than that is treated as a clash;
  - the file ending `.worldloom-save`.
- **Chosen by the designer on 16 December 2026, 9:25 PM Halifax (decision card, option 1 of 3, "Up to 3"):**
  one playthrough may keep up to 3 second saves. When it is full, the player is asked which second save to
  replace, or to let the losing copy go. Ordinary separate games are not limited.

## Stores, meals and the household sheet (16 December 2026, batch 3 task K, edition 4.1)

**Rule adopted by the user, 16 December 2026 (decision card, option 1 of 3, "Carry food in a pack").**
In the first Rise, food is where someone carries it. The founder packs up to 4 grain portions at the
stores (a day's meals; the number was on the card), eats from the pack when away at a meal time, receives
grain into the pack when it is handed over away from the stores, and puts everything away on walking home.
The options not chosen were "Eat on getting home" (hungry and unable to work until back, then eats at once)
and "An hour to get home" (no hunger if home within 1 hour of the meal). The rule is the new opt-in profile
`rise-needs-4`; `rise-needs-1` to `rise-needs-3` and every game started under them are unchanged. Full text:
NEEDS_AND_RELIEF_RULES.md, "R00 profile `rise-needs-4`".

Details set for the build, Claude's, for the user's review: handed-over grain may take the pack past 4
portions (the limit applies to packing); only the founder has a pack; packing and unpacking take no time;
Elin still lends after any recorded shortfall, even when the camp holds grain the founder could not reach.

**Household sheet (`fulcrum-household-1`, additions only).** The sheet now has `stores`: where the
household's stores are, what they hold, what part is set aside (seed, work under way) and what is free,
and what the founder carries. Age and job in the first Rise stay empty because that campaign keeps no such
record; the sheet now says so in `sections.age` and `sections.job` instead of leaving a bare blank. No age
or job was invented.

**What the check shows.** `tools/first_half_hour.py` now plays `rise-needs-4`. The three results that
disagreed with the stores, the missing stores section and the two unexplained empty fields are gone: 21
faults on 4.0, 15 now, all 15 being the wording faults of task J.

## When AI turns run out (batch 5 task S, 17 December 2026)

**The designer's rule already adopted (11 December 2026):** every buyer has 400 AI turns a month, with
packs on top. Counting turns for an account is the apps' work, not the engine's.

**What the engine guarantees.** A game is fully playable with no AI. The AI only ever read the player's
words; the engine decided every outcome. With the AI off, the engine's own rule-based reader reads the
words and every listed action works as before. `tests/test_ai_off.py` checks this with no key and the
network shut: all 25 listed actions of the first Rise are accepted at least once, the founder speaks to
Elin and to Oren, every command of the living Rise is played, a typed line for every verb is played or
answered plainly, and however the reader is off (switched off, no key, limit spent, service out of reach)
the game is identical to one that never had a reader.

**Known limit, reported to the designer.** The rule-based reader has no words for seven verbs (move,
take, give, trade, make, work, promise). These are attempts the engine records without an effect, so the
world does not differ, but a player with the AI off is asked what they mean. Giving the rule-based reader
words for them would be a new opt-in free-text profile (the old ones keep their meaning).

**Asked for by the designer on 17 December 2026, 9:38 AM Halifax ("Yes", to teaching the plain reader those
words as a small opt-in addition).** Built as `freetext-3`, used by the new opt-in game profile
`rise-world-3` (otherwise identical to `rise-world-2`, which stays the default). The reader now recognises
the seven verbs and gives the engine's existing answer for them ("To travel, choose a place on the map.",
or that the world cannot play it yet). It adds no effect: what giving, taking, trading, making and
promising do in the world are rules still to be chosen by the designer. The word lists
(`data/freetext.json`, `parser.more_verbs`) are Claude's, for his review. They are tried only on a clause
the reader would otherwise not recognise, so nothing already understood is read differently.

**Fault found and fixed while testing (all profiles).** A typed line with spoken words followed by an
everyday action, such as `"Back soon," I fetch water`, failed with an internal error when the rule-based
reader read it; the game was unchanged but the player saw an error. It is now read and played. A failed
command is never written to a game's log, so replays are unaffected.

**Reader status** (`fulcrum-reader-status-1`, `runtime/reader_status.py`, numbers and sentences in
`data/reader_status.json`): AI on or off, why, requests left in the device's limit, the account's turns as
the app counted them, who read the last line, and a notice to show once.

**Chosen by the designer on 17 December 2026, 9:31 AM Halifax (decision card, option 1 of 3, "Warn at 50
and 10, then at 0"):** the player is warned once when 50 AI turns are left and once when 10 are left, and
told once when they reach 0. The options not chosen: a notice at 0 only; no notices, only a counter always
on the play screen. In every option the settings page shows the turns left. The card showed the "running
low" and "used up" sentences as a draft for him to edit; the wording in the data file stays Claude's draft
until he edits or confirms it.

## rise-world-3 holds both of the 17 December 2026 additions (release join note)

Two pieces of work finished on the same morning each added an opt-in profile
named `rise-world-3`. They are one profile: `rise-world-3` is `rise-world-2`
plus the plain reader's seven extra words (`freetext-3`; move, take, give,
trade, make, work, promise) and people remembering the founder between visits
(`visits.regard_remembered`). Both were asked for by the user on 17 December
2026 ("Yes and yes", 9:38 AM Halifax). `rise-world-1` and `rise-world-2` keep
their meaning, and `rise-world-2` stays the default; new games get
`rise-world-3` only when a host or app starts them with it
(`rise_world.NEW_GAME_PROFILE`).
