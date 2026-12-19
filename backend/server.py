import io
import os
import asyncio
import logging
from datetime import datetime, timezone
import re
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, UploadFile, File, Form, Depends
from fastapi.responses import Response as RawResponse, JSONResponse
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from db import db, client, now_iso, init_storage, get_object
from billing_rules import plan_active, plan_expiry
import auth
import ai_services as ai
import worldward
import payments
import commerce
import narration
import emails
import guide
import people
import engine_updates
from signtide import devices as signtide_devices, router as signtide_router, service as signtide_service, tokens as signtide_tokens
from seed_data import SCENARIOS, STORE_ITEMS, PAYMENT_PROVIDERS, CATALOGUE_V05, CATALOGUE_TO_SCENARIO, catalogue_theme

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("irgs.server")

app = FastAPI(title="WorldLoom", openapi_url="/api/openapi.json", docs_url="/api/docs", redoc_url=None)
api = APIRouter(prefix="/api")

SCENARIO_MAP = {s["id"]: s for s in SCENARIOS}
STORE_MAP = {i["id"]: i for i in STORE_ITEMS}


# ---------------------------------------------------------------- models
class RegisterIn(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class LoginIn(BaseModel):
    email: str
    password: str


class GoogleSessionIn(BaseModel):
    session_id: str


class ConceptVisibilityIn(BaseModel):
    show_to_players: bool


class TTSIn(BaseModel):
    text: str
    voice: Optional[str] = None  # ElevenLabs premium voice id only; OpenAI voices come from the cast
    speaker: Optional[str] = None  # the engine's speaker attribution; none means narration / engine result text
    engine: str = "openai"


class VoiceCastIn(BaseModel):
    elin: str
    oren: str
    narrator: str
    default: str
    force_tts_failure: bool = False


class CheckoutIn(BaseModel):
    item_id: str
    provider: str


# ---------------------------------------------------------------- helpers
def _set_cookie(response: Response, name: str, value: str):
    response.set_cookie(name, value, httponly=True, secure=True, samesite="lax",
                        max_age=7 * 24 * 3600, path="/")


async def _entitlements(user_id: str) -> List[dict]:
    docs = await db.entitlements.find({"user_id": user_id}, {"_id": 0}).to_list(500)
    now = datetime.now(timezone.utc)
    out = []
    for d in docs:
        end = plan_expiry(d)  # includes gift days banked after a paid Stripe period
        d["active"] = plan_active(d, now)
        d["effective_expires_at"] = end.isoformat() if end else None
        out.append(d)
    return out


async def _owns_scenario(user: dict, scenario: dict) -> bool:
    if not scenario.get("premium") or user.get("role") == "admin":
        return True
    ents = await _entitlements(user["user_id"])
    return any(e["active"] and e.get("scenario_id") == scenario["id"] for e in ents)


async def _has_premium_voice(user: dict) -> bool:
    if user.get("role") == "admin":
        return True
    ents = await _entitlements(user["user_id"])
    return any(e["active"] and e["item_id"] == "sub-elevenlabs-narration" for e in ents)


def _file_url(path: Optional[str]) -> Optional[str]:
    return f"/api/files/{path}" if path else None


def _to_jpeg(data: bytes) -> bytes:
    from PIL import Image
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((1280, 1280))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=84, optimize=True)
    return buf.getvalue()


# ---------------------------------------------------------------- auth
@api.get("/")
async def root():
    return {"app": "WorldLoom", "version": "3.3.E", "line": "Emergent continuation of Core 3.3 (website & app)", "engine_reference": "3.3.C (Codex engine line)", "status": "ok"}


@api.post("/auth/register")
async def register(body: RegisterIn, request: Request, response: Response):
    user, token = await auth.register_user(body.email, body.password, body.name)
    if token is None:  # SIGNTIDE_REQUIRE_VERIFIED: sign in after confirming the email
        return {"user": user, "token": None, "verification_required": True}
    auth.set_access_cookie(response, token)
    return {"user": user, "token": token, **await _start_signtide(request, response, user)}


@api.post("/auth/login")
async def login(body: LoginIn, request: Request, response: Response):
    user, token = await auth.login_user(body.email, body.password)
    auth.set_access_cookie(response, token)
    return {"user": user, "token": token, **await _start_signtide(request, response, user)}


async def _start_signtide(request: Request, response: Response, user: dict) -> dict:
    """Open a S!gnT!de refresh session. Browsers get an httpOnly cookie; apps get the token."""
    client = signtide_service.client_of(request.headers.get("X-SignTide-Client"))
    refresh = await signtide_tokens.create_session(db, user["user_id"], client,
                                                   request.headers.get("User-Agent", ""))
    if client in ("web", "studio"):
        signtide_router.set_refresh_cookie(response, refresh)
        return {}
    return {"refresh_token": refresh}


@api.post("/auth/google/session")
async def google_session(body: GoogleSessionIn, response: Response):
    user, token = await auth.process_google_session(body.session_id)
    _set_cookie(response, "session_token", token)
    return {"user": user, "token": token}


@api.get("/auth/me")
async def me(user: dict = Depends(auth.get_current_user)):
    return user


@api.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("session_token")
    if token:
        await db.user_sessions.update_one({"session_token": token}, {"$set": {"revoked_at": now_iso()}})  # soft delete
    await signtide_tokens.revoke(db, request.cookies.get(signtide_router.REFRESH_COOKIE, ""))
    response.delete_cookie(signtide_router.REFRESH_COOKIE, path="/api/signtide")
    response.delete_cookie("access_token", path="/", secure=True, samesite="lax")
    response.delete_cookie("session_token", path="/", secure=True, samesite="lax")
    return {"ok": True}


# ---------------------------------------------------------------- content
@api.get("/catalogue")
async def catalogue(user: dict = Depends(auth.get_current_user)):
    """Content Library v0.5 (IRGS-Catalog). Players see playable records only; admins also see unreleased concepts."""
    is_admin = user.get("role") == "admin"
    show = await _concepts_visible()
    wished = {w["concept_id"] async for w in db.wishlists.find({"user_id": user["user_id"], "removed_at": None}, {"_id": 0, "concept_id": 1})}
    counts = {}
    if is_admin:
        async for row in db.wishlists.aggregate([{"$match": {"removed_at": None}}, {"$group": {"_id": "$concept_id", "n": {"$sum": 1}}}]):
            counts[row["_id"]] = row["n"]
    out = []
    for r in CATALOGUE_V05["records"]:
        sid = CATALOGUE_TO_SCENARIO.get(r["catalogue_id"])
        if not sid and not is_admin and not show:
            continue
        p = r["public"]
        out.append({"id": r["catalogue_id"], "tier": r["tier"], "title": r["title"], "tagline": r.get("tagline"),
                    "genres": p.get("genres", []), "setting": p.get("setting_label"), "period": p.get("period_label"),
                    "synopsis": p.get("synopsis"), "status": r["catalogue_status"], "launch": r["placement"].get("release_wave"),
                    "playable": bool(sid), "scenario_id": sid, "theme": catalogue_theme(p.get("genres", []), p.get("setting_label") or ""),
                    "wishlisted": r["catalogue_id"] in wished, **({"wishlist_count": counts.get(r["catalogue_id"], 0)} if is_admin else {})})
    return {"version": CATALOGUE_V05["catalogue_version"], "counts": CATALOGUE_V05["counts"], "records": out,
            "concepts_visible": show}


async def _concepts_visible() -> bool:
    doc = await db.app_settings.find_one({"key": "concepts_visible"}, {"_id": 0})
    return bool(doc and doc.get("value"))


@api.put("/admin/catalogue/visibility")
async def set_concept_visibility(body: ConceptVisibilityIn, user: dict = Depends(auth.get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    await db.app_settings.update_one({"key": "concepts_visible"}, {"$set": {"value": body.show_to_players}}, upsert=True)
    return {"concepts_visible": body.show_to_players}


async def _wishable(concept_id: str, user: dict):
    rec = next((r for r in CATALOGUE_V05["records"] if r["catalogue_id"] == concept_id), None)
    if not rec:
        raise HTTPException(status_code=404, detail="Concept not found")
    if CATALOGUE_TO_SCENARIO.get(concept_id):
        raise HTTPException(status_code=400, detail="This campaign is already playable")
    if user.get("role") != "admin" and not await _concepts_visible():
        raise HTTPException(status_code=404, detail="Concept not found")


@api.post("/catalogue/{concept_id}/wishlist")
async def add_wishlist(concept_id: str, user: dict = Depends(auth.get_current_user)):
    await _wishable(concept_id, user)
    await db.wishlists.update_one({"user_id": user["user_id"], "concept_id": concept_id},
                                  {"$setOnInsert": {"created_at": now_iso()}, "$set": {"removed_at": None}}, upsert=True)
    return {"concept_id": concept_id, "wishlisted": True}


@api.delete("/catalogue/{concept_id}/wishlist")
async def remove_wishlist(concept_id: str, user: dict = Depends(auth.get_current_user)):
    await db.wishlists.update_one({"user_id": user["user_id"], "concept_id": concept_id}, {"$set": {"removed_at": now_iso()}})  # soft delete
    return {"concept_id": concept_id, "wishlisted": False}


@api.get("/ai/providers")
async def providers():
    return {"providers": ai.PROVIDERS, "default_provider": ai.DEFAULT_PROVIDER, "default_model": ai.DEFAULT_MODEL}


@api.get("/files/{path:path}")
async def serve_file(path: str):
    rec = await db.files.find_one({"path": path, "is_deleted": {"$ne": True}}, {"_id": 0})
    if not rec:
        raise HTTPException(status_code=404, detail="File not found")
    data, ctype = await asyncio.to_thread(get_object, path)
    return RawResponse(content=data, media_type=rec.get("content_type", ctype),
                       headers={"Cache-Control": "public, max-age=86400"})


@api.delete("/shares/{share_id}")
async def revoke_share(share_id: str, user: dict = Depends(auth.get_current_user)):
    res = await db.shares.update_one({"share_id": share_id, "user_id": user["user_id"]}, {"$set": {"active": False}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Share link not found")
    return {"ok": True}


# ---------------------------------------------------------------- voice
@api.get("/voice/options")
async def voice_options(user: dict = Depends(auth.get_current_user)):
    return {
        "openai": ai.TTS_VOICES,
        "elevenlabs": ai.ELEVEN_VOICES,
        "premium_active": await _has_premium_voice(user),
        "elevenlabs_configured": bool(os.environ.get("ELEVENLABS_API_KEY")),
    }


VOICE_CAST_KEY = "voice_cast"
DEFAULT_CAST = {"elin": "shimmer", "oren": "onyx", "narrator": "fable", "default": "alloy"}


async def _voice_settings() -> tuple:
    doc = await db.app_settings.find_one({"key": VOICE_CAST_KEY}, {"_id": 0}) or {}
    saved = doc.get("value") or {}
    cast = {k: saved[k] if saved.get(k) in ai.TTS_VOICES else v for k, v in DEFAULT_CAST.items()}
    return cast, bool(doc.get("force_tts_failure"))


def cast_role(speaker: Optional[str]) -> str:
    """Elin and Oren by their engine actor ids; any other attributed speaker is "default"; no speaker is the narrator."""
    if not speaker:
        return "narrator"
    return speaker if speaker in ("elin", "oren") else "default"


@api.get("/voice/cast")
async def get_voice_cast(user: dict = Depends(auth.get_current_user)):
    cast, forced = await _voice_settings()
    return {"cast": cast, "voices": ai.TTS_VOICES, **({"force_tts_failure": forced} if user.get("role") == "admin" else {})}


@api.put("/admin/voice/cast")
async def put_voice_cast(body: VoiceCastIn, user: dict = Depends(auth.get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")
    cast = body.model_dump(exclude={"force_tts_failure"})
    if any(v not in ai.TTS_VOICES for v in cast.values()):
        raise HTTPException(status_code=400, detail=f"Voices must be one of {', '.join(ai.TTS_VOICES)}")
    if len(set(cast.values())) != len(cast):
        raise HTTPException(status_code=400, detail="Give Elin, Oren, the narrator and everyone else four different voices")
    await db.app_settings.update_one({"key": VOICE_CAST_KEY}, {"$set": {"value": cast, "force_tts_failure": body.force_tts_failure,
                                                                        "updated_at": now_iso()}}, upsert=True)
    return {"cast": cast, "voices": ai.TTS_VOICES, "force_tts_failure": body.force_tts_failure}


@api.post("/voice/tts")
async def tts(body: TTSIn, user: dict = Depends(auth.get_current_user)):
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Nothing to read aloud")
    if body.engine not in ("openai", "elevenlabs"):
        raise HTTPException(status_code=400, detail="Unknown voice engine")
    cast, forced = await _voice_settings()
    role = cast_role(body.speaker)
    voice, mocked, downgraded = cast[role], False, False
    if body.engine == "elevenlabs" and not await _has_premium_voice(user):
        body.engine, downgraded = "openai", True
    if body.engine == "elevenlabs":
        el = next((v for v in ai.ELEVEN_VOICES if v["id"] == body.voice), ai.ELEVEN_VOICES[0])
        voice = el["fallback"]
        mocked = True
    try:
        if forced:
            raise RuntimeError("test hook: forced TTS failure")
        audio = await ai.tts_speak(body.text, voice)
    except Exception as e:
        logger.error(f"tts failed: {e}")
        raise HTTPException(status_code=503, detail="Voice is unavailable right now. The text is shown; play continues.")
    return {"audio_base64": audio, "format": "mp3", "engine": body.engine, "voice": voice, "role": role,
            "mocked": mocked, "downgraded": downgraded}


@api.post("/voice/stt")
async def stt(file: UploadFile = File(...), language: Optional[str] = Form(None), user: dict = Depends(auth.get_current_user)):
    if language and language not in ai.STT_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Speech recognition does not support the language code '{language[:10]}'. Use a supported code such as en or fr, or leave it empty to detect automatically.")
    data = await file.read(25 * 1024 * 1024 + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Empty recording")
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Recording too large (max 25MB)")
    try:
        text = await ai.stt_transcribe(data, file.filename or "audio.webm", language or None)
    except Exception as e:
        logger.error(f"stt failed: {e}")
        raise HTTPException(status_code=422, detail="Could not transcribe that recording, please try again")
    return {"text": text}


# ---------------------------------------------------------------- store (MOCKED checkout)
@api.get("/store/items")
async def store_items(user: dict = Depends(auth.get_current_user)):
    ents = await _entitlements(user["user_id"])
    owned = {e["item_id"] for e in ents if e["active"]}
    # Where Stripe is configured the simulated providers are not offered at all.
    return {"items": [{**i, "owned": i["id"] in owned} for i in STORE_ITEMS], "stripe_configured": payments.STRIPE_CONFIGURED,
            "providers": [] if payments.STRIPE_CONFIGURED else PAYMENT_PROVIDERS}


@api.post("/store/checkout")
async def checkout(user: dict = Depends(auth.get_current_user)):
    # The simulated checkout never writes a plan record: Stripe is its only writer.
    if payments.STRIPE_CONFIGURED:
        raise HTTPException(status_code=410, detail="The simulated checkout is retired while Stripe is configured. Please pay by card.")
    raise HTTPException(status_code=410, detail="PayPal, Paystack and Razorpay are coming soon.")


@api.get("/store/orders")
async def orders(user: dict = Depends(auth.get_current_user)):
    return await db.orders.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)


@api.get("/store/entitlements")
async def entitlements(user: dict = Depends(auth.get_current_user)):
    return await _entitlements(user["user_id"])


@api.post("/store/subscriptions/{item_id}/cancel")
async def cancel_subscription(item_id: str, user: dict = Depends(auth.get_current_user)):
    res = await db.entitlements.update_one({"user_id": user["user_id"], "item_id": item_id, "kind": "subscription"},
                                           {"$set": {"cancelled": True}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Subscription not found")
    return {"ok": True}


# ---------------------------------------------------------------- about and credits (public)
NOTICES = Path(__file__).resolve().parents[1] / "THIRD_PARTY_NOTICES.md"  # copied from WorldLoom main
WEB_FONTS = ["Fraunces", "Newsreader", "Instrument Sans", "IBM Plex Mono", "IM Fell English", "IM Fell English SC",
             "Uncial Antiqua", "Alegreya", "Cinzel", "Cormorant Garamond", "Marcellus", "Orbitron", "Exo 2",
             "Share Tech Mono", "Oswald", "Source Serif 4", "Shippori Mincho", "Bitter", "Lora"]  # index.html
EXTRA_SERVICES = ["Emergent object storage: portraits, paintings and animated clips you create"]


def _notices_section(text: str, heading: str) -> str:
    part = text.split(heading, 1)[1] if heading in text else ""
    return re.split(r"\n#{2,3} ", part, maxsplit=1)[0]


@api.get("/public/credits")
async def credits():
    text = NOTICES.read_text(encoding="utf-8")
    libs = [{"name": m[0], "version": m[1], "licence": m[2]} for m in
            re.findall(r"^\| ([^|]+?) \| ([0-9][^|]*?) \| ([^|]+?) \|$", _notices_section(text, "### Front-end libraries"), re.M)]
    services = [" ".join(s.split()).rstrip(";.") for s in
                re.findall(r"^- (.+?)(?=^- |^\n|\Z)", _notices_section(text, "### Server libraries and services"), re.M | re.S)]
    return {"libraries": libs, "services": services + EXTRA_SERVICES,
            "fonts": {"names": WEB_FONTS, "licence": "SIL Open Font License 1.1", "source": "Google Fonts"},
            "owner": "Ian Brent Cameron, trading as T!DEMarch Studios"}


# ---------------------------------------------------------------- app wiring
app.include_router(api)
app.include_router(worldward.router)
app.include_router(worldward.public)
app.include_router(payments.router)
app.include_router(commerce.router)
app.include_router(narration.router)
app.include_router(emails.router)
app.include_router(guide.router)
app.include_router(people.router)
app.include_router(engine_updates.router)
app.include_router(engine_updates.cron)
app.include_router(signtide_router.router)
app.include_router(signtide_devices.router)
_cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip() and o.strip() != "*"]
if _cors_origins:
    # the app is served same-origin; cross-origin access exists only for an explicit allowlist
    app.add_middleware(CORSMiddleware, allow_credentials=True, allow_origins=_cors_origins,
                       allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def csrf_origin_guard(request: Request, call_next):
    """Block cross-site state-changing requests that ride on the auth cookie (CSRF)."""
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.cookies and \
            not request.headers.get("authorization"):
        origin = request.headers.get("origin")
        if origin:
            host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
            if origin.split("://", 1)[-1] != host and origin not in _cors_origins:
                return JSONResponse(status_code=403, content={"detail": "Cross-site request blocked"})
    return await call_next(request)


async def _start_engine():
    """Start the running engine and only CHECK main (REQ-160); an admin's "Update now" installs a new engine."""
    await worldward.ensure_host()
    await engine_updates.run_check("startup")


@app.on_event("startup")
async def startup():
    await auth.seed_admin()
    await db.users.create_index("email", unique=True)
    await db.users.create_index("username", unique=True, sparse=True)
    await db.login_attempts.create_index("identifier")
    await db.ww_campaigns.create_index("campaign_id", unique=True)
    await db.ww_results.create_index([("campaign_id", 1), ("request_id", 1)], unique=True)
    asyncio.create_task(_start_engine())
    await db.shares.create_index("share_id", unique=True)
    await db.payment_transactions.create_index("session_id", unique=True)
    await db.play_minutes.create_index([("user_id", 1), ("minute", 1)], unique=True)
    await db.gifts.create_index("gift_code", unique=True)
    await payments.reconcile_partial_refunds()
    await payments.migrate_gift_days()
    await db.wishlists.create_index([("user_id", 1), ("concept_id", 1)], unique=True)
    try:
        await asyncio.to_thread(init_storage)
    except Exception as e:
        logger.error(f"object storage init failed: {e}")


@app.on_event("shutdown")
async def shutdown():
    client.close()
