"""Pure billing rules shared by payments, commerce and the store. No database or Stripe calls.

Gift months claimed by someone who already pays for the plan through Stripe are banked in
`gift_seconds` (whole seconds) on that entitlement. They start when the paid period ends (renewal
keeps pushing `expires_at` forward; cancellation or deletion fixes it), so the plan stays active
until `expires_at + gift_seconds`. Stripe webhooks only ever rewrite `expires_at`, never `gift_seconds`.
"""
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

DAY_SECONDS = 86400
GIFT_SECONDS_PER_MONTH = 365 * DAY_SECONDS // 12  # 2,628,000 s: 12 gifted months = one full year
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def gift_seconds(months: int) -> int:
    return GIFT_SECONDS_PER_MONTH * int(months)


def seconds_between(start: datetime, end: datetime) -> int:
    """Whole seconds from start to end, so carried-over gift time is never rounded to days."""
    return max(0, int((end - start).total_seconds()))


def banked_seconds(doc: Optional[dict]) -> int:
    return max(0, int((doc or {}).get("gift_seconds") or 0))


def remove_gift(banked: int, months: int) -> int:
    """Banked seconds left after a refunded gift of `months` is taken back (never below zero)."""
    return max(0, int(banked) - gift_seconds(months))


def plan_expiry(doc: Optional[dict]) -> Optional[datetime]:
    """When this entitlement really ends, including banked gift time. None means it never expires."""
    if not doc or not doc.get("expires_at"):
        return None
    return datetime.fromisoformat(doc["expires_at"]) + timedelta(seconds=banked_seconds(doc))


def plan_active(doc: Optional[dict], now: Optional[datetime] = None) -> bool:
    if not doc:
        return False
    end = plan_expiry(doc)
    return end is None or end > (now or datetime.now(timezone.utc))


def paid_plan_running(doc: Optional[dict], now: Optional[datetime] = None) -> bool:
    """A Stripe subscription whose paid period has not ended: gift time must be banked, not overwrite it."""
    if not doc or doc.get("provider") != "stripe" or not doc.get("subscription_id") or doc.get("revoked"):
        return False
    exp = doc.get("expires_at")
    return bool(exp) and datetime.fromisoformat(exp) > (now or datetime.now(timezone.utc))


def charge_refund_status(amount_cents: int, amount_refunded_cents: int, fully_refunded: bool) -> tuple:
    """Status and refunded dollars for a Stripe charge.refunded event, without downgrading partials."""
    full = bool(fully_refunded) or (amount_cents > 0 and amount_refunded_cents >= amount_cents)
    return ("refunded" if full else "partially_refunded"), round((amount_refunded_cents or 0) / 100, 2)


def refund_error(price: float, refunded: float, amount: float, first: bool) -> Optional[str]:
    """Why an admin refund of `amount` is not allowed, or None. Compared in cents to avoid float drift."""
    left = int(round(price * 100)) - int(round((refunded or 0) * 100))
    want = int(round(amount * 100))
    if left <= 0:
        return "Nothing is left to refund on this purchase"
    if want > left:
        return f"${want / 100:.2f} is more than the ${left / 100:.2f} left to refund on this purchase"
    if want < 0 or (not first and want == 0):
        return f"Enter an amount between $0.01 and ${left / 100:.2f}"
    return None


def refund_status(price: float, refunded_total: float) -> str:
    return "refunded" if int(round(refunded_total * 100)) >= int(round(price * 100)) else "partially_refunded"


def valid_month(value: str) -> bool:
    return bool(MONTH.match(value or ""))
