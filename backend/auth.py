"""Authentication: JWT email/password + Emergent-managed Google session login."""
import os
import re
import jwt
import logging
from datetime import datetime, timezone, timedelta

import requests
from fastapi import HTTPException, Request

from db import db, now_iso, new_id
from signtide import passwords as st_passwords, service as st_service

logger = logging.getLogger("irgs.auth")
JWT_ALGORITHM = "HS256"
EMERGENT_SESSION_URL = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"


def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]


def hash_password(password: str) -> str:
    """S!gnT!de: argon2id for every new hash."""
    return st_passwords.hash_password(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Accepts argon2id and legacy bcrypt hashes."""
    return st_passwords.verify(plain, hashed)[0]


def access_ttl() -> timedelta:
    """Access-token lifetime. Stays at 7 days until every client refreshes silently;
    set SIGNTIDE_ACCESS_MINUTES=15 once the phone app does too."""
    return timedelta(minutes=int(os.environ.get("SIGNTIDE_ACCESS_MINUTES", str(7 * 24 * 60))))


def create_access_token(user_id: str, email: str, version: int = 0) -> str:
    """version is the account's token_version; signing out everywhere raises it."""
    payload = {"sub": user_id, "email": email, "type": "access", "ver": version,
               "exp": datetime.now(timezone.utc) + access_ttl()}
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def set_access_cookie(response, token: str) -> None:
    response.set_cookie("access_token", token, httponly=True, secure=True, samesite="lax",
                        max_age=int(access_ttl().total_seconds()), path="/")


def _public_user(doc: dict) -> dict:
    return {
        "user_id": doc["user_id"], "email": doc.get("email"), "name": doc.get("name"),
        "picture": doc.get("picture"), "role": doc.get("role", "player"),
        "auth": doc.get("auth", "password"),
        "email_verified": bool(doc.get("email_verified_at")) or doc.get("auth") == "google",
    }


async def _find_user(user_id=None, email=None, username=None):
    if user_id:
        q = {"user_id": user_id}
    elif username:
        q = {"username": username.lower()}
    else:
        q = {"email": (email or "").lower()}
    return await db.users.find_one(q, {"_id": 0})


async def register_user(email: str, password: str, name: str):
    email = (email or "").lower().strip()
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required")
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address")
    policy = st_passwords.policy_error(password)
    if policy:
        raise HTTPException(status_code=400, detail=policy)
    if await _find_user(email=email):
        raise HTTPException(status_code=400, detail="An account with this email already exists")
    user_id = new_id("user")
    doc = {
        "user_id": user_id, "email": email, "name": name or email.split("@")[0],
        "password_hash": hash_password(password), "role": "player", "auth": "password",
        "picture": None, "created_at": now_iso(), "email_verified_at": None,
    }
    await db.users.insert_one(doc)
    try:
        import emails
        await st_service.send_verification(db, lambda to, s, h, k: emails.send_email(to=to, subject=s, html=h, kind=k), doc)
    except Exception as e:  # registration must not fail because mail is down
        logger.error(f"signtide verification email failed: {e}")
    if st_service.require_verified():
        return _public_user(doc), None
    return _public_user(doc), create_access_token(user_id, email)


async def login_user(email: str, password: str):
    email = (email or "").lower().strip()
    identifier = email
    if not email or not password:
        raise HTTPException(status_code=400, detail="Enter your email or username and password")
    attempts = await db.login_attempts.find_one({"identifier": identifier}) or {}
    if attempts.get("count", 0) >= 5:
        locked_until = attempts.get("locked_until")
        if locked_until and datetime.fromisoformat(locked_until) > datetime.now(timezone.utc):
            raise HTTPException(status_code=429, detail="Too many attempts. Try again in a few minutes.")
    user = await _find_user(email=email) if "@" in email else await _find_user(username=email)
    ok, needs_rehash = st_passwords.verify(password, (user or {}).get("password_hash", ""))
    if not ok:
        new_count = attempts.get("count", 0) + 1
        await db.login_attempts.update_one(
            {"identifier": identifier},
            {"$set": {"count": new_count,
                      "locked_until": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}},
            upsert=True,
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")
    # Soft reset (no hard deletes): the record stays, its count goes back to zero.
    await db.login_attempts.update_one({"identifier": identifier}, {"$set": {"count": 0, "locked_until": None, "cleared_at": now_iso()}})
    await st_service.upgrade_hash_if_needed(db, user, password, needs_rehash)
    if (st_service.require_verified() and user.get("auth", "password") == "password"
            and user.get("role") != "admin" and not user.get("email_verified_at")):
        raise HTTPException(status_code=403, detail="Please confirm your email address first")
    return _public_user(user), create_access_token(user["user_id"], user.get("email") or email,
                                                    user.get("token_version", 0))


async def process_google_session(session_id: str):
    """Exchange an Emergent OAuth session_id for user data + session_token."""
    try:
        resp = requests.get(EMERGENT_SESSION_URL, headers={"X-Session-ID": session_id}, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        logger.error(f"google session exchange failed: {e}")
        raise HTTPException(status_code=401, detail="Google sign-in failed")
    email = (data.get("email") or "").lower()
    user = await _find_user(email=email)
    if not user:
        user_id = new_id("user")
        doc = {
            "user_id": user_id, "email": email, "name": data.get("name"),
            "picture": data.get("picture"), "role": "player", "auth": "google",
            "created_at": now_iso(),
        }
        await db.users.insert_one(doc)
        user = doc
    else:
        await db.users.update_one({"user_id": user["user_id"]},
                                  {"$set": {"name": data.get("name"), "picture": data.get("picture")}})
    session_token = data["session_token"]
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    await db.user_sessions.insert_one({
        "user_id": user["user_id"], "session_token": session_token,
        "expires_at": expires_at.isoformat(), "created_at": now_iso(),
    })
    return _public_user(user), session_token


async def get_current_user(request: Request) -> dict:
    """Resolve the current user from a JWT (cookie/bearer) or a Google session token."""
    token = request.cookies.get("access_token")
    if not token:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            token = auth[7:]
    if not token:
        token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")

    # 1) try JWT
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        user = await _find_user(user_id=payload.get("sub"))
        if user and st_service.access_token_stands(user, payload.get("ver")):
            return _public_user(user)
    except jwt.InvalidTokenError:
        pass

    # 2) try Google session token
    session = await db.user_sessions.find_one({"session_token": token, "revoked_at": None})
    if session:
        expires_at = session["expires_at"]
        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at > datetime.now(timezone.utc):
            user = await _find_user(user_id=session["user_id"])
            if user:
                return _public_user(user)
    raise HTTPException(status_code=401, detail="Invalid or expired session")


async def seed_admin():
    admin_email = (os.environ.get("ADMIN_EMAIL") or "").lower()
    admin_password = os.environ.get("ADMIN_PASSWORD") or ""
    admin_username = (os.environ.get("ADMIN_USERNAME") or "").lower()
    if not (admin_email and admin_username and len(admin_password) >= 8):
        logger.warning("Admin seeding skipped: ADMIN_EMAIL / ADMIN_USERNAME / ADMIN_PASSWORD (8+ chars) not configured")
        return
    existing = await db.users.find_one({"email": admin_email})
    if existing is None:
        await db.users.insert_one({
            "user_id": new_id("user"), "email": admin_email, "username": admin_username,
            "password_hash": hash_password(admin_password), "name": "Game Master",
            "role": "admin", "auth": "password", "picture": None, "created_at": now_iso(),
        })
    else:
        upd = {"username": admin_username, "role": "admin"}
        if not verify_password(admin_password, existing.get("password_hash", "")):
            upd["password_hash"] = hash_password(admin_password)
        await db.users.update_one({"email": admin_email}, {"$set": upd})
