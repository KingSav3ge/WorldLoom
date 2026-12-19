"""Opaque tokens: rotating refresh sessions and single-use email tokens.

Only SHA-256 digests of tokens are stored, so a database read never yields a
usable credential.
"""
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

REFRESH_DAYS = int(os.environ.get("SIGNTIDE_REFRESH_DAYS", "30"))
EMAIL_TOKEN_TTL = {"verify": timedelta(hours=24), "reset": timedelta(minutes=30)}


def _now():
    return datetime.now(timezone.utc)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _aware(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------- refresh sessions
async def create_session(db, user_id: str, client: str, device: str = "") -> str:
    """Start a session family; return the first refresh token."""
    token = secrets.token_urlsafe(32)
    now = _now()
    await db.signtide_sessions.insert_one({
        "session_id": secrets.token_hex(12), "family": secrets.token_hex(12),
        "user_id": user_id, "client": client, "device": device[:120],
        "token_hash": digest(token), "created_at": now.isoformat(),
        "last_used_at": now.isoformat(),
        "expires_at": (now + timedelta(days=REFRESH_DAYS)).isoformat(),
        "rotated_at": None, "revoked_at": None,
    })
    return token


async def rotate(db, token: str):
    """Exchange a refresh token for a new one. Return (user_id, new_token) or None.

    Presenting an already-rotated token is treated as theft: the whole family
    is revoked.
    """
    row = await db.signtide_sessions.find_one({"token_hash": digest(token or "")})
    if not row or row.get("revoked_at"):
        return None
    now = _now()
    if row.get("rotated_at"):
        await db.signtide_sessions.update_many(
            {"family": row["family"], "revoked_at": None},
            {"$set": {"revoked_at": now.isoformat(), "revoked_reason": "reuse"}})
        return None
    if _aware(row["expires_at"]) <= now:
        return None
    claimed = await db.signtide_sessions.update_one(
        {"token_hash": row["token_hash"], "rotated_at": None},
        {"$set": {"rotated_at": now.isoformat()}})
    if claimed.modified_count != 1:  # lost a race with a concurrent refresh
        return None
    new_token = secrets.token_urlsafe(32)
    await db.signtide_sessions.insert_one({
        **{k: row[k] for k in ("family", "user_id", "client", "device", "created_at", "expires_at")},
        "session_id": secrets.token_hex(12), "token_hash": digest(new_token),
        "last_used_at": now.isoformat(), "rotated_at": None, "revoked_at": None,
    })
    return row["user_id"], new_token


async def revoke(db, token: str) -> None:
    row = await db.signtide_sessions.find_one({"token_hash": digest(token or "")})
    if row:
        await db.signtide_sessions.update_many(
            {"family": row["family"], "revoked_at": None},
            {"$set": {"revoked_at": _now().isoformat(), "revoked_reason": "signout"}})


async def revoke_all(db, user_id: str, reason: str) -> None:
    await db.signtide_sessions.update_many(
        {"user_id": user_id, "revoked_at": None},
        {"$set": {"revoked_at": _now().isoformat(), "revoked_reason": reason}})


async def list_sessions(db, user_id: str, current_token: str = "") -> list:
    """The account's live sign-ins, newest use first. No token or digest is returned."""
    now, current = _now(), digest(current_token or "")
    rows = await db.signtide_sessions.find(
        {"user_id": user_id, "revoked_at": None, "rotated_at": None}, {"_id": 0}).to_list(500)
    live = [r for r in rows if _aware(r["expires_at"]) > now]
    return [{"session_id": r["session_id"], "client": r["client"], "device": r["device"],
             "created_at": r["created_at"], "last_used_at": r["last_used_at"],
             "current": r["token_hash"] == current}
            for r in sorted(live, key=lambda r: r["last_used_at"], reverse=True)]


# ---------------------------------------------------------------- email tokens
async def issue_email_token(db, user_id: str, purpose: str) -> str:
    token = secrets.token_urlsafe(32)
    now = _now()
    # Only the newest token of a purpose stays usable.
    await db.signtide_email_tokens.update_many(
        {"user_id": user_id, "purpose": purpose, "used_at": None},
        {"$set": {"used_at": now.isoformat(), "superseded": True}})
    await db.signtide_email_tokens.insert_one({
        "user_id": user_id, "purpose": purpose, "token_hash": digest(token),
        "created_at": now.isoformat(),
        "expires_at": (now + EMAIL_TOKEN_TTL[purpose]).isoformat(), "used_at": None,
    })
    return token


async def email_token_issued_within(db, user_id: str, purpose: str, window: timedelta) -> bool:
    since = (_now() - window).isoformat()
    return bool(await db.signtide_email_tokens.find_one(
        {"user_id": user_id, "purpose": purpose, "created_at": {"$gt": since}}))


async def consume_email_token(db, token: str, purpose: str):
    """Mark a token used and return its user_id, or None if invalid/expired/used."""
    now = _now()
    row = await db.signtide_email_tokens.find_one(
        {"token_hash": digest(token or ""), "purpose": purpose, "used_at": None})
    if not row or _aware(row["expires_at"]) <= now:
        return None
    res = await db.signtide_email_tokens.update_one(
        {"token_hash": row["token_hash"], "used_at": None}, {"$set": {"used_at": now.isoformat()}})
    return row["user_id"] if res.modified_count == 1 else None
