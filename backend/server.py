import asyncio
import logging
import os
import re
import secrets
import uuid
from contextlib import suppress
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, field_validator
from pymongo import ASCENDING, DESCENDING, IndexModel
from starlette.middleware.cors import CORSMiddleware

from emailer import EMAIL_FROM_NAME, send_email
from email_preferences import append_unsubscribe_token, apply_unsubscribe, issue_unsubscribe_token, update_existing_opt_in
from security_helpers import hash_admin_token, safe_csv_cell, session_is_valid
from rate_limit import consume_rate_limit

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
SITE_URL = (os.environ.get("SITE_URL") or "").strip().rstrip("/")
ADMIN_SESSION_TTL_SECONDS = max(300, int(os.environ.get("ADMIN_SESSION_TTL_SECONDS", "3600")))


INDEXES: dict[str, list[IndexModel]] = {
    "waitlist": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("email", ASCENDING)], name="email", unique=True),
        IndexModel([("created_at", DESCENDING)], name="created_at_desc"),
    ],
    "press_contacts": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("email", ASCENDING)], name="email"),
        IndexModel([("created_at", DESCENDING)], name="created_at_desc"),
    ],
    "public_rate_limits": [
        IndexModel([("expires_at", ASCENDING)], name="expires_at_ttl", expireAfterSeconds=0),
    ],
    "admin_sessions": [
        IndexModel([("token_hash", ASCENDING)], name="token_hash_unique", unique=True),
        IndexModel([("expires_at", ASCENDING)], name="expires_at_ttl", expireAfterSeconds=0),
    ],
}


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:
                logging.getLogger(__name__).error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


app = FastAPI()
api_router = APIRouter(prefix="/api")
bearer = HTTPBearer()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ROLES = {"archivist", "catalyst", "weft-walker"}
ROLE_NAMES = {"archivist": "Archivist", "catalyst": "Catalyst", "weft-walker": "Weft-Walker"}


class WaitlistCreate(BaseModel):
    email: str
    role: str = "weft-walker"
    devlog_updates: bool = False

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("invalid email")
        return v

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: str) -> str:
        v = v.strip().lower()
        return v if v in ROLES else "weft-walker"


class WaitlistEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    role: str
    passcode: str = Field(default_factory=lambda: f"WVR-{uuid.uuid4().hex[:6].upper()}")
    email_sent: bool = False
    devlog_updates: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PressContact(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    outlet: str = Field(default="", max_length=160)
    email: str
    message: str = Field(min_length=1, max_length=5000)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("invalid email")
        return v

    @field_validator("message")
    @classmethod
    def valid_message(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("message required")
        return v


class AdminLogin(BaseModel):
    password: str


async def enforce_public_rate_limit(request: Request, scope: str, limit: int,
                                  window_seconds: int = 900) -> None:
    # Never trust arbitrary X-Forwarded-For input. Configure Uvicorn's
    # --proxy-headers/--forwarded-allow-ips only for known reverse proxies.
    identity = request.client.host if request.client else None
    if not identity:
        raise HTTPException(503, "Request identity is unavailable; try again later.")
    allowed, retry_after = await consume_rate_limit(
        db.public_rate_limits, identity, scope, limit, window_seconds,
    )
    if not allowed:
        raise HTTPException(429, "Too many requests. Please wait before trying again.",
                            headers={"Retry-After": str(retry_after)})


async def require_admin(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    now = datetime.now(timezone.utc)
    token_hash = hash_admin_token(cred.credentials)
    session = await db.admin_sessions.find_one({"token_hash": token_hash}, {"_id": 0, "expires_at": 1})
    expires_at = session.get("expires_at") if session else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not expires_at or not session_is_valid(expires_at.timestamp(), now.timestamp()):
        await db.admin_sessions.delete_one({"token_hash": token_hash})
        raise HTTPException(401, "Unauthorized")
    return cred.credentials


def welcome_email_html(email: str, role: str, passcode: str) -> str:
    e_email, e_role, e_pass, e_brand = escape(email), escape(ROLE_NAMES.get(role, role)), escape(passcode), escape(EMAIL_FROM_NAME)
    waitlist_link = f"{SITE_URL}/#waitlist" if SITE_URL else None
    cta = (f'<tr><td align="center" style="padding:8px 0 28px">'
           f'<a href="{waitlist_link}" style="display:inline-block;background:#F5C451;color:#06070B;'
           f'font-family:Arial,sans-serif;font-size:12px;letter-spacing:2px;text-transform:uppercase;'
           f'text-decoration:none;padding:14px 32px;border-radius:999px">Return to the Loom</a></td></tr>') if waitlist_link else ""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#06070B;padding:32px 16px">'
        '<tr><td align="center">'
        '<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="background:#0A0D14;border:1px solid #2a2416;border-radius:16px">'
        '<tr><td align="center" style="padding:40px 40px 8px">'
        f'<div style="font-family:Georgia,serif;font-size:13px;letter-spacing:5px;color:#F5C451">T!DEMarch STUDIOS</div>'
        f'<div style="font-family:Georgia,serif;font-size:28px;color:#F8FAFC;padding-top:18px">Your thread is woven in</div>'
        '</td></tr>'
        '<tr><td style="padding:16px 40px;font-family:Arial,sans-serif;font-size:14px;line-height:22px;color:#CBD5E1">'
        f'Weaver <strong style="color:#F8FAFC">{e_email}</strong>, the Loom has taken your thread. '
        f'You walk the path of the <strong style="color:#F5C451">{e_role}</strong> — when WorldLoom opens its gates, '
        'your name will already be written in the weave.'
        '</td></tr>'
        '<tr><td align="center" style="padding:8px 0 8px">'
        '<table role="presentation" cellpadding="0" cellspacing="0" style="border:1px solid #F5C451;border-radius:12px;background:#06070B">'
        f'<tr><td style="padding:18px 36px;font-family:Courier,monospace;font-size:16px;letter-spacing:4px;color:#F5C451">WEAVER PASS // {e_pass}</td></tr>'
        '</table></td></tr>'
        '<tr><td align="center" style="padding:10px 40px 4px;font-family:Arial,sans-serif;font-size:12px;color:#64748B">'
        'Keep this passcode close. It marks your place in the weave.</td></tr>'
        f'{cta}'
        '<tr><td style="padding:0 40px 32px;font-family:Arial,sans-serif;font-size:11px;line-height:18px;color:#475569">'
        f'Sent by {e_brand} — a software &amp; game studio weaving living worlds. '
        'WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine. '
        'We never ask for your password or card details by email.</td></tr>'
        '</table></td></tr></table>'
    )


DEVLOG_POSTS = [
    {
        "slug": "worldloom-4-0",
        "title": "WorldLoom 4.0: reasons, a clock and a place to type",
        "edition": "4.0",
        "date": "2026-12-15",
        "summary": "The world now tells you why things happened, keeps the time of day, and the Windows app has a screen where you type what you attempt. Our big test world still fails its health check, and we say where.",
        "status": "published",
    },
    {
        "slug": "worldloom-4-1",
        "title": "WorldLoom 4.1: plain words, a packed lunch and a save that travels",
        "edition": "4.1",
        "date": "2026-12-16",
        "summary": "The opening half hour went from 21 rough spots to none. Your founder can carry food, the household page shows what you hold, and a saved game can be packed up to move between devices.",
        "status": "published",
    },
    {
        "slug": "worldloom-4-1-1",
        "title": "WorldLoom 4.1.1: a new spelling and a careful first step with AI",
        "edition": "4.1.1",
        "date": "2026-12-17",
        "summary": "The studio's name is now written T!DEMarch. And the game can, when switched on, use an AI to help read what you type. It is off for now, and it never decides what happens.",
        "status": "published",
    },
]


@api_router.get("/")
async def root():
    return {"message": "T!DEMarch Studios API"}


@api_router.post("/waitlist", status_code=201)
async def join_waitlist(input: WaitlistCreate, request: Request):
    await enforce_public_rate_limit(request, "waitlist", limit=3)
    existing = await db.waitlist.find_one({"email": input.email}, {"_id": 1})
    if existing:
        # A checked box is an explicit opt-in, including for an existing waitlist member.
        # An unchecked box never silently changes an existing preference.
        await update_existing_opt_in(db.waitlist, input.email, input.devlog_updates)
        # Do not disclose whether an address is registered or return its passcode.
        return {"already_registered": True, "message": "If this address is already registered, use the Weaver Pass from your original confirmation. Contact the studio through the press page if you need help.",
                "count": await db.waitlist.count_documents({})}
    entry = WaitlistEntry(email=input.email, role=input.role, devlog_updates=input.devlog_updates)
    await db.waitlist.insert_one(entry.model_dump())
    email_sent = False
    try:
        await send_email(to=[entry.email], subject=f"Your Weaver Pass — {entry.passcode}",
                         html=welcome_email_html(entry.email, entry.role, entry.passcode),
                         idempotency_key=f"waitlist-welcome-{entry.id}")
        email_sent = True
        await db.waitlist.update_one({"id": entry.id}, {"$set": {"email_sent": True}})
    except HTTPException as exc:
        logging.getLogger(__name__).warning("welcome email not sent for %s: %s", entry.email, exc.detail)
    out = entry.model_dump()
    out["email_sent"] = email_sent
    return {"entry": out, "already_registered": False, "email_sent": email_sent,
            "count": await db.waitlist.count_documents({})}


@api_router.get("/devlog/feed.xml")
async def devlog_feed():
    if not SITE_URL.startswith("https://"):
        raise HTTPException(503, "The public SITE_URL is not configured")
    from datetime import datetime
    from email.utils import format_datetime
    from xml.sax.saxutils import escape
    from fastapi.responses import Response

    items = []
    for post in sorted(DEVLOG_POSTS, key=lambda item: item["date"], reverse=True):
        if post.get("status") != "published":
            continue
        published = datetime.fromisoformat(post["date"]).replace(tzinfo=timezone.utc)
        post_url = f"{SITE_URL}/devlog/{post['slug']}"
        items.append(
            "<item>"
            f"<title>{escape(post['title'])}</title>"
            f"<link>{escape(post_url)}</link>"
            f"<guid isPermaLink=\"true\">{escape(post_url)}</guid>"
            f"<pubDate>{format_datetime(published, usegmt=True)}</pubDate>"
            f"<description>{escape(post['summary'])}</description>"
            "</item>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<rss version="2.0"><channel>'
        f"<title>{escape(EMAIL_FROM_NAME)} — WorldLoom Devlog</title>"
        f"<link>{escape(SITE_URL)}</link>"
        "<description>Release notes and development updates from T!DEMarch Studios.</description>"
        "<language>en-ca</language>"
        + "".join(items)
        + "</channel></rss>"
    )
    return Response(content=xml, media_type="application/rss+xml",
                    headers={"Cache-Control": "public, max-age=900"})


@api_router.post("/devlog/unsubscribe")
async def unsubscribe_devlog(input: dict):
    token = str(input.get("token") or "").strip()
    if not token or len(token) > 200:
        raise HTTPException(400, "Invalid unsubscribe link")
    if not await apply_unsubscribe(db.waitlist, token):
        raise HTTPException(404, "This unsubscribe link is invalid or has already been used")
    return {"ok": True, "message": "You have been unsubscribed from devlog email updates."}


@api_router.get("/waitlist/count")
async def waitlist_count():
    return {"count": await db.waitlist.count_documents({})}


@api_router.post("/press/contact", status_code=201)
async def press_contact(input: PressContact, request: Request):
    await enforce_public_rate_limit(request, "press-contact", limit=5)
    doc = input.model_dump()
    doc["id"] = str(uuid.uuid4())
    doc["created_at"] = datetime.now(timezone.utc).isoformat()
    await db.press_contacts.insert_one(doc)
    return {"ok": True}


@api_router.post("/admin/login")
async def admin_login(input: AdminLogin, request: Request):
    await enforce_public_rate_limit(request, "admin-login", limit=5)
    if not ADMIN_PASSWORD or not secrets.compare_digest(input.password, ADMIN_PASSWORD):
        raise HTTPException(401, "Invalid password")
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires_at = now.timestamp() + ADMIN_SESSION_TTL_SECONDS
    await db.admin_sessions.insert_one({
        "token_hash": hash_admin_token(token),
        "created_at": now,
        "expires_at": datetime.fromtimestamp(expires_at, tz=timezone.utc),
    })
    return {"token": token, "expires_in": ADMIN_SESSION_TTL_SECONDS}


@api_router.post("/admin/logout", status_code=204)
async def admin_logout(token: str = Depends(require_admin)):
    await db.admin_sessions.delete_one({"token_hash": hash_admin_token(token)})
    return None


@api_router.get("/admin/signups")
async def admin_signups(token: str = Depends(require_admin)):
    docs = await db.waitlist.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    return {"signups": docs, "count": len(docs)}


@api_router.get("/admin/export")
async def admin_export(token: str = Depends(require_admin)):
    docs = await db.waitlist.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    import csv
    import io



    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["email", "role", "passcode", "welcome_email_sent", "devlog_updates", "created_at"])
    for d in docs:
        writer.writerow([safe_csv_cell(d.get("email")), safe_csv_cell(d.get("role")),
                         safe_csv_cell(d.get("passcode")), safe_csv_cell(d.get("email_sent", False)),
                         safe_csv_cell(d.get("devlog_updates", False)),
                         safe_csv_cell(d.get("created_at"))])
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(output.getvalue(), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=worldloom-waitlist.csv",
                                      "Cache-Control": "no-store"})


@api_router.get("/admin/press")
async def admin_press(token: str = Depends(require_admin)):
    docs = await db.press_contacts.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    return {"messages": docs, "count": len(docs)}


@api_router.post("/admin/devlog/sync", status_code=200)
async def admin_sync_devlog(token: str = Depends(require_admin)):
    for post in DEVLOG_POSTS:
        await db.devlog_posts.update_one(
            {"slug": post["slug"]},
            {"$set": post},
            upsert=True,
        )
    return {"synced": len(DEVLOG_POSTS)}


@api_router.post("/admin/devlog/send", status_code=202)
async def admin_send_devlog(token: str = Depends(require_admin)):
    posts = await db.devlog_posts.find({"status": "published"}, {"_id": 0}).sort("date", -1).to_list(50)
    if not posts:
        raise HTTPException(404, "No published posts")
    latest = posts[0]
    sent_marker = await db.devlog_sends.find_one({"slug": latest["slug"]}, {"_id": 0})
    if sent_marker:
        raise HTTPException(409, "Already sent for this post")
    subscribers = await db.waitlist.find({"email_sent": True, "devlog_updates": True}, {"_id": 0}).to_list(5000)
    if not subscribers:
        raise HTTPException(404, "No subscribers with confirmed email")
    subject = f"WorldLoom devlog: {latest['title']}"
    html_template = (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#06070B;padding:32px 16px">'
        '<tr><td align="center">'
        '<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="background:#0A0D14;border:1px solid #2a2416;border-radius:16px">'
        '<tr><td align="center" style="padding:40px 40px 8px">'
        f'<div style="font-family:Georgia,serif;font-size:13px;letter-spacing:5px;color:#F5C451">T!DEMarch STUDIOS</div>'
        f'<div style="font-family:Georgia,serif;font-size:28px;color:#F8FAFC;padding-top:18px">{escape(latest["title"])}</div>'
        '</td></tr>'
        '<tr><td style="padding:16px 40px;font-family:Arial,sans-serif;font-size:14px;line-height:22px;color:#CBD5E1">'
        f'{escape(latest["summary"])}'
        '</td></tr>'
        '<tr><td align="center" style="padding:8px 0 28px">'
        f'<a href="{SITE_URL}/devlog/{latest["slug"]}" style="display:inline-block;background:#F5C451;color:#06070B;'
        'font-family:Arial,sans-serif;font-size:12px;letter-spacing:2px;text-transform:uppercase;'
        'text-decoration:none;padding:14px 32px;border-radius:999px">Read the devlog</a></td></tr>'
        '<tr><td style="padding:0 40px 32px;font-family:Arial,sans-serif;font-size:11px;line-height:18px;color:#475569">'
        f'Sent by {escape(EMAIL_FROM_NAME)} — a software &amp; game studio weaving living worlds. '
        'WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine. '
        'We never ask for your password or card details by email.</td></tr>'
        '</table></td></tr></table>'
    )
    sent = 0
    for sub in subscribers:
        try:
            raw_token, token_hash = issue_unsubscribe_token()
            await db.waitlist.update_one(
                {"id": sub["id"]},
                append_unsubscribe_token(token_hash),
            )
            unsubscribe_url = f"{SITE_URL}/unsubscribe?token={raw_token}"
            html = html_template.replace(
                '</table></td></tr></table>',
                f'<tr><td style="padding:0 40px 24px;font-family:Arial,sans-serif;font-size:11px;color:#94A3B8">'
                f'<a href="{escape(unsubscribe_url, quote=True)}" style="color:#F5C451">Unsubscribe from devlog emails</a>'
                '</td></tr></table></td></tr></table>',
            )
            await send_email(to=[sub["email"]], subject=subject, html=html,
                             idempotency_key=f"devlog-{latest['slug']}-{sub['id']}")
            sent += 1
        except HTTPException:
            pass
    await db.devlog_sends.insert_one({"slug": latest["slug"], "sent_at": datetime.now(timezone.utc).isoformat(), "count": sent})
    return {"sent": sent, "slug": latest["slug"]}


app.include_router(api_router)

# Explicit origin allowlist only. Configure CORS_ORIGINS as comma-separated
# production frontend origins; wildcard origins are rejected when credentials are enabled.
_cors_origins = [origin.strip().rstrip("/") for origin in os.environ.get("CORS_ORIGINS", "").split(",") if origin.strip()]
if "*" in _cors_origins:
    raise RuntimeError("CORS_ORIGINS must list explicit origins; wildcard CORS is not permitted.")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_cors_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("startup")
async def start_index_build():
    app.state.index_task = asyncio.create_task(ensure_indexes())


@app.on_event("shutdown")
async def shutdown_db_client():
    app.state.index_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.index_task
    client.close()
