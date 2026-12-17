"""Small, side-effect-free helpers for devlog email preferences."""
import hashlib
import secrets


def issue_unsubscribe_token() -> tuple[str, str]:
    """Return a URL-safe bearer token and its SHA-256 digest for database storage."""
    token = secrets.token_urlsafe(32)
    return token, hash_unsubscribe_token(token)


def hash_unsubscribe_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def unsubscribe_lookup(token_hash: str) -> dict:
    """Match current multi-token records and legacy single-token records."""
    return {"$or": [
        {"unsubscribe_token_hashes": token_hash},
        {"unsubscribe_token_hash": token_hash},
    ]}


def append_unsubscribe_token(token_hash: str) -> dict:
    """Add a token without invalidating links delivered by earlier mailouts."""
    return {"$addToSet": {"unsubscribe_token_hashes": token_hash}}


def revoke_unsubscribe_tokens() -> dict:
    """Revoke every outstanding link when the recipient opts out."""
    return {
        "$set": {"devlog_updates": False, "unsubscribe_token_hashes": []},
        "$unset": {"unsubscribe_token_hash": ""},
    }


async def update_existing_opt_in(collection, email: str, requested: bool) -> None:
    """Persist only an affirmative, explicit opt-in for an existing address."""
    if requested:
        await collection.update_one({"email": email}, {"$set": {"devlog_updates": True}})


async def apply_unsubscribe(collection, token: str) -> bool:
    """Disable updates and revoke every outstanding link for the matching token."""
    token = (token or "").strip()
    if not token or len(token) > 200:
        return False
    result = await collection.update_one(
        unsubscribe_lookup(hash_unsubscribe_token(token)),
        revoke_unsubscribe_tokens(),
    )
    return result.matched_count > 0
