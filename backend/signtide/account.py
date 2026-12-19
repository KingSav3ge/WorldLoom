"""Download my data, and delete my account.

Deleting follows this app's standing rule of no hard deletes: the account record is
emptied of everything personal and marked deleted, and what hangs off it is ended.
Purchase records are kept (they hold no name or address, only the account id), because
tax and refund records must outlive the account.
"""
from datetime import datetime, timezone

from . import devices, passwords, tokens

RESULT_LIMIT = 5000  # story results included in one export

# (name in the export, collection, field that names the owner, fields left out)
OWNED = [
    ("games", "ww_campaigns", "user_id", {}),
    ("orders", "orders", "user_id", {}),
    ("payments", "payment_transactions", "user_id", {}),
    ("plans_and_purchases", "entitlements", "user_id", {}),
    ("gifts_bought", "gifts", "buyer_id", {"session_id": 0, "claimed_by": 0}),
    ("wishlist", "wishlists", "user_id", {}),
    ("shared_storybooks", "shares", "user_id", {}),
    ("stories_followed", "story_follows", "user_id", {}),
    ("pictures_and_clips", "files", "user_id", {}),
]
PRIVATE_FIELDS = ("password_hash", "token_version")


async def export_account(db, user_id: str) -> dict:
    """Everything this server holds that is tied to the account, as plain data."""
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0}) or {}
    out = {
        "exported_at": tokens._now().isoformat(),
        "account": {k: v for k, v in user.items() if k not in PRIVATE_FIELDS},
        "sign_ins": await tokens.list_sessions(db, user_id),
        "linked_computers": await devices.list_devices(db, user_id),
    }
    for name, collection, owner, hidden in OWNED:
        out[name] = await db[collection].find({owner: user_id}, {"_id": 0, **hidden}).to_list(RESULT_LIMIT)
    results = await db.ww_results.find({"user_id": user_id}, {"_id": 0}).sort("created_at", 1).to_list(RESULT_LIMIT + 1)
    out["story_results"] = results[:RESULT_LIMIT]
    out["story_results_cut_short"] = len(results) > RESULT_LIMIT
    if user.get("email"):
        out["emails_sent_to_you"] = await db.email_log.find(
            {"to": user["email"]}, {"_id": 0, "html": 0}).to_list(RESULT_LIMIT)
    out["minutes_played"] = await db.play_minutes.count_documents({"user_id": user_id})
    return out


async def deletion_blocker(db, user: dict):
    """A reason this account cannot be deleted right now, or None."""
    if user.get("role") == "admin":
        return "The Game Master account cannot be deleted from here."
    if await db.creators.find_one({"user_id": user["user_id"]}):
        return "This account receives creator payouts. Write to the studio to close it, so no payment is lost."
    now = datetime.now(timezone.utc)
    plans = await db.entitlements.find({"user_id": user["user_id"], "provider": "stripe"}, {"_id": 0}).to_list(500)
    for plan in plans:
        renewing = plan.get("subscription_id") and not plan.get("cancelled") and not plan.get("revoked")
        if renewing and plan.get("expires_at") and tokens._aware(plan["expires_at"]) > now:
            return "Cancel your plan on the Billing page first. Otherwise it would keep charging your card."
    return None


def confirmed(user: dict, password: str, confirm_email: str) -> bool:
    """The password for a password account; the account's own email typed out for a Google one."""
    if user.get("password_hash"):
        return passwords.verify(password or "", user["password_hash"])[0]
    return bool(user.get("email")) and (confirm_email or "").strip().lower() == user["email"]


async def delete_account(db, user: dict) -> None:
    """Empty the account of personal details and end everything that hangs off it."""
    user_id, now = user["user_id"], tokens._now().isoformat()
    await db.users.replace_one({"user_id": user_id}, {
        "user_id": user_id,
        "email": f"deleted:{user_id}",  # users.email is uniquely indexed; this can never be an address
        "name": "Deleted player", "picture": None, "role": "player", "auth": "deleted",
        "created_at": user.get("created_at"), "deleted_at": now,
        "token_version": user.get("token_version", 0) + 1,  # ends access tokens already handed out
    })
    await tokens.revoke_all(db, user_id, "account_deleted")
    await db.user_sessions.update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now}})
    await db.signtide_devices.update_many({"user_id": user_id, "revoked_at": None}, {"$set": {"revoked_at": now}})
    await db.signtide_email_tokens.update_many({"user_id": user_id, "used_at": None}, {"$set": {"used_at": now}})
    await db.shares.update_many({"user_id": user_id, "active": True},
                                {"$set": {"active": False, "ended_by": "account_deleted", "ended_at": now}})
    await db.ww_campaigns.update_many({"user_id": user_id, "status": {"$ne": "deleted"}},
                                      {"$set": {"status": "deleted", "updated_at": now}})
    await db.wishlists.update_many({"user_id": user_id, "removed_at": None}, {"$set": {"removed_at": now}})
    await db.story_follows.update_many({"user_id": user_id, "removed_at": None}, {"$set": {"removed_at": now}})
    if user.get("email"):
        # Sent emails are kept as a count of what happened, without the address or the words.
        await db.email_log.update_many({"to": user["email"]}, {"$set": {"to": "deleted", "html": ""}})
