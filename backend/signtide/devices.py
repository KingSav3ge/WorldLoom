"""'Link this computer': the account server's side of the Windows app's device link.

The calls and limits are the ones the local app was built against
(WorldWard/device_link.py and handoffs/emergent/batch-4/EMERGENT_NOTE_LINK_THIS_COMPUTER.md
on main). A device token only answers "is this computer still linked?"; it is never
a sign-in and opens no account data. Only SHA-256 digests of codes and tokens are stored.
"""
import secrets
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from . import service, tokens

router = APIRouter(prefix="/api/devices", tags=["signtide"])

LINK_TTL = timedelta(minutes=10)
POLL_INTERVAL = 5
USER_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I
WRONG_CODE_LIMIT = 10  # wrong codes one account may try per LINK_TTL
START_LIMIT = 10  # links one network address may start per LINK_TTL


def normalise_code(value: str) -> str:
    text = "".join(c for c in (value or "").upper() if c.isalnum())
    return f"{text[:4]}-{text[4:]}" if len(text) == 8 else ""


def _account(user: dict) -> dict:
    name = user.get("name") or (user.get("email") or "").split("@")[0] or "Player"
    return {"user_id": user["user_id"], "name": name}


# ---------------------------------------------------------------- the app's calls
async def start_allowed(db, address: str) -> bool:
    """Count one start for this network address; False once it is over START_LIMIT for the window.
    Only a digest of the address is kept."""
    window = int(LINK_TTL.total_seconds())
    bucket = int(tokens._now().timestamp()) // window
    row = await db.signtide_rate.find_one_and_update(
        {"key": tokens.digest(f"link-start|{address}|{bucket}")},
        {"$inc": {"count": 1}, "$setOnInsert": {"bucket": bucket}}, upsert=True, return_document=True)
    return row["count"] <= START_LIMIT


async def start_link(db, device_name: str, app_edition: str):
    """Return the reply for the app, or None when the public address is not configured."""
    base = service.public_url()
    if not base:
        return None
    device_code = secrets.token_urlsafe(32)
    user_code = "".join(secrets.choice(USER_CODE_ALPHABET) for _ in range(8))
    user_code = f"{user_code[:4]}-{user_code[4:]}"
    now = tokens._now()
    name = "".join(c for c in str(device_name or "") if c.isprintable()).strip()[:64] or "A computer"
    await db.signtide_device_links.insert_one({
        "device_code_hash": tokens.digest(device_code), "user_code": user_code,
        "device_name": name, "app_edition": str(app_edition or "")[:32],
        "status": "pending", "user_id": None, "created_at": now.isoformat(),
        "expires_at": (now + LINK_TTL).isoformat(),
    })
    return {"device_code": device_code, "user_code": user_code,
            "verify_url": f"{base}/link?code={user_code}",
            "expires_in": int(LINK_TTL.total_seconds()), "interval": POLL_INTERVAL}


async def poll_link(db, device_code: str) -> dict:
    """pending / refused / expired, or the device token exactly once after approval."""
    row = await db.signtide_device_links.find_one({"device_code_hash": tokens.digest(device_code or "")})
    if not row or row["status"] == "consumed" or tokens._aware(row["expires_at"]) <= tokens._now():
        return {"status": "expired"}
    if row["status"] in ("pending", "refused"):
        return {"status": row["status"]}
    claimed = await db.signtide_device_links.update_one(
        {"device_code_hash": row["device_code_hash"], "status": "approved"}, {"$set": {"status": "consumed"}})
    user = await db.users.find_one({"user_id": row["user_id"]}, {"_id": 0})
    if claimed.modified_count != 1 or not user:
        return {"status": "expired"}
    device_token = secrets.token_urlsafe(48)
    now = tokens._now().isoformat()
    await db.signtide_devices.insert_one({
        "device_id": "device_" + secrets.token_hex(8), "user_id": user["user_id"],
        "name": row["device_name"], "app_edition": row["app_edition"],
        "token_hash": tokens.digest(device_token), "linked_at": now, "last_seen_at": now, "revoked_at": None,
    })
    return {"device_token": device_token, "account": _account(user)}


async def device_status(db, device_token: str):
    """Return {linked, account} while the link stands, else None."""
    row = await db.signtide_devices.find_one({"token_hash": tokens.digest(device_token or ""), "revoked_at": None})
    user = await db.users.find_one({"user_id": row["user_id"]}, {"_id": 0}) if row else None
    if not user:
        return None
    await db.signtide_devices.update_one({"device_id": row["device_id"]},
                                         {"$set": {"last_seen_at": tokens._now().isoformat()}})
    return {"linked": True, "account": {"name": _account(user)["name"]}}


# ---------------------------------------------------------------- the player's calls
async def _pending(db, user_id: str, user_code: str):
    """Find a waiting link by its short code. Wrong codes are counted per account."""
    now = tokens._now()
    key = {"identifier": f"device-code:{user_id}"}
    tries = await db.login_attempts.find_one(key) or {}
    blocked = tries.get("locked_until") and tokens._aware(tries["locked_until"]) > now
    if blocked and tries.get("count", 0) >= WRONG_CODE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many wrong codes. Try again in a few minutes.")
    code = normalise_code(user_code)
    row = await db.signtide_device_links.find_one({"user_code": code, "status": "pending"}) if code else None
    if not row or tokens._aware(row["expires_at"]) <= now:
        count = tries.get("count", 0) + 1 if blocked else 1
        await db.login_attempts.update_one(
            key, {"$set": {"count": count, "locked_until": (now + LINK_TTL).isoformat()}}, upsert=True)
        raise HTTPException(status_code=404, detail="That code is not waiting to be approved. Start again on the computer for a new code.")
    return row


async def describe_link(db, user_id: str, user_code: str) -> dict:
    row = await _pending(db, user_id, user_code)
    return {"user_code": row["user_code"], "device_name": row["device_name"], "app_edition": row["app_edition"],
            "expires_in": max(0, int((tokens._aware(row["expires_at"]) - tokens._now()).total_seconds()))}


async def decide_link(db, user_id: str, user_code: str, approve: bool) -> None:
    row = await _pending(db, user_id, user_code)
    await db.signtide_device_links.update_one(
        {"device_code_hash": row["device_code_hash"], "status": "pending"},
        {"$set": {"status": "approved" if approve else "refused", "user_id": user_id,
                  "decided_at": tokens._now().isoformat()}})


async def list_devices(db, user_id: str) -> list:
    rows = await db.signtide_devices.find({"user_id": user_id, "revoked_at": None}, {"_id": 0}).to_list(200)
    return [{"device_id": r["device_id"], "name": r["name"], "app_edition": r["app_edition"],
             "linked_at": r["linked_at"], "last_seen_at": r["last_seen_at"]}
            for r in sorted(rows, key=lambda r: r["linked_at"], reverse=True)]


async def unlink_device(db, user_id: str, device_id: str) -> bool:
    res = await db.signtide_devices.update_one(
        {"device_id": device_id, "user_id": user_id, "revoked_at": None},
        {"$set": {"revoked_at": tokens._now().isoformat()}})  # soft delete; takes effect at once
    return res.modified_count == 1


# ---------------------------------------------------------------- routes
def _db():
    from db import db  # late import: keeps the package importable in tests
    return db


async def _user(request: Request) -> dict:
    import auth
    return await auth.get_current_user(request)


class StartIn(BaseModel):
    device_name: Optional[str] = None
    app_edition: Optional[str] = None


class PollIn(BaseModel):
    device_code: str


class CodeIn(BaseModel):
    user_code: str


def _caller(request: Request) -> str:
    """The address the nearest proxy reports (the last X-Forwarded-For entry is the one it added)."""
    forwarded = [p.strip() for p in request.headers.get("X-Forwarded-For", "").split(",") if p.strip()]
    return forwarded[-1] if forwarded else (request.client.host if request.client else "unknown")


@router.post("/link/start")
async def link_start(body: StartIn, request: Request):
    if not await start_allowed(_db(), _caller(request)):
        raise HTTPException(status_code=429, detail="Too many links were started from this network. Try again in a few minutes.")
    reply = await start_link(_db(), body.device_name, body.app_edition)
    if reply is None:
        raise HTTPException(status_code=503, detail="Linking is not set up on this server yet")
    return reply


@router.post("/link/poll")
async def link_poll(body: PollIn):
    return await poll_link(_db(), body.device_code)


@router.get("/me")
async def device_me(request: Request):
    header = request.headers.get("Authorization", "")
    status = await device_status(_db(), header[7:] if header.startswith("Bearer ") else "")
    if status is None:
        raise HTTPException(status_code=401, detail="This computer is not linked")
    return status


@router.get("/link/{user_code}")
async def link_describe(user_code: str, request: Request):
    return await describe_link(_db(), (await _user(request))["user_id"], user_code)


@router.post("/link/approve")
async def link_approve(body: CodeIn, request: Request):
    await decide_link(_db(), (await _user(request))["user_id"], body.user_code, True)
    return {"ok": True}


@router.post("/link/refuse")
async def link_refuse(body: CodeIn, request: Request):
    await decide_link(_db(), (await _user(request))["user_id"], body.user_code, False)
    return {"ok": True}


@router.get("")
async def devices(request: Request):
    return {"devices": await list_devices(_db(), (await _user(request))["user_id"])}


@router.delete("/{device_id}")
async def device_unlink(device_id: str, request: Request):
    if not await unlink_device(_db(), (await _user(request))["user_id"], device_id):
        raise HTTPException(status_code=404, detail="That computer is not linked to this account")
    return {"ok": True}
