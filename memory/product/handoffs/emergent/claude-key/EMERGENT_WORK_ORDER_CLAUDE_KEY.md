# Work order for Emergent: run the web app's AI on Ian's own Claude key

From the engine project, 16 December 2026. Ian asked for his own Claude (Anthropic) API key to
be used by WorldLoom. This is the web-app half. Nothing here changes a game outcome: the engine
still decides everything, and the AI only suggests a listed action or restyles committed text.

## What to change

Today every AI text call goes through `EMERGENT_LLM_KEY` (`backend/ai_services.py`,
`backend/narration.py`, `backend/narration_eval.py`).

1. Add one server-side environment variable, `ANTHROPIC_API_KEY`. Ian enters it himself in the
   deployment's secret settings. It must never be in the repository, the browser, a save, a log
   or an error message. Add its name to the list of stripped environment names.
2. When `ANTHROPIC_API_KEY` is set, send the text calls straight to Anthropic with it:
   - narration (`NARRATOR` in `narration.py`),
   - the grounding checker (`CHECKER`, already Claude Haiku 5.5),
   - listed-action suggestions (`suggest_listed`) and voice-cast splitting (`cast_segments`).
   When it is not set, keep today's behaviour unchanged.
3. Models: narration `claude-sonnet-5-5`, checker/suggestions/casting `claude-haiku-5-5`.
   These are the engine developer's suggestion for cost; Ian has the final say.
4. Keep every existing guard exactly as it is: per-user daily caps, the daily spend limit, the
   grounding check, the fall-back to the engine's own text when the provider fails, no retries
   that could double-charge. The spend limit must count the Claude calls from their reported
   token usage.
5. Images, speech and transcription (Gemini, OpenAI TTS, Whisper) are not Claude services.
   Leave them on the Emergent key.

## Notes on the Claude API (checked 16 December 2026)

- Endpoint `POST https://api.anthropic.com/v1/messages`, headers `x-api-key` and
  `anthropic-version: 2026-10-21`. The official `anthropic` Python package is fine in this app.
- These models think before answering and thinking counts as output tokens. Do not send
  `temperature`, `top_p`, `top_k` or a thinking budget (they are rejected). Use
  `output_config: {"effort": "low"}` for the checker and suggestions, and give `max_tokens`
  room (2,048 or more) so a reply is not cut off.
- For strict JSON replies use `output_config.format` with a JSON schema, not "reply with JSON".
- Check `stop_reason` before reading the text: `refusal` and `max_tokens` are not answers.
  Treat both as "narration unavailable" and show the engine's text.

## Done when

- With the key set, the admin narration panel shows Claude as the provider used, and the
  spend figure moves with real usage.
- With the key removed, the app behaves exactly as it does today.
- The existing narration tests still pass, plus one test for each of the two cases above.
