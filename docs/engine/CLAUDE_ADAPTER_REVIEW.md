# Claude adapter review (`claude-messages-local-1`)

Reviewed 16 December 2026. Requested by Ian on 16 December 2026 ("connect my Claude API to
WorldLoom"). This is the "add Anthropic behind the same interface" step of
`docs/AI_PROVIDER_STRATEGY.md` (AIP-S2). It adds a second transport beside
`openai_proposals.py`; nothing about the OpenAI route, saves or earlier profiles changes.

## What it does

`FulcrumEngine/runtime/claude_proposals.py` sends one request to
`https://api.anthropic.com/v1/messages` (API version `2026-10-21`) for the existing task
`propose_local_action`: Claude picks one of the actions the engine listed for the player's own
words, or refuses. The broker, ledger, route checks and proposal validation are the ones the
OpenAI route already uses. Claude cannot play an action or change the world: the player still
reviews the proposal and only the engine commits a result.

- Reviewed models (a route must name one exactly): `claude-opus-5-5`, `claude-sonnet-5-5`,
  `claude-haiku-5-5`. Which one a host uses is the operator's choice, not the engine's.
- The key is read from the server process's `ANTHROPIC_API_KEY` only when a proposal is actually
  sent. It is never in model input, saves, the ledger or logs, and error bodies are never read.
- One request, no SDK, no retries, no fallback, no tools, no stored conversation, no redirects.
- The reply shape is fixed with `output_config.format` (a JSON schema listing only the allowed
  action IDs, the verbatim intention and the supplied evidence IDs). The engine validates it again.
- A refusal (`stop_reason: "refusal"`), a cut-off reply (`max_tokens`), any tool reply, a changed
  model name, bad usage numbers or an oversize body never becomes a proposal.

## Numbers set by the developer (for Ian to review)

| Number | Value | Why |
| --- | --- | --- |
| Effort | `low` | The task is one choice from a short list. These models always think first; `low` keeps that brief and cheap. |
| Smallest output room | 1,024 tokens | Thinking counts as output. Less room risks a cut-off reply, which is paid for and useless. Profiles should allow 2,048. |
| Largest reply read | 262,144 bytes | Twice the OpenAI adapter's, to leave room for thinking blocks. |

## What is tested and what is not

`FulcrumEngine/tests/test_claude_proposals.py`: 12 cases with made-up HTTP replies (request
shape and headers, the key never leaking, each reviewed model, disabled by default, bad keys,
unreviewed routes, HTTP and network failures without retry, refusals and cut-offs, changed model,
an unlisted action, usage checks, the real HTTP function).

**Not tested:** no live request has been made to Claude. Account access, real prices, model
quality on WorldLoom scenes and behaviour on Windows are unmeasured. A live check needs the
operator's own key, a finite budget and their go-ahead.

## Still needed outside the engine

- The local app's `operator_setup.py` accepts only the OpenAI route and refuses every profile on
  Windows. It needs a Claude route and a Windows-safe way to hold the profile before this can be
  switched on in the app.

## Claude as the reader of free text in living Rise (`claude-reader-1`, PROVISIONAL)

Requested by Ian on 16 December 2026 ("Build it"). `FulcrumEngine/runtime/claude_reader.py`, numbers and
instruction text in `FulcrumEngine/data/claude_reader.json`, called through `rise_world.read_words(game, text, ...)`.

- **What Claude does:** turns the player's typed words into a `fulcrum-interpretation-1` reading: what is
  said aloud, what is attempted (verb, who, with what), and what the player hopes will happen. Nothing else.
- **What Claude never does:** decide a result. The reading goes to the same `freetext.review` and
  `freetext.resolve` as the rule-based parser's reading. Hopes are kept as hopes and never become fact.
- **What Claude is shown:** the text, the character's name, the people the character can see, the list of
  weapon words, the verbs the engine knows and the engine's own word lists. No stocks, no hidden facts,
  nobody who is elsewhere.
- **The engine checks every field of the reply itself:** a verb must be one the engine knows; a target must
  be someone present (otherwise it is blanked and the engine asks who); an instrument must be a known weapon
  word; speech, hopes and "not understood" passages must be the player's own words, found in the text;
  everyday values (what to gather, where, how long, how much) must be the engine's own values. At most 8
  actions are read from one line.
- **When Claude is not used:** switched off, no key, an unreviewed model, the request ceiling reached, a
  refusal, a cut-off or misshapen reply, an error or a time-out. The rule-based parser then reads the words
  exactly as before, and the reading says why (`Reading.reason`).
- **Cost guard:** `ReaderBudget` is a hard ceiling on requests, counted before each one is sent, so a failed
  request is never free. One request per reading, no retries. An unreadable count file is treated as spent.
- **Replay and saves:** the reading is stored in the game's log with the command, so replaying a game never
  asks Claude again and gives the same game. Old saves and games played without the reader are unchanged.

### Numbers set by the developer (for Ian to review)

| Number | Value |
| --- | --- |
| Default model | `claude-haiku-5-5` (the cheapest; the host may choose Sonnet 5.5 or Opus 5.5) |
| Effort | `low` |
| Output room | 2,048 tokens |
| Time allowed | 20 seconds, then the rule-based parser reads |
| Longest text | 2,000 characters (the app's own limit) |
| Most people listed | 40 |
| Most actions read from one line | 8 |
| Suggested request ceiling | 5,000 |

### Tested and not tested

`FulcrumEngine/tests/test_claude_reader.py`: 10 cases with made-up replies, three of them through a real
living Rise game (a sentence the word list cannot read is played with the same result as the plain wording;
a hoped-for chest of gold adds no coin; nonsense gets a question; an outage falls back to the word list).

**Not tested:** how well Claude actually reads real players' sentences, its real cost per turn, and whether
its structured-reply schema is accepted as written. No live request has been made. The first live check
needs Ian's key on his computer.
