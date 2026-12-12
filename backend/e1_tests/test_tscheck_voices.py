import httpx
from conftest import API, T, new_user

BODY = {"elin": "shimmer", "oren": "onyx", "narrator": "fable", "default": "alloy"}


def test_voices_per_speaker():
    h, _ = new_user("voices")
    for sp, voice in (("elin", "shimmer"), ("oren", "onyx"), (None, "fable")):
        r = httpx.post(f"{API}/voice/tts", headers=h, timeout=T, json={"text": "tscheck line.", "engine": "openai", "speaker": sp})
        assert r.status_code == 200, r.text
        assert r.json()["voice"] == voice and r.json()["audio_base64"]


def test_forced_failure_hook(admin):
    h, _ = new_user("voicefail")
    cur = httpx.get(f"{API}/voice/cast", headers=admin, timeout=T).json()["cast"]
    assert httpx.put(f"{API}/admin/voice/cast", headers=admin, json={**cur, "force_tts_failure": True}, timeout=T).status_code == 200
    try:
        r = httpx.post(f"{API}/voice/tts", headers=h, json={"text": "tscheck", "speaker": "elin"}, timeout=T)
        assert r.status_code == 503 and "play continues" in r.json()["detail"]
    finally:
        httpx.put(f"{API}/admin/voice/cast", headers=admin, json={**cur, "force_tts_failure": False}, timeout=T)
