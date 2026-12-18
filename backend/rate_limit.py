"""Mongo-backed fixed-window rate limiting for public website endpoints.

Only a digest of the caller identity and route scope is persisted. The bucket
counter is atomic across application workers and expires automatically.
"""
from datetime import datetime, timezone
from hashlib import sha256

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError


async def consume_rate_limit(collection, identity: str, scope: str, limit: int,
                             window_seconds: int, *, now: float | None = None) -> tuple[bool, int]:
    """Consume one attempt; return (allowed, seconds_until_window_reset).

    A deterministic bucket ID makes increments atomic across workers. A short
    duplicate-key retry handles simultaneous first requests for a new bucket.
    """
    if not identity or not scope:
        raise ValueError("identity and scope are required")
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")
    if type(window_seconds) is not int or window_seconds < 1:
        raise ValueError("window_seconds must be a positive integer")

    if now is None:
        import time
        now = time.time()
    bucket_start = int(now // window_seconds) * window_seconds
    reset_at = bucket_start + window_seconds
    identity_digest = sha256(identity.encode("utf-8")).hexdigest()
    bucket_id = sha256(f"{scope}\\0{identity_digest}\\0{bucket_start}".encode("utf-8")).hexdigest()
    expires_at = datetime.fromtimestamp(reset_at + window_seconds, tz=timezone.utc)
    update = {
        "$inc": {"count": 1},
        "$setOnInsert": {"scope": scope, "expires_at": expires_at},
    }
    try:
        record = await collection.find_one_and_update(
            {"_id": bucket_id}, update, upsert=True, return_document=ReturnDocument.AFTER,
        )
    except DuplicateKeyError:
        # Another worker inserted the same deterministic bucket concurrently.
        record = await collection.find_one_and_update(
            {"_id": bucket_id}, {"$inc": {"count": 1}},
            upsert=False, return_document=ReturnDocument.AFTER,
        )
        if record is None:
            raise
    return int(record["count"]) <= limit, max(1, int(reset_at - now))
