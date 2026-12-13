"""AI layer: presentation helpers (listed-action suggestions, voice casting, TTS, STT, images).

Everything runs through the Emergent Universal LLM key. The AI never decides outcomes, NPC actions or what a
player knows: that is the engine's job. Narration of committed results lives in narration.py.
"""
import os
import io
from typing import Optional
import json
import base64
import logging

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("irgs.ai")

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

# Provider/model options exposed in the UI. Default is GPT-5.6 Terra.
PROVIDERS = [
    {"id": "openai", "label": "ChatGPT", "model": "gpt-5.6-terra", "model_label": "GPT-5.6 Terra"},
    {"id": "gemini", "label": "Gemini", "model": "gemini-3.1-pro-preview", "model_label": "Gemini 3.1 Pro"},
    {"id": "anthropic", "label": "Claude", "model": "claude-sonnet-5-5", "model_label": "Claude Sonnet 5.5"},
]
DEFAULT_PROVIDER = "openai"
DEFAULT_MODEL = "gpt-5.6-terra"

TTS_VOICES = ["fable", "onyx", "nova", "sage", "shimmer", "echo", "alloy"]
ELEVEN_VOICES = [
    {"id": "el-chronicler", "label": "The Chronicler", "style": "Deep, measured elder", "fallback": "onyx"},
    {"id": "el-bard", "label": "The Bard", "style": "Warm, theatrical storyteller", "fallback": "fable"},
    {"id": "el-seer", "label": "The Seer", "style": "Hushed, mystical", "fallback": "shimmer"},
    {"id": "el-herald", "label": "The Herald", "style": "Bright, commanding", "fallback": "nova"},
]


async def suggest_listed(scene: str, options: list, recent: list) -> dict:
    """Suggest ONE of the engine-listed actions. Returns {'capability_id', 'reason'}; the player still reviews it."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage

    system = (
        "You help a player choose among actions a game engine has listed. Pick exactly one listed option id. "
        'Respond with STRICT JSON only: {"capability_id": "<one of the ids>", "reason": "one short sentence"}. '
        "Never invent an option and never claim what its result will be."
    )
    chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"sug-{os.urandom(4).hex()}", system_message=system) \
        .with_model("openai", "gpt-5.4-mini")
    listing = "\n".join(f"- {cid}: {title}" for cid, title in options)
    try:
        reply = await chat.send_message(UserMessage(text=f"SITUATION:\n{scene}\n\nRECENT RESULTS:\n" + "\n".join(recent) + f"\n\nOPTIONS:\n{listing}"))
        raw = (reply if isinstance(reply, str) else str(reply)).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        return {"capability_id": str(data.get("capability_id", "")), "reason": str(data.get("reason", ""))[:300]}
    except Exception as e:
        logger.error(f"suggestion failed: {e}")
        return {}


async def cast_segments(text: str, speakers: list, player: str = "") -> list:
    """Split narration into narrator / character-dialogue segments for full-cast voicing."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage

    system = (
        "Split the given story passage into consecutive segments for an audio drama. Respond with STRICT JSON only: "
        '[{"speaker": "narrator" or one of the KNOWN SPEAKERS exactly, "text": "..."}]. '
        "Quoted dialogue goes to the character speaking it if identifiable from the KNOWN SPEAKERS (the FIRST known speaker is the player character, addressed as 'you' — lines the player says belong to them), otherwise narrator. "
        "Everything else is narrator. Keep every word of the passage, in order, without rewriting."
    )
    chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id="cast", system_message=system).with_model("openai", "gpt-5.4-mini")
    try:
        reply = await chat.send_message(UserMessage(text=f"KNOWN SPEAKERS: {', '.join(speakers)}\nPLAYER CHARACTER (the 'you' of the passage; words the player says aloud are theirs, even when addressing others): {player}\n\nPASSAGE:\n{text[:4000]}"))
        raw = (reply if isinstance(reply, str) else str(reply)).strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        segs = [s for s in json.loads(raw) if s.get("text", "").strip()]
        return [{"speaker": s["speaker"] if s.get("speaker") in speakers else "narrator", "text": s["text"]} for s in segs] or [{"speaker": "narrator", "text": text}]
    except Exception as e:
        logger.error(f"cast segmentation failed: {e}")
        return [{"speaker": "narrator", "text": text}]


async def generate_image(prompt: str) -> bytes:
    """Generate a scene / portrait image (Gemini Nano Banana). Returns image bytes."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage

    chat = LlmChat(api_key=EMERGENT_LLM_KEY, session_id=f"img-{os.urandom(6).hex()}",
                   system_message="You are an illustrator. Always return exactly one image.")
    chat.with_model("gemini", "gemini-3.1-flash-image-preview").with_params(modalities=["image", "text"])
    _, images = await chat.send_message_multimodal_response(UserMessage(text=prompt))
    if not images:
        raise RuntimeError("No image generated")
    return base64.b64decode(images[0]["data"])


async def tts_speak(text: str, voice: str = "fable") -> str:
    """OpenAI TTS. Returns base64 mp3 for inline playback."""
    from emergentintegrations.llm.openai import OpenAITextToSpeech

    tts = OpenAITextToSpeech(api_key=EMERGENT_LLM_KEY)
    if voice not in TTS_VOICES:
        voice = "fable"
    audio_b64 = await tts.generate_speech_base64(text=text[:4000], model="tts-1", voice=voice)
    return audio_b64


# ISO 639-1 codes Whisper transcribes (the Voice Language select offers a subset of these).
STT_LANGUAGES = frozenset("af ar az be bg bs ca cs cy da de el en es et fa fi fr gl he hi hr hu hy id is it ja kk kn ko lt lv mi "
                          "mk mr ms ne nl no pl pt ro ru sk sl sr sv sw ta th tl tr uk ur vi zh".split())


async def stt_transcribe(audio_bytes: bytes, filename: str = "audio.webm", language: Optional[str] = None) -> str:
    """OpenAI Whisper transcription of a spoken action; a known language improves accuracy."""
    from emergentintegrations.llm.openai import OpenAISpeechToText

    stt = OpenAISpeechToText(api_key=EMERGENT_LLM_KEY)
    buf = io.BytesIO(audio_bytes)
    buf.name = filename
    extra = {"language": language} if language else {}
    resp = await stt.transcribe(file=buf, model="whisper-1", response_format="json", **extra)
    return resp.text if hasattr(resp, "text") else str(resp)
