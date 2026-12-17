"""S!gnT!de: the one T!DEMarch account for the web app, the phone app, the studio site and the Windows app.

Batch 3, part B (ONE_SIGN_IN_PLAN.md). Everything here is about accounts; the engine never sees any of it.
- B1: sessions per device, sign out everywhere, forgot password, confirm email, delete my account, download my data.
- B3: the studio site signs in through this server (a short one-time code, exchanged server to server).
- B4: "Link this computer" for the Windows app (device code flow; one scrambled key per computer).
Secrets (client secrets) come only from the environment.
"""
import hashlib
import json
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel

import auth
import emails
from db import db, new_id, now_iso

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")

NAME = "S!gnT!de"
RESET_TTL = timedelta(hours=1)
CONFIRM_TTL = timedelta(days=2)
CODE_TTL = timedelta(minutes=2)          # studio-site sign-in code
LINK_TTL = timedelta(minutes=10)         # Windows "Link this computer" code
LINK_INTERVAL = 5
USER_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no look-alikes (0/O, 1/I/L)


def _hash(v: str) -> str:
    return hashlib.sha256(v.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def account_origin(request: Request) -> str:
    """Where links in emails point: the account site (setting), else the host that served this request."""
    return (os.environ.get("ACCOUNT_SITE_URL") or "").rstrip("/") or emails._origin(request)


def _device_label(request: Request) -> str:
    ua = request.headers.get("user-agent", "")
    if "Expo" in ua or "okhttp" in ua or "CFNetwork" in ua:
        kind = "Phone app"
    elif "Windows" in ua:
        kind = "Browser on Windows"
    elif "iPhone" in ua or "Android" in ua:
        kind = "Phone browser"
    elif "Macintosh" in ua:
        kind = "Browser on Mac"
    else:
        kind = "Browser"
    return kind


async def issue_token(user: dict, request: Request, via: str) -> str:
    """One signed-in device = one session row; the token carries its id so it can be ended at once."""
    sid = new_id("sess")
    await db.auth_sessions.insert_one({"sid": sid, "user_id": user["user_id"], "via": via, "label": _device_label(request),
                                       "created_at": now_iso(), "last_seen": now_iso(), "revoked_at": None})
    return auth.create_access_token(user["user_id"], user.get("email") or "", sid=sid)


def _letter(name: str, paragraphs: list, button: tuple) -> str:
    return emails._letter(name, paragraphs, f"This is a {NAME} account email from T!DEMarch Studios.", button=button)


async def _send(to: str, subject: str, html: str, kind: str) -> bool:
    try:
        return bool(await emails.send_email(to=to, subject=subject, html=html, kind=kind, keep_html=False))
    except Exception as e:  # an email never breaks the action that asked for it
        logger.error(f"{kind} email failed: {e}")
        return False


# ---------------------------------------------------------------- B1: confirm email
async def send_confirmation(user: dict, request: Request) -> bool:
    token = secrets.token_urlsafe(32)
    await db.email_tokens.update_many({"user_id": user["user_id"], "kind": "confirm", "used_at": None}, {"$set": {"used_at": now_iso(), "superseded": True}})
    await db.email_tokens.insert_one({"hash": _hash(token), "kind": "confirm", "user_id": user["user_id"], "email": user["email"],
                                      "expires_at": (_now() + CONFIRM_TTL).isoformat(), "used_at": None, "created_at": now_iso()})
    link = f"{account_origin(request)}/confirm-email#{token}"
    html = _letter(user.get("name") or "", [f"Please confirm that this is your email address for your {NAME} account.",
                                            "Until it is confirmed, nothing (such as a Kickstarter pledge or a waitlist place) is joined to your account.",
                                            "If you did not create an account, ignore this email."], ("Confirm my email", link))
    return await _send(user["email"], f"Confirm your email for {NAME}", html, "confirm_email")


class TokenIn(BaseModel):
    token: str


@router.post("/auth/email/confirm")
async def confirm_email(body: TokenIn):
    t = await db.email_tokens.find_one({"hash": _hash(body.token), "kind": "confirm"}, {"_id": 0})
    if not t or t.get("used_at") or t["expires_at"] < _now().isoformat():
        raise HTTPException(status_code=400, detail="This confirmation link is no longer valid. Ask for a new one from your account page.")
    user = await db.users.find_one({"user_id": t["user_id"]}, {"_id": 0})
    if not user or (user.get("email") or "").lower() != t["email"]:
        raise HTTPException(status_code=400, detail="This confirmation link is no longer valid. Ask for a new one from your account page.")
    await db.email_tokens.update_one({"hash": t["hash"]}, {"$set": {"used_at": now_iso()}})
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"email_verified": True, "email_verified_at": now_iso()}})
    return {"ok": True, "email": user["email"]}


@router.post("/auth/email/resend-confirmation")
async def resend_confirmation(request: Request, user: dict = Depends(auth.get_current_user)):
    if user.get("email_verified"):
        return {"ok": True, "already": True}
    recent = await db.email_tokens.count_documents({"user_id": user["user_id"], "kind": "confirm",
                                                    "created_at": {"$gt": (_now() - timedelta(hours=1)).isoformat()}})
    if recent >= 3:
        raise HTTPException(status_code=429, detail="We have sent several links in the last hour. Check your inbox, or try again later.")
    return {"ok": True, "sent": await send_confirmation(user, request)}


# ---------------------------------------------------------------- B1: forgot password
class ForgotIn(BaseModel):
    email: str


class ResetIn(BaseModel):
    token: str
    password: str


FORGOT_REPLY = {"ok": True, "message": "If that email has an account, we have sent a link to choose a new password."}


@router.post("/auth/password/forgot")
async def forgot_password(body: ForgotIn, request: Request):
    email = (body.email or "").strip().lower()
    key = f"forgot:{_hash(email)}"
    rl = await db.rate_limits.find_one({"key": key}) or {}
    if rl.get("count", 0) >= 3 and rl.get("since", "") > (_now() - timedelta(hours=1)).isoformat():
        return FORGOT_REPLY  # same answer; nothing more is sent this hour
    await db.rate_limits.update_one({"key": key}, {"$set": _next_window(rl)}, upsert=True)
    user = await db.users.find_one({"email": email}, {"_id": 0})
    if user and user.get("auth", "password") == "password":
        token = secrets.token_urlsafe(32)
        await db.email_tokens.insert_one({"hash": _hash(token), "kind": "reset", "user_id": user["user_id"], "email": email,
                                          "expires_at": (_now() + RESET_TTL).isoformat(), "used_at": None, "created_at": now_iso()})
        link = f"{account_origin(request)}/reset-password#{token}"
        html = _letter(user.get("name") or "", ["Someone asked to choose a new password for your account. If it was you, use the button within one hour.",
                                                "If it was not you, ignore this email: your password stays as it is."], ("Choose a new password", link))
        await _send(email, f"Choose a new {NAME} password", html, "password_reset")
    elif user:  # a Google account: say how to sign in instead of sending a reset link
        html = _letter(user.get("name") or "", ["Someone asked to reset the password for your account. Your account signs in with Google, so there is no password to reset.",
                                                "Use “Continue with Google” on the sign-in page."], ("Go to sign in", f"{account_origin(request)}/login"))
        await _send(email, f"Signing in to {NAME}", html, "password_reset_google")
    return FORGOT_REPLY


def _next_window(rl: dict) -> dict:
    hour_ago = (_now() - timedelta(hours=1)).isoformat()
    if rl.get("since", "") > hour_ago:
        return {"since": rl["since"], "count": rl.get("count", 0) + 1}
    return {"since": now_iso(), "count": 1}


@router.post("/auth/password/reset")
async def reset_password(body: ResetIn):
    t = await db.email_tokens.find_one({"hash": _hash(body.token), "kind": "reset"}, {"_id": 0})
    if not t or t.get("used_at") or t["expires_at"] < _now().isoformat():
        raise HTTPException(status_code=400, detail="This link is no longer valid. Ask for a new one from the sign-in page.")
    if len(body.password) < auth.MIN_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"Password must be at least {auth.MIN_PASSWORD_LENGTH} characters")
    await db.email_tokens.update_one({"hash": t["hash"]}, {"$set": {"used_at": now_iso()}})
    # The link proved the email, so it is confirmed too; every other device is signed out.
    await db.users.update_one({"user_id": t["user_id"]}, {"$set": {"password_hash": auth.hash_password(body.password), "email_verified": True}})
    await _sign_out_everywhere(t["user_id"])
    await db.login_attempts.update_one({"identifier": t["email"]}, {"$set": {"count": 0, "locked_until": None}})
    return {"ok": True}


# ---------------------------------------------------------------- B1: devices, sign out everywhere
async def _sign_out_everywhere(user_id: str):
    now = _now().replace(microsecond=0).isoformat()
    await db.users.update_one({"user_id": user_id}, {"$set": {"tokens_valid_after": now}})
    await db.auth_sessions.update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now}})
    await db.user_sessions.update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now}})


def _current_sid(request: Request) -> Optional[str]:
    import jwt
    token = request.cookies.get("access_token") or (request.headers.get("Authorization", "")[7:] if request.headers.get("Authorization", "").startswith("Bearer ") else "")
    try:
        return jwt.decode(token, auth.get_jwt_secret(), algorithms=[auth.JWT_ALGORITHM]).get("sid")
    except Exception:
        return None


@router.get("/auth/sessions")
async def list_sessions(request: Request, user: dict = Depends(auth.get_current_user)):
    me_sid = _current_sid(request)
    rows = await db.auth_sessions.find({"user_id": user["user_id"], "revoked_at": None}, {"_id": 0}).sort("last_seen", -1).to_list(100)
    google = await db.user_sessions.find({"user_id": user["user_id"], "revoked_at": None,
                                          "expires_at": {"$gt": _now().isoformat()}}, {"_id": 0, "session_token": 0}).to_list(50)
    out = [{"id": r["sid"], "label": r.get("label") or "Browser", "via": r.get("via"), "created_at": r["created_at"],
            "last_seen": r.get("last_seen"), "current": r["sid"] == me_sid} for r in rows]
    out += [{"id": f"g:{g.get('session_id') or g.get('created_at')}", "label": "Google sign-in", "via": "google",
             "created_at": g.get("created_at"), "last_seen": g.get("created_at"), "current": False} for g in google]
    return {"sessions": out}


@router.delete("/auth/sessions/{sid}")
async def end_session(sid: str, user: dict = Depends(auth.get_current_user)):
    res = await db.auth_sessions.update_one({"sid": sid, "user_id": user["user_id"], "revoked_at": None}, {"$set": {"revoked_at": now_iso()}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="That device is not signed in")
    return {"ok": True}


@router.post("/auth/sessions/revoke-all")
async def sign_out_everywhere(user: dict = Depends(auth.get_current_user)):
    await _sign_out_everywhere(user["user_id"])
    return {"ok": True}


# ---------------------------------------------------------------- B1: download my data, delete my account
USER_COLLECTIONS = ["ww_campaigns", "ww_results", "shares", "orders", "entitlements", "gifts", "payment_transactions",
                    "story_follows", "voice_casts", "email_prefs", "wishlist", "guide_state"]
SECRET_FIELDS = {"password_hash", "tokens_valid_after", "session_token", "code_hash", "hash", "device_token_hash"}


def _clean(d):
    if isinstance(d, dict):
        return {k: _clean(v) for k, v in d.items() if k not in SECRET_FIELDS and k != "_id"}
    if isinstance(d, list):
        return [_clean(x) for x in d]
    return d


@router.get("/account/export")
async def export_my_data(user: dict = Depends(auth.get_current_user)):
    uid = user["user_id"]
    names = set(await db.list_collection_names())
    data = {"account": _clean(await db.users.find_one({"user_id": uid}, {"_id": 0})), "exported_at": now_iso(),
            "note": "Your WorldLoom data from T!DEMarch Studios. Game saves are included as their engine records."}
    for c in USER_COLLECTIONS + ["pledges", "devices", "auth_sessions"]:
        if c in names:
            field = "claimed_by" if c == "pledges" else "user_id"
            data[c] = _clean(await db[c].find({field: uid}, {"_id": 0}).to_list(5000))
    body = json.dumps(data, indent=2, default=str)
    return Response(body, media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="worldloom-my-data-{now_iso()[:10]}.json"'})


class DeleteIn(BaseModel):
    password: Optional[str] = None
    confirm: str


@router.post("/account/delete")
async def delete_my_account(body: DeleteIn, user: dict = Depends(auth.get_current_user)):
    if body.confirm.strip().upper() != "DELETE":
        raise HTTPException(status_code=400, detail="Type DELETE to confirm")
    full = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0})
    if full.get("role") == "admin":
        raise HTTPException(status_code=400, detail="An admin account cannot be deleted here")
    if full.get("auth", "password") == "password" and not auth.verify_password(body.password or "", full.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="That password is not right")
    uid = user["user_id"]
    # Pledges go back to unclaimed under the original pledge email, so the backer can claim them again.
    import backers
    await backers.release_pledges(uid, reason="account deleted")
    await db.ww_campaigns.update_many({"user_id": uid}, {"$set": {"status": "deleted", "updated_at": now_iso()}})
    await db.shares.update_many({"user_id": uid}, {"$set": {"active": False}})
    await db.devices.update_many({"user_id": uid}, {"$set": {"revoked_at": now_iso()}})
    await _sign_out_everywhere(uid)
    # Payment and tax records are kept (required by law) but no longer point at a person.
    for c in ("orders", "payment_transactions", "gifts"):
        await db[c].update_many({"user_id": uid}, {"$set": {"user_id": f"deleted:{_hash(uid)[:12]}", "email": None}})
    await db.users.delete_one({"user_id": uid})
    await db.account_events.insert_one({"kind": "account_deleted", "user_ref": _hash(uid)[:12], "at": now_iso()})
    return {"ok": True}


# ---------------------------------------------------------------- B3: the studio site signs in here
def _clients() -> dict:
    """Sites that may sign in with S!gnT!de. Secrets and allowed return addresses come from the environment only."""
    out = {}
    secret = os.environ.get("SIGNTIDE_STUDIO_SECRET")
    if secret:
        origins = [o.strip().rstrip("/") for o in (os.environ.get("SIGNTIDE_STUDIO_ORIGINS") or "").split(",") if o.strip()]
        out["studio"] = {"secret": secret, "origins": origins, "name": "T!DEMarch Studios"}
    return out


class AuthorizeIn(BaseModel):
    client_id: str
    return_to: str


@router.get("/signtide/clients/{client_id}")
async def client_info(client_id: str):
    c = _clients().get(client_id)
    if not c:
        raise HTTPException(status_code=404, detail="Unknown site")
    return {"client_id": client_id, "name": c["name"]}


@router.post("/signtide/authorize")
async def authorize(body: AuthorizeIn, user: dict = Depends(auth.get_current_user)):
    c = _clients().get(body.client_id)
    if not c:
        raise HTTPException(status_code=404, detail="Unknown site")
    u = urlparse(body.return_to)
    if f"{u.scheme}://{u.netloc}" not in c["origins"] or u.scheme != "https" and not u.netloc.startswith("localhost"):
        raise HTTPException(status_code=400, detail="That return address is not allowed for this site")
    code = secrets.token_urlsafe(24)
    await db.signtide_codes.insert_one({"hash": _hash(code), "client_id": body.client_id, "user_id": user["user_id"],
                                        "expires_at": (_now() + CODE_TTL).isoformat(), "used_at": None})
    return {"redirect": f"{body.return_to}#signtide_code={code}"}


class ExchangeIn(BaseModel):
    client_id: str
    client_secret: str
    code: str


def _client_auth(client_id: str, secret: str) -> dict:
    c = _clients().get(client_id)
    if not c or not secrets.compare_digest(secret, c["secret"]):
        raise HTTPException(status_code=401, detail="Unknown site")
    return c


@router.post("/signtide/token")
async def exchange(body: ExchangeIn):
    _client_auth(body.client_id, body.client_secret)
    t = await db.signtide_codes.find_one_and_update({"hash": _hash(body.code), "client_id": body.client_id, "used_at": None},
                                                    {"$set": {"used_at": now_iso()}})
    if not t or t["expires_at"] < _now().isoformat():
        raise HTTPException(status_code=400, detail="This sign-in has expired. Try again.")
    user = await db.users.find_one({"user_id": t["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=400, detail="This sign-in has expired. Try again.")
    return {"user": auth._public_user(user)}


class UserCheckIn(BaseModel):
    client_id: str
    client_secret: str
    user_id: str


@router.post("/signtide/user")
async def check_user(body: UserCheckIn):
    """The studio site re-checks a signed-in visitor (role, confirmed email, deleted account)."""
    _client_auth(body.client_id, body.client_secret)
    user = await db.users.find_one({"user_id": body.user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="No such account")
    return {"user": auth._public_user(user)}


class WaitlistLinkIn(BaseModel):
    client_id: str
    client_secret: str
    user_id: str
    weaver_pass: str
    role: Optional[str] = None
    joined_at: Optional[str] = None


@router.post("/signtide/waitlist")
async def link_waitlist(body: WaitlistLinkIn):
    """The studio site tells the account that its waitlist place (same confirmed email) belongs to it."""
    _client_auth(body.client_id, body.client_secret)
    user = await db.users.find_one({"user_id": body.user_id}, {"_id": 0})
    if not user or not auth._public_user(user)["email_verified"]:
        raise HTTPException(status_code=400, detail="Confirm the account email first")
    await db.users.update_one({"user_id": body.user_id}, {"$set": {"waitlist": {"weaver_pass": body.weaver_pass, "role": body.role,
                                                                                 "joined_at": body.joined_at, "linked_at": now_iso()}}})
    return {"ok": True}


@router.get("/account/profile")
async def profile(user: dict = Depends(auth.get_current_user)):
    full = await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0})
    return {**user, "created_at": full.get("created_at"), "waitlist": full.get("waitlist"), "min_password_length": auth.MIN_PASSWORD_LENGTH,
            "sign_in_name": NAME}


# ---------------------------------------------------------------- B4: "Link this computer"
class LinkStartIn(BaseModel):
    device_name: str
    app_edition: Optional[str] = None


def _user_code() -> str:
    c = "".join(secrets.choice(USER_CODE_ALPHABET) for _ in range(8))
    return f"{c[:4]}-{c[4:]}"


@router.post("/devices/link/start")
async def link_start(body: LinkStartIn, request: Request):
    device_code = secrets.token_urlsafe(32)
    user_code = _user_code()
    await db.device_links.insert_one({"device_hash": _hash(device_code), "user_code": user_code.replace("-", ""),
                                      "device_name": body.device_name[:60], "app_edition": (body.app_edition or "")[:30],
                                      "state": "pending", "attempts": 0, "expires_at": (_now() + LINK_TTL).isoformat(), "created_at": now_iso()})
    return {"device_code": device_code, "user_code": user_code, "verify_url": f"{account_origin(request)}/link?code={user_code}",
            "expires_in": int(LINK_TTL.total_seconds()), "interval": LINK_INTERVAL}


class UserCodeIn(BaseModel):
    user_code: str


async def _pending_link(code: str, user: dict) -> dict:
    lock = await db.rate_limits.find_one({"key": f"link:{user['user_id']}"}) or {}
    if lock.get("count", 0) >= 5 and lock.get("since", "") > (_now() - timedelta(minutes=15)).isoformat():
        raise HTTPException(status_code=429, detail="Too many tries. Wait 15 minutes and try again.")
    clean = code.upper().replace("-", "").replace(" ", "")
    link = await db.device_links.find_one({"user_code": clean, "state": "pending"}, {"_id": 0})
    if not link or link["expires_at"] < _now().isoformat():
        await db.rate_limits.update_one({"key": f"link:{user['user_id']}"}, {"$set": _next_window(lock) if lock.get("since", "") > (_now() - timedelta(minutes=15)).isoformat() else {"since": now_iso(), "count": 1}}, upsert=True)
        raise HTTPException(status_code=404, detail="That code is not waiting to be linked. Check the code on your computer, or start again there.")
    return link


@router.post("/devices/link/lookup")
async def link_lookup(body: UserCodeIn, user: dict = Depends(auth.get_current_user)):
    link = await _pending_link(body.user_code, user)
    return {"device_name": link["device_name"], "app_edition": link["app_edition"], "expires_at": link["expires_at"]}


class LinkDecideIn(BaseModel):
    user_code: str
    approve: bool


@router.post("/devices/link/decide")
async def link_decide(body: LinkDecideIn, user: dict = Depends(auth.get_current_user)):
    link = await _pending_link(body.user_code, user)
    await db.device_links.update_one({"user_code": link["user_code"], "state": "pending"},
                                     {"$set": {"state": "approved" if body.approve else "refused", "user_id": user["user_id"], "decided_at": now_iso()}})
    return {"ok": True, "state": "approved" if body.approve else "refused"}


class PollIn(BaseModel):
    device_code: str


@router.post("/devices/link/poll")
async def link_poll(body: PollIn):
    link = await db.device_links.find_one({"device_hash": _hash(body.device_code)}, {"_id": 0})
    if not link or link["state"] == "used":
        return {"status": "expired"}
    if link["state"] == "pending":
        return {"status": "expired" if link["expires_at"] < _now().isoformat() else "pending"}
    if link["state"] == "refused":
        return {"status": "refused"}
    # Approved: hand over the computer's own key, once.
    res = await db.device_links.update_one({"device_hash": link["device_hash"], "state": "approved"}, {"$set": {"state": "used"}})
    if not res.modified_count:
        return {"status": "expired"}
    token = secrets.token_urlsafe(40)
    device_id = new_id("dev")
    await db.devices.insert_one({"device_id": device_id, "user_id": link["user_id"], "name": link["device_name"], "app_edition": link["app_edition"],
                                 "device_token_hash": _hash(token), "linked_at": now_iso(), "last_seen": now_iso(), "revoked_at": None})
    user = await db.users.find_one({"user_id": link["user_id"]}, {"_id": 0})
    return {"status": "approved", "device_token": token, "device_id": device_id, "account": {"user_id": user["user_id"], "name": user.get("name")}}


@router.get("/devices/me")
async def device_me(request: Request):
    h = request.headers.get("Authorization", "")
    d = await db.devices.find_one({"device_token_hash": _hash(h[7:])}, {"_id": 0}) if h.startswith("Bearer ") else None
    if not d or d.get("revoked_at") or not await db.users.find_one({"user_id": d["user_id"]}, {"_id": 1}):
        raise HTTPException(status_code=401, detail="This computer is not linked. Link it again from the app.")
    await db.devices.update_one({"device_id": d["device_id"]}, {"$set": {"last_seen": now_iso()}})
    return {"linked": True, "device_id": d["device_id"], "name": d["name"]}


@router.get("/devices")
async def my_devices(user: dict = Depends(auth.get_current_user)):
    rows = await db.devices.find({"user_id": user["user_id"], "revoked_at": None}, {"_id": 0, "device_token_hash": 0}).sort("linked_at", -1).to_list(50)
    return {"devices": rows}


@router.delete("/devices/{device_id}")
async def unlink_device(device_id: str, user: dict = Depends(auth.get_current_user)):
    res = await db.devices.update_one({"device_id": device_id, "user_id": user["user_id"], "revoked_at": None}, {"$set": {"revoked_at": now_iso()}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="That computer is not linked")
    return {"ok": True}


async def ensure_indexes():
    await db.auth_sessions.create_index("sid", unique=True)
    await db.email_tokens.create_index("hash", unique=True)
    await db.signtide_codes.create_index("hash", unique=True)
    await db.devices.create_index("device_token_hash")
    await db.device_links.create_index("device_hash")
    await db.rate_limits.create_index("key", unique=True)
