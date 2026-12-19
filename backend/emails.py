"""Transactional email (Emergent managed, Resend) and the weekly gift-claim reminder cron."""
import hmac
import asyncio
import os
import re
import ipaddress
import logging
import uuid
from datetime import datetime, timedelta, timezone
from html import escape
from html.parser import HTMLParser
from typing import Optional
from urllib.parse import quote, urlparse

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

load_dotenv()

from db import db, now_iso  # noqa: E402
import auth  # noqa: E402

logger = logging.getLogger("irgs.emails")
router = APIRouter(prefix="/api")

# Emergent managed email proxy: a constant so it survives deployment.
EMAIL_BASE_URL = "https://integrations.emergentagent.com"
EMAIL_KEY = os.environ["EMERGENT_EMAIL_KEY"]
EMAIL_FROM_NAME = os.environ["EMAIL_FROM_NAME"]
EMAIL_REPLY_TO = os.environ.get("EMAIL_REPLY_TO")
CRON_SECRET = os.environ["WEBHOOK_CRON_SECRET"]
REMINDER_EVERY_DAYS = 7
MAX_REMINDERS = 3

# ---------------------------------------------------------------- guardrail gate (playbook, unchanged)
_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "goo.gl", "rebrand.ly")
_CRED_ASK = ("reply with your password", "reply with the code", "send your password", "cvv",
             "send us your password", "enter your password below", "confirm your card number",
             "your full card number", "seed phrase", "recovery phrase", "verify your card",
             "social security number", "confirm your bank details")
_HOSTISH = re.compile(r"\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})", re.I)


def _host_ok(host: str) -> bool:
    if not host or "xn--" in host:
        return False
    try:
        ipaddress.ip_address(host)
        return False
    except ValueError:
        pass
    return not any(host == s or host.endswith("." + s) for s in _SHORTENERS)


def _same_site(shown: str, real: str) -> bool:
    return shown == real or real.endswith("." + shown) or shown.endswith("." + real)


class _EmailScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.urls, self.anchors = set(), [], []
        self._href, self._text = None, []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag.lower())
        self.urls += [v for k, v in attrs if k.lower() in ("href", "src") and v]
        if tag.lower() == "a":
            self._href = dict((k.lower(), v) for k, v in attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            self.anchors.append((self._href, "".join(self._text)))
            self._href, self._text = None, []


def _assert_safe_email(subject: str, html: str) -> None:
    scan = _EmailScan()
    scan.feed(html)
    if scan.tags & {"form", "input", "textarea", "select"}:
        raise ValueError("No forms or input fields in email (G2)")
    body = f"{subject}\n{html}".lower()
    for p in _CRED_ASK:
        if p in body:
            raise ValueError(f"Email asks the recipient for credentials: {p!r} (G2)")
    for url in scan.urls:
        low = url.strip().lower()
        if low.startswith(("mailto:", "tel:", "cid:", "#")):
            continue
        if not low.startswith("https://"):
            raise ValueError(f"Email links/assets must be absolute https: {url!r} (G3)")
        host = urlparse(low).hostname or ""
        if not _host_ok(host) or urlparse(low).username is not None:
            raise ValueError(f"Shortened, numeric-host or credential-bearing URL: {url!r} (G3)")
    for href, text in scan.anchors:
        real = urlparse(href.strip().lower()).hostname or ""
        if not real:
            continue
        for m in _HOSTISH.finditer(text):
            if not _same_site(m.group(1).lower(), real):
                raise ValueError(f"Anchor text {m.group(1)!r} differs from link host {real!r} (G3)")


BACKOFF_SECONDS = (2, 4, 8)  # a 429 is retried up to 3 times
TEST_HOOKS_KEY = "email_test_hooks"  # admin-only: {"force_429": bool, "fast_backoff": bool}


async def _test_hooks() -> dict:
    doc = await db.app_settings.find_one({"key": TEST_HOOKS_KEY}, {"_id": 0, "value": 1}) or {}
    return doc.get("value") or {}


async def _post(payload: dict, hooks: dict) -> tuple:
    if hooks.get("force_429"):
        return 429, {"code": "rate_limited", "message": "test hook: forced 429"}
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(f"{EMAIL_BASE_URL}/api/v1/email/send", headers={"X-Email-Key": EMAIL_KEY}, json=payload)
    try:
        body = resp.json()
    except ValueError:
        body = {"message": resp.text[:300]}
    return resp.status_code, body if isinstance(body, dict) else {"message": str(body)[:300]}


async def send_email(*, to: str, subject: str, html: str, kind: str = "email", resend_of: Optional[str] = None,
                     email_id: Optional[str] = None) -> Optional[str]:
    """Send one email. Retries a 429 with backoff, and records every outcome (with its content, for resends) in `email_log`."""
    _assert_safe_email(subject, html)
    if "@" not in (to or ""):  # a deleted account has no address; nothing is sent or logged
        return None
    payload = {"to": [to], "subject": subject, "html": html, "from_name": EMAIL_FROM_NAME}
    if EMAIL_REPLY_TO:
        payload["contact_email"] = EMAIL_REPLY_TO
    hooks = await _test_hooks()
    attempts, code, body = 0, 0, {}
    for attempt in range(len(BACKOFF_SECONDS) + 1):
        attempts += 1
        try:
            code, body = await _post(payload, hooks)
        except httpx.HTTPError as e:
            code, body = 0, {"message": str(e)[:300]}
            break
        if code != 429 or attempt == len(BACKOFF_SECONDS):
            break
        await asyncio.sleep(0.05 if hooks.get("fast_backoff") else BACKOFF_SECONDS[attempt])  # rate limited: back off
    reason = body.get("code", "")
    status = "sent" if 0 < code < 400 else ("paused" if reason in ("insufficient_credits", "integration_disabled", "daily_limit_reached") else "failed")
    if status != "sent":
        (logger.warning if status == "paused" else logger.error)(f"Email {status}: {code} {reason} {body.get('message', '')}")
    await db.email_log.insert_one({"email_id": email_id or uuid.uuid4().hex, "to": to, "subject": subject, "kind": kind, "html": html,
                                   "status": status, "attempts": attempts, "http_status": code,
                                   "reason": "" if status == "sent" else (reason or body.get("message", "")[:200]),
                                   "provider_id": body.get("id") if status == "sent" else None, "resend_of": resend_of, "created_at": now_iso()})
    return body.get("id") if status == "sent" else None


# ---------------------------------------------------------------- gift reminders
def _reminder_html(buyer_name: str, title: str, recipient: str, link: str, n: int, unsub: Optional[str] = None) -> tuple:
    who = escape(recipient) if recipient else "your friend"
    subject = f"Your {EMAIL_FROM_NAME} gift has not been claimed yet"
    html = (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:28px;'
        'font-family:Georgia,serif;background:#16120f;color:#efe6d2">'
        f'<p style="font-size:13px;letter-spacing:2px;color:#c9a55a;margin:0 0 14px">{escape(EMAIL_FROM_NAME).upper()}</p>'
        f'<p style="font-size:16px;margin:0 0 12px">Hi {escape(buyer_name or "there")},</p>'
        f'<p style="font-size:15px;line-height:1.6;margin:0 0 12px">The gift you bought, <strong>{escape(title)}</strong>, '
        f'is still waiting for {who}. They have not claimed it yet.</p>'
        '<p style="font-size:15px;line-height:1.6;margin:0 0 18px">You may want to send them the claim link again:</p>'
        f'<p style="margin:0 0 22px"><a href="{escape(link)}" style="background:#8c2a23;color:#efe6d2;padding:11px 20px;'
        'text-decoration:none;font-family:Arial,sans-serif;font-size:14px">Open the gift link</a></p>'
        f'<p style="font-size:12px;color:#9a8f7d;margin:0">Reminder {n} of {MAX_REMINDERS}. We stop reminding you once the gift '
        f'is claimed. Sent by {escape(EMAIL_FROM_NAME)}. We never ask for your password or card details by email.{_unsub_html(unsub)}</p>'
        '</td></tr></table>')
    return subject, html


def due_gifts_filter(now: datetime) -> dict:
    """Unclaimed gifts whose next weekly reminder (7, 14, 21 days after purchase) is due."""
    ors = [{"reminders_sent": {"$in": [n, None]} if n == 0 else n,
            "created_at": {"$lte": (now - timedelta(days=REMINDER_EVERY_DAYS * (n + 1))).isoformat()}}
           for n in range(MAX_REMINDERS)]
    return {"status": "unclaimed", "$or": ors}


async def send_gift_reminders(origin: str) -> dict:
    """Weekly reminders, paced under the provider limit. A failed send is retried next run. Returns the counts."""
    now = datetime.now(timezone.utc)
    sent = failed = skipped = 0
    async for g in db.gifts.find(due_gifts_filter(now), {"_id": 0}):
        n = int(g.get("reminders_sent") or 0)
        # Claim this reminder slot atomically so overlapping runs never send twice.
        took = await db.gifts.find_one_and_update(
            {"gift_code": g["gift_code"], "status": "unclaimed", "reminders_sent": {"$in": [n, None]} if n == 0 else n},
            {"$set": {"reminders_sent": n + 1, "last_reminded_at": now_iso()}})
        if not took:
            continue
        if not await wants(g["buyer_id"], "gift_reminders"):
            await db.gifts.update_one({"gift_code": g["gift_code"]}, {"$set": {"reminders_sent": n}})  # opted out: no email
            skipped += 1
            continue
        buyer = await db.users.find_one({"user_id": g["buyer_id"]}, {"_id": 0, "email": 1, "name": 1})
        if not (buyer or {}).get("email"):
            skipped += 1
            continue
        subject, html = _reminder_html(buyer.get("name"), g["title"], g.get("recipient_name", ""),
                                       f"{origin}/gift/{g['gift_code']}", n + 1, unsub_link(origin, g["buyer_id"], "gift_reminders"))
        await asyncio.sleep(SEND_GAP_SECONDS)
        try:
            ok = await send_email(to=buyer["email"], subject=subject, html=html, kind="gift_reminder")
        except Exception as e:  # one bad send never stops the job
            logger.error(f"Gift reminder for {g['gift_code']} failed: {e}")
            ok = None
        if ok:
            sent += 1
        else:
            failed += 1
            await db.gifts.update_one({"gift_code": g["gift_code"]}, {"$set": {"reminders_sent": n}})  # retry next run
    counts = {"sent": sent, "failed": failed, "skipped": skipped}
    logger.info(f"Gift reminders: {counts}")
    return counts


def _origin(request: Request) -> str:
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    return f"https://{host.split(',')[0].strip()}"


@router.post("/cron/gift-reminders")
async def cron_gift_reminders(request: Request, tasks: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    run_id = await _accept_cron(request, "gift-reminders")
    if not run_id:
        return {"accepted": True, "duplicate": True}
    tasks.add_task(daily_gift_job, _origin(request), run_id)  # counts are stored on the cron_runs record
    return {"accepted": True, "run_id": run_id}


@router.post("/cron/plan-ending")
async def cron_plan_ending(request: Request, tasks: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    if not await _accept_cron(request, "plan-ending"):
        return {"accepted": True, "duplicate": True}
    tasks.add_task(send_plan_ending_reminders, _origin(request))
    return {"accepted": True}


async def _accept_cron(request: Request, job: str) -> Optional[str]:
    """Bearer check and run-id idempotency. The run id, or None for a duplicate delivery."""
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.startswith("Bearer ") else ""
    if not token or not hmac.compare_digest(token, CRON_SECRET):
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        envelope = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid body")
    run_id = request.headers.get("x-webhook-id") or (envelope or {}).get("run_id")
    if not run_id:
        raise HTTPException(status_code=400, detail="Missing run id")
    res = await db.cron_runs.update_one({"run_id": run_id, "job": job},
                                        {"$setOnInsert": {"run_id": run_id, "job": job, "at": now_iso()}}, upsert=True)
    return run_id if res.upserted_id is not None else None


# ---------------------------------------------------------------- shared template
def _letter(greeting: str, paragraphs: list, footer: str, button: Optional[tuple] = None, unsub: Optional[str] = None) -> str:
    """Server-side template; every interpolated value is escaped by the caller or here."""
    body = "".join(f'<p style="font-size:15px;line-height:1.6;margin:0 0 12px">{p}</p>' for p in paragraphs)
    btn = (f'<p style="margin:8px 0 22px"><a href="{escape(button[1])}" style="background:#8c2a23;color:#efe6d2;padding:11px 20px;'
           f'text-decoration:none;font-family:Arial,sans-serif;font-size:14px">{escape(button[0])}</a></p>') if button else ""
    return ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td style="padding:28px;'
            'font-family:Georgia,serif;background:#16120f;color:#efe6d2">'
            f'<p style="font-size:13px;letter-spacing:2px;color:#c9a55a;margin:0 0 14px">{escape(EMAIL_FROM_NAME).upper()}</p>'
            f'<p style="font-size:16px;margin:0 0 12px">Hi {escape(greeting or "there")},</p>{body}{btn}'
            f'<p style="font-size:12px;color:#9a8f7d;margin:0">{footer} Sent by {escape(EMAIL_FROM_NAME)}. '
            f'We never ask for your password or card details by email.{_unsub_html(unsub)}</p>{STUDIO_FOOTER}</td></tr></table>')


STUDIO_LOGO_URL = "https://customer-assets-lxgj4vgw.emergentagent.net/job_worldloom-app--6q8n1kxv/artifacts/d1389b77dc5e11e0_TIDEMARCH-Studios-logo.webp"
STUDIO_FOOTER = ('<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:18px"><tr>'
                 f'<td style="padding-right:10px;vertical-align:middle"><img src="{STUDIO_LOGO_URL}" alt="T!DEMarch Studios" width="32" height="32" '
                 'style="display:block;width:32px;height:32px;border-radius:16px;color:#9a8f7d;font-size:11px"></td>'
                 '<td style="vertical-align:middle;font-size:11px;color:#9a8f7d;font-family:Arial,sans-serif">'
                 'WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine.</td></tr></table>')


async def _safe_send(to: str, subject: str, html: str, kind: str) -> bool:
    await asyncio.sleep(SEND_GAP_SECONDS)  # pace sends so a batch does not hit the rate limit
    try:
        return bool(await send_email(to=to, subject=subject, html=html, kind=kind))
    except Exception as e:  # email never breaks the action that triggered it
        logger.error(f"Email '{subject}' failed: {e}")
        return False


SEND_GAP_SECONDS = 0.7


async def retry_missed_emails() -> None:
    """Re-send gift-claimed emails, refund receipts and friend notes whose earlier send failed."""
    async for g in db.gifts.find({"status": "claimed", "claimed_email_sent": False}, {"_id": 0, "gift_code": 1}):
        await notify_gift_claimed(g["gift_code"])
    q = {"receipt_sent_for": {"$exists": True}, "refunded_amount": {"$gt": 0}, "$expr": {"$ne": ["$receipt_sent_for", "$refunded_amount"]}}
    async for t in db.payment_transactions.find(q, {"_id": 0, "session_id": 1}):
        await send_refund_receipts(t["session_id"])
    async for g in db.gifts.find({"friend_note_sent": False}, {"_id": 0, "session_id": 1}):
        await send_refund_receipts(g["session_id"])


async def daily_gift_job(origin: str, run_id: Optional[str] = None) -> dict:
    counts = await send_gift_reminders(origin)
    await retry_missed_emails()
    if run_id:
        await db.cron_runs.update_one({"run_id": run_id, "job": "gift-reminders"}, {"$set": {"counts": counts, "finished_at": now_iso()}})
    return counts


# ---------------------------------------------------------------- admin: email log and test hooks
class EmailHooksIn(BaseModel):
    force_429: bool = False
    fast_backoff: bool = False


def _admin_only(user: dict):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")


@router.put("/admin/email/test-hooks")
async def put_email_hooks(body: EmailHooksIn, user: dict = Depends(auth.get_current_user)):
    """Test only: make every send see a 429 from the provider (and back off quickly)."""
    _admin_only(user)
    await db.app_settings.update_one({"key": TEST_HOOKS_KEY}, {"$set": {"value": body.model_dump(), "updated_at": now_iso()}}, upsert=True)
    return body.model_dump()


EMAIL_TYPES = {"gift_reminder": "Gift reminder", "gift_claimed": "Gift claimed", "refund_receipt": "Refund receipt",
               "gift_ended": "Gift ended (friend)", "plan_ending": "Plan ending", "new_chapter": "New chapter", "email": "Other"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.get("/admin/email/log")
async def email_log(limit: int = 50, status: Optional[str] = None, kind: Optional[str] = None,
                    user: dict = Depends(auth.get_current_user)):
    """Newest first. Rows from before content was stored (no html) cannot be resent."""
    _admin_only(user)
    q = {k: v for k, v in (("status", status), ("kind", kind)) if v}
    if kind == "email":
        q["kind"] = {"$in": ["email", None]}
    rows = await db.email_log.find(q, {"_id": 0}).sort("created_at", -1).to_list(max(1, min(limit, 500)))
    return [{**{k: v for k, v in r.items() if k != "html"}, "kind": r.get("kind") or "email",
             "resendable": r["status"] == "failed" and bool(r.get("html"))} for r in rows]


@router.get("/admin/email/types")
async def email_types(user: dict = Depends(auth.get_current_user)):
    _admin_only(user)
    return [{"id": k, "label": v} for k, v in EMAIL_TYPES.items()]


class ResendIn(BaseModel):
    to: str


@router.post("/admin/email/log/{email_id}/resend")
async def resend(email_id: str, body: ResendIn, user: dict = Depends(auth.get_current_user)):
    """Send a failed email's stored content again, to the same or an edited address. Adds a new row (resend_of); the original is unchanged."""
    _admin_only(user)
    to = body.to.strip()
    if not EMAIL_RE.match(to) or len(to) > 254:
        raise HTTPException(status_code=400, detail="Enter a valid email address")
    orig = await db.email_log.find_one({"email_id": email_id}, {"_id": 0})
    if not orig:
        raise HTTPException(status_code=404, detail="Email not found")
    if orig["status"] != "failed":
        raise HTTPException(status_code=409, detail="Only a failed email can be resent")
    if not orig.get("html"):
        raise HTTPException(status_code=409, detail="This email was logged before its content was kept, so it cannot be resent")
    new_id = uuid.uuid4().hex
    try:
        await send_email(to=to, subject=orig["subject"], html=orig["html"], kind=orig.get("kind") or "email",
                         resend_of=email_id, email_id=new_id)
    except Exception as e:  # logged below as a failed row
        logger.error(f"Resend of {email_id} failed: {e}")
        await db.email_log.insert_one({"email_id": new_id, "to": to, "subject": orig["subject"], "kind": orig.get("kind") or "email",
                                       "html": orig["html"], "status": "failed", "attempts": 0, "http_status": 0, "reason": str(e)[:200],
                                       "provider_id": None, "resend_of": email_id, "created_at": now_iso()})
    row = await db.email_log.find_one({"email_id": new_id}, {"_id": 0, "html": 0})
    return {**row, "resendable": False}


@router.post("/admin/email/gift-reminders")
async def run_gift_reminders(request: Request, user: dict = Depends(auth.get_current_user)):
    """Admin: run the gift-reminder job now and return its sent/failed/skipped counts."""
    _admin_only(user)
    return await send_gift_reminders(_origin(request))


async def _user(user_id: Optional[str]) -> dict:
    return (await db.users.find_one({"user_id": user_id}, {"_id": 0, "email": 1, "name": 1}) if user_id else None) or {}


# ---------------------------------------------------------------- gift claimed
async def notify_gift_claimed(gift_code: str) -> None:
    g = await db.gifts.find_one_and_update({"gift_code": gift_code, "status": "claimed", "claimed_email_sent": {"$ne": True}},
                                           {"$set": {"claimed_email_sent": True}})
    if not g:
        return
    buyer, friend = await _user(g["buyer_id"]), await _user(g.get("claimed_by"))
    if not buyer.get("email"):
        return
    who = escape(g.get("recipient_name") or friend.get("name") or "Your friend")
    length = f' ({g["months"]} month{"s" if g["months"] > 1 else ""})' if g.get("months") else ""
    html = _letter(buyer.get("name"), [f"Good news: {who} has claimed the gift you bought, <strong>{escape(g['title'])}</strong>{escape(length)}.",
                                       "It is now on their account, ready to use."], "You won't get any more reminders about this gift.")
    if not await _safe_send(buyer["email"], f"Your {EMAIL_FROM_NAME} gift was claimed", html, "gift_claimed"):
        await db.gifts.update_one({"gift_code": gift_code}, {"$set": {"claimed_email_sent": False}})


# ---------------------------------------------------------------- refund receipts
async def send_refund_receipts(session_id: str) -> None:
    """One receipt per refunded total (admin or Stripe Dashboard); for a gift, a one-time note to the friend."""
    t = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    if not t or not t.get("refunded_amount"):
        return
    total = round(float(t["refunded_amount"]), 2)
    took = await db.payment_transactions.find_one_and_update(
        {"session_id": session_id, "receipt_sent_for": {"$ne": total}}, {"$set": {"receipt_sent_for": total}})
    if took:
        buyer = await _user(t["user_id"])
        price = t.get("amount_total") if t.get("amount_total") is not None else t.get("amount", 0)
        full = total >= price
        lines = [f"We have refunded <strong>${total:.2f}</strong> of the <strong>${price:.2f}</strong> you paid for "
                 f"<strong>{escape(t.get('title') or 'your purchase')}</strong>{'' if full else ' (a partial refund)'}.",
                 f"Refund date: {escape(datetime.now(timezone.utc).strftime('%d %B %Y'))}. Purchase reference: {escape(session_id[-10:])}.",
                 "The money goes back to the card you paid with. Banks usually take 5 to 10 business days to show it."]
        if t.get("gift"):
            lines.append("Because this was a gift, your friend's access to it has ended.")
        if buyer.get("email") and not await _safe_send(buyer["email"], f"Your {EMAIL_FROM_NAME} refund receipt",
                                                       _letter(buyer.get("name"), lines, "Keep this email as your refund receipt."), "refund_receipt"):
            await db.payment_transactions.update_one({"session_id": session_id}, {"$set": {"receipt_sent_for": took.get("receipt_sent_for")}})
    gift = await db.gifts.find_one_and_update({"session_id": session_id, "claimed_by": {"$ne": None}, "friend_note_sent": {"$ne": True}},
                                              {"$set": {"friend_note_sent": True}}) if t.get("gift") else None
    if gift:
        friend, buyer = await _user(gift["claimed_by"]), await _user(gift["buyer_id"])
        html = _letter(friend.get("name"), [f"The gift <strong>{escape(gift['title'])}</strong> from {escape(buyer.get('name') or 'your friend')} "
                                            "has been refunded to them, so it is no longer on your account.",
                                            "Your campaigns and stories are not affected."], "This is a one-time notice.")
        if friend.get("email") and not await _safe_send(friend["email"], f"A {EMAIL_FROM_NAME} gift on your account has ended", html, "gift_ended"):
            await db.gifts.update_one({"session_id": session_id}, {"$set": {"friend_note_sent": False}})


# ---------------------------------------------------------------- plan ending
PLAN_ENDING_DAYS = 3


async def send_plan_ending_reminders(origin: str) -> int:
    """Narrator Plans that will not renew (gift time or a cancelled paid plan) ending within three days."""
    from billing_rules import plan_expiry
    now = datetime.now(timezone.utc)
    sent = 0
    async for e in db.entitlements.find({"kind": "subscription", "cancelled": True, "revoked": {"$ne": True}}, {"_id": 0}):
        end = plan_expiry(e)
        if not end or not (now < end <= now + timedelta(days=PLAN_ENDING_DAYS)):
            continue
        mark = end.isoformat()
        took = await db.entitlements.find_one_and_update(
            {"user_id": e["user_id"], "item_id": e["item_id"], "ending_reminded_for": {"$ne": mark}}, {"$set": {"ending_reminded_for": mark}})
        if not took:
            continue
        u = await _user(e["user_id"])
        if not u.get("email") or not await wants(e["user_id"], "plan_ending"):
            await db.entitlements.update_one({"user_id": e["user_id"], "item_id": e["item_id"]}, {"$set": {"ending_reminded_for": None}})
            continue
        gifted = e.get("provider") == "gift" or int(e.get("gift_seconds") or 0) > 0
        what = "Your gifted Narrator Plan time" if gifted else "Your Narrator Plan"
        html = _letter(u.get("name"), [f"{what} ends on <strong>{escape(end.strftime('%d %B %Y'))}</strong>. It will not renew.",
                                       "After that, standard narration stays free, and premium voices and animated moments pause. "
                                       "You can subscribe again in the Store at any time."],
                       "You get this reminder once, shortly before your plan ends.", ("Open the Store", f"{origin}/store"),
                       unsub_link(origin, e["user_id"], "plan_ending"))
        if await _safe_send(u["email"], f"Your {EMAIL_FROM_NAME} Narrator Plan ends on {end.strftime('%d %B')}", html, "plan_ending"):
            sent += 1
        else:
            await db.entitlements.update_one({"user_id": e["user_id"], "item_id": e["item_id"]}, {"$set": {"ending_reminded_for": None}})
    logger.info(f"Plan ending reminders sent: {sent}")
    return sent


# ---------------------------------------------------------------- email preferences
PREF_KEYS = ("gift_reminders", "plan_ending", "new_chapters")


async def wants(user_id: str, key: str) -> bool:
    prefs = ((await db.users.find_one({"user_id": user_id}, {"_id": 0, "email_prefs": 1})) or {}).get("email_prefs") or {}
    return prefs.get(key, True) is not False


@router.get("/account/email-prefs")
async def get_prefs(user: dict = Depends(auth.get_current_user)):
    prefs = ((await db.users.find_one({"user_id": user["user_id"]}, {"_id": 0, "email_prefs": 1})) or {}).get("email_prefs") or {}
    return {k: prefs.get(k, True) is not False for k in PREF_KEYS}


@router.put("/account/email-prefs")
async def put_prefs(body: dict, user: dict = Depends(auth.get_current_user)):
    upd = {f"email_prefs.{k}": bool(v) for k, v in body.items() if k in PREF_KEYS and isinstance(v, bool)}
    if not upd:
        raise HTTPException(status_code=400, detail=f"Send one or more of {', '.join(PREF_KEYS)} as true or false")
    await db.users.update_one({"user_id": user["user_id"]}, {"$set": upd})
    return await get_prefs(user)


# ---------------------------------------------------------------- new chapter (signed-in followers of a live storybook)
async def notify_new_chapter(cid: str, chapter: int) -> None:
    camp = await db.ww_campaigns.find_one({"campaign_id": cid}, {"_id": 0, "name": 1, "user_id": 1})
    if not camp:
        return
    author = await _user(camp["user_id"])
    async for share in db.shares.find({"campaign_id": cid, "mode": "live", "active": True}, {"_id": 0, "share_id": 1}):
        async for f in db.story_follows.find({"share_id": share["share_id"], "removed_at": None}, {"_id": 0}):
            if f["user_id"] == camp["user_id"] or not await wants(f["user_id"], "new_chapters"):
                continue
            await db.chapter_notices.update_one(
                {"share_id": share["share_id"], "user_id": f["user_id"], "chapter": chapter},
                {"$setOnInsert": {"share_id": share["share_id"], "user_id": f["user_id"], "chapter": chapter, "sent": False, "at": now_iso()}}, upsert=True)
            took = await db.chapter_notices.find_one_and_update(
                {"share_id": share["share_id"], "user_id": f["user_id"], "chapter": chapter, "sent": {"$ne": True}}, {"$set": {"sent": True}})
            if not took:
                continue
            reader = await _user(f["user_id"])
            if not reader.get("email"):
                continue
            html = _letter(reader.get("name"), [
                f"<strong>{escape(camp.get('name') or 'A storybook')}</strong> by {escape(author.get('name') or 'a WorldLoom player')} "
                f"has a new chapter: <strong>Chapter {chapter}</strong>.",
                "Every page is a result recorded by the Fulcrum Engine."],
                "You follow this storybook. Unfollow on the storybook page or turn these emails off on your Billing page.",
                ("Read the new chapter", f"{f['origin']}/story/{share['share_id']}"), unsub_link(f["origin"], f["user_id"], "new_chapters"))
            if not await _safe_send(reader["email"], f"New chapter in {camp.get('name') or 'a storybook you follow'}", html, "new_chapter"):
                await db.chapter_notices.update_one({"share_id": share["share_id"], "user_id": f["user_id"], "chapter": chapter},
                                                    {"$set": {"sent": False}})


# ---------------------------------------------------------------- one-click unsubscribe
UNSUB_LABELS = {"gift_reminders": "gift reminder", "plan_ending": "plan-ending reminder", "new_chapters": "new-chapter"}


def _unsub_token(user_id: str, key: str) -> str:
    return hmac.new(os.environ["JWT_SECRET"].encode(), f"unsub:{user_id}:{key}".encode(), "sha256").hexdigest()[:40]


def unsub_link(origin: str, user_id: str, key: str) -> str:
    return f"{origin}/api/email/unsubscribe?u={quote(user_id)}&k={key}&t={_unsub_token(user_id, key)}"


def _unsub_html(link: Optional[str]) -> str:
    if not link:
        return ""
    return f' <a href="{escape(link)}" style="color:#c9a55a">Stop these emails</a>.'


def _page(title: str, text: str) -> HTMLResponse:
    return HTMLResponse(f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · {escape(EMAIL_FROM_NAME)}</title></head>
<body style="margin:0;min-height:100vh;display:grid;place-items:center;background:#16120f;color:#efe6d2;font-family:Georgia,serif">
<main style="max-width:460px;padding:32px;text-align:center"><p style="letter-spacing:3px;color:#c9a55a;font-size:12px">{escape(EMAIL_FROM_NAME).upper()}</p>
<h1 style="font-weight:normal;font-size:28px">{escape(title)}</h1><p style="color:#b8ab95;line-height:1.6">{escape(text)}</p>
<p><a href="/billing" style="color:#c9a55a">Email preferences on your Billing page</a></p></main></body></html>""")


@router.get("/email/unsubscribe")
async def unsubscribe(u: str, k: str, t: str):
    if k not in UNSUB_LABELS or not hmac.compare_digest(t, _unsub_token(u, k)):
        return _page("This link is not valid", "You can change your email preferences on your Billing page after signing in.")
    await db.users.update_one({"user_id": u}, {"$set": {f"email_prefs.{k}": False}})
    return _page("You won't get these emails again", f"We've stopped {UNSUB_LABELS[k]} emails. You can turn them back on any time.")
