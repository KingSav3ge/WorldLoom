"""S!gnT!de account flows. Every function takes the database and a mailer so it
can be tested without the app's Mongo or email provider.

mailer(to, subject, html, kind) -> awaitable
"""
import html as _html
import logging
import os
from datetime import timedelta

from . import passwords, tokens

logger = logging.getLogger("signtide")
CLIENTS = {"web", "studio", "mobile", "windows"}
EMAIL_COOLDOWN = timedelta(seconds=60)


def require_verified() -> bool:
    """New-flow switch. Off until the web/mobile clients ship their verify screens."""
    return os.environ.get("SIGNTIDE_REQUIRE_VERIFIED", "0") == "1"


def public_url() -> str:
    """Base address used in emailed links. Never derived from request headers."""
    return (os.environ.get("SIGNTIDE_PUBLIC_URL") or "").rstrip("/")


def client_of(value) -> str:
    value = (value or "web").lower()
    return value if value in CLIENTS else "web"


async def _send_link(db, mailer, user: dict, purpose: str) -> bool:
    base = public_url()
    if not base or not user.get("email"):
        logger.warning("signtide: %s email not sent (SIGNTIDE_PUBLIC_URL unset or no email)", purpose)
        return False
    if await tokens.email_token_issued_within(db, user["user_id"], purpose, EMAIL_COOLDOWN):
        return False  # one link email per purpose per minute, however often it is asked for
    token = await tokens.issue_email_token(db, user["user_id"], purpose)
    name = _html.escape(user.get("name") or "there")
    if purpose == "verify":
        link, subject, text, label = (f"{base}/verify?token={token}", "Confirm your WorldLoom email",
                                      "Confirm this address to finish setting up your account.", "Confirm email")
    else:
        link, subject, text, label = (f"{base}/reset?token={token}", "Reset your WorldLoom password",
                                      "Someone asked to reset your password. If it was not you, ignore this email.",
                                      "Choose a new password")
    body = (f"<p>Hello {name},</p><p>{text}</p>"
            f'<p><a href="{_html.escape(link)}">{label}</a></p>'
            "<p>This link works once. We never ask for your password by email.</p>")
    await mailer(user["email"], subject, body, f"signtide_{purpose}")
    return True


async def send_verification(db, mailer, user: dict) -> bool:
    if user.get("email_verified_at") or user.get("auth") == "google":
        return False
    return await _send_link(db, mailer, user, "verify")


async def resend_verification(db, mailer, email: str) -> None:
    """Silent on unknown or already-verified addresses (no account enumeration)."""
    user = await db.users.find_one({"email": (email or "").lower().strip()}, {"_id": 0})
    if user:
        await send_verification(db, mailer, user)


async def verify_email(db, token: str):
    user_id = await tokens.consume_email_token(db, token, "verify")
    if not user_id:
        return None
    await db.users.update_one({"user_id": user_id, "email_verified_at": None},
                              {"$set": {"email_verified_at": tokens._now().isoformat()}})
    return user_id


async def request_password_reset(db, mailer, email: str) -> None:
    user = await db.users.find_one({"email": (email or "").lower().strip()}, {"_id": 0})
    if user and user.get("password_hash"):
        await _send_link(db, mailer, user, "reset")


async def reset_password(db, token: str, new_password: str):
    """Return (ok, error). A successful reset signs out every session."""
    err = passwords.policy_error(new_password)
    if err:
        return False, err
    user_id = await tokens.consume_email_token(db, token, "reset")
    if not user_id:
        return False, "This reset link is invalid or has expired"
    now = tokens._now().isoformat()
    # Receiving the emailed link proves ownership of the address.
    await db.users.update_one({"user_id": user_id}, {"$set": {
        "password_hash": passwords.hash_password(new_password), "password_changed_at": now}})
    await db.users.update_one({"user_id": user_id, "email_verified_at": None},
                              {"$set": {"email_verified_at": now}})
    await sign_out_everywhere(db, user_id, "password_reset")
    return True, None


async def sign_out_everywhere(db, user_id: str, reason: str) -> None:
    """End every sign-in of the account, access tokens already handed out included.
    Linked computers stay linked: their key is not a sign-in."""
    await db.users.update_one({"user_id": user_id}, {"$inc": {"token_version": 1}})
    await tokens.revoke_all(db, user_id, reason)
    await db.user_sessions.update_many({"user_id": user_id, "revoked_at": None},
                                       {"$set": {"revoked_at": tokens._now().isoformat()}})


def access_token_stands(user: dict, version) -> bool:
    """False for an access token issued before the account last signed out everywhere."""
    return (version or 0) == user.get("token_version", 0)


async def upgrade_hash_if_needed(db, user: dict, password: str, needs_rehash: bool) -> None:
    if needs_rehash:
        await db.users.update_one({"user_id": user["user_id"]},
                                  {"$set": {"password_hash": passwords.hash_password(password)}})
