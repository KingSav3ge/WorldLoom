# Pure billing rules (no server, database or Stripe): gift time in seconds, refunds, month format.
from datetime import datetime, timedelta, timezone

from billing_rules import (GIFT_SECONDS_PER_MONTH, banked_seconds, charge_refund_status, gift_seconds, paid_plan_running,
                           plan_active, plan_expiry, refund_error, refund_status, remove_gift, seconds_between, valid_month)

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def iso(days=0, seconds=0):
    return (NOW + timedelta(days=days, seconds=seconds)).isoformat()


# ---- Q-1 Billing.Accuracy: 5 gift-time scenarios, 0 seconds of difference allowed
def test_gift_months_are_exact_seconds():
    assert GIFT_SECONDS_PER_MONTH == 2_628_000  # 365 days / 12
    assert gift_seconds(1) == 2_628_000 and gift_seconds(12) == 365 * 86400
    assert isinstance(gift_seconds(2), int)


def test_banked_gift_extends_the_paid_period_to_the_second():
    paid = {"provider": "stripe", "subscription_id": "sub_1", "expires_at": iso(10)}
    assert paid_plan_running(paid, NOW)
    banked = {**paid, "gift_seconds": gift_seconds(1)}
    assert plan_expiry(banked) == NOW + timedelta(days=10, seconds=2_628_000)
    # Stripe deletes the subscription: expires_at becomes now, the gift time still runs to the second.
    ended = {**banked, "expires_at": iso(0)}
    assert plan_active(ended, NOW + timedelta(seconds=2_627_999))
    assert not plan_active(ended, NOW + timedelta(seconds=2_628_000))


def test_carry_over_keeps_partial_days():
    # 3 days, 7 hours, 5 minutes and 9 seconds left: nothing is rounded down to whole days.
    left = seconds_between(NOW, NOW + timedelta(days=3, hours=7, minutes=5, seconds=9))
    assert left == 3 * 86400 + 7 * 3600 + 5 * 60 + 9
    assert seconds_between(NOW, NOW - timedelta(hours=1)) == 0


def test_refund_removes_exactly_the_gift_seconds():
    banked = gift_seconds(2) + 4 * 3600 + 17  # two gifts plus some carried-over time
    assert remove_gift(banked, 1) == gift_seconds(1) + 4 * 3600 + 17
    assert remove_gift(gift_seconds(1) - 30, 1) == 0  # never below zero
    assert banked_seconds({"gift_seconds": 12345}) == 12345 and banked_seconds({}) == 0


def test_stacked_gift_after_remaining_time():
    doc = {"provider": "gift", "expires_at": iso(0, seconds=5000)}
    end = plan_expiry(doc)
    assert end + timedelta(seconds=gift_seconds(4)) == NOW + timedelta(seconds=5000 + 4 * 2_628_000)


# ---- Q-2 Billing.RefundCorrectness: full, partial, second partial, over-limit
def test_full_refund():
    assert refund_error(9.99, 0, 9.99, first=True) is None
    assert refund_status(9.99, 9.99) == "refunded"


def test_partial_refund():
    assert refund_error(9.99, 0, 4.00, first=True) is None
    assert refund_status(9.99, 4.00) == "partially_refunded"


def test_second_partial_refund_up_to_the_rest():
    assert refund_error(9.99, 4.00, 5.99, first=False) is None
    assert refund_status(9.99, 4.00 + 5.99) == "refunded"
    assert refund_error(9.99, 4.00, 0, first=False) is not None  # a follow-up refund must move money
    assert refund_error(9.99, 9.99, 0.01, first=False) == "Nothing is left to refund on this purchase"


def test_over_limit_refund_rejected():
    msg = refund_error(9.99, 4.00, 6.00, first=False)
    assert msg == "$6.00 is more than the $5.99 left to refund on this purchase"
    assert refund_error(2.99, 0, 3.00, first=True) is not None
    assert refund_error(2.99, 0, -1, first=True) is not None


def test_partial_refund_is_not_downgraded_to_refunded():
    assert charge_refund_status(299, 239, False) == ("partially_refunded", 2.39)
    assert charge_refund_status(299, 299, False) == ("refunded", 2.99)
    assert charge_refund_status(299, 100, True) == ("refunded", 1.0)


def test_gift_or_revoked_or_expired_plans_are_not_paid_plans():
    assert not paid_plan_running({"provider": "gift", "expires_at": iso(10)}, NOW)
    assert not paid_plan_running({"provider": "stripe", "subscription_id": "s", "expires_at": iso(10), "revoked": True}, NOW)
    assert not paid_plan_running({"provider": "stripe", "subscription_id": "s", "expires_at": iso(-1)}, NOW)
    assert plan_active({"expires_at": None}, NOW)
    assert not plan_active(None, NOW)


def test_statement_month_format():
    assert valid_month("2026-11") and valid_month("2027-01")
    assert not valid_month("2026-13") and not valid_month("2026/11") and not valid_month("26-11-1")
