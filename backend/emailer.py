import asyncio
import logging
import os
import smtplib
import ssl

import httpx
from fastapi import HTTPException

from email_guard import _assert_safe_email
from email_transport import build_email_message

logger = logging.getLogger(__name__)
EMAIL_FROM_NAME = "T!DEMarch Studios"
EMAIL_REPLY_TO = (os.environ.get("SMTP_REPLY_TO") or "").strip() or None
BILLING_CODES = ("insufficient_credits", "integration_disabled", "daily_limit_reached")


def _smtp_configured() -> bool:
    return bool((os.environ.get("SMTP_HOST") or "").strip())


def _send_smtp_sync(*, to: list[str], subject: str, html: str, idempotency_key: str | None) -> str:
    host = (os.environ.get("SMTP_HOST") or "").strip()
    from_email = (os.environ.get("SMTP_FROM_EMAIL") or "").strip()
    if not host or not from_email:
        raise HTTPException(503, "SMTP email is not fully configured")

    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError as exc:
        raise HTTPException(503, "SMTP port configuration is invalid") from exc

    username = os.environ.get("SMTP_USERNAME") or ""
    password = os.environ.get("SMTP_PASSWORD") or ""
    use_ssl = os.environ.get("SMTP_USE_SSL", "false").lower() == "true"
    use_starttls = os.environ.get("SMTP_STARTTLS", "true").lower() == "true"
    if not use_ssl and not use_starttls:
        raise HTTPException(503, "SMTP must use TLS")

    message = build_email_message(
        to=to,
        subject=subject,
        html=html,
        from_name=EMAIL_FROM_NAME,
        from_email=from_email,
        reply_to=EMAIL_REPLY_TO,
        idempotency_key=idempotency_key,
    )
    context = ssl.create_default_context()

    try:
        if use_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=30, context=context) as server:
                if username:
                    server.login(username, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=30) as server:
                server.ehlo()
                if use_starttls:
                    server.starttls(context=context)
                    server.ehlo()
                if username:
                    server.login(username, password)
                server.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        logger.warning("SMTP delivery failed (%s)", type(exc).__name__)
        raise HTTPException(502, "Email delivery failed") from exc

    return message["Message-ID"] or ""


async def send_email(*, to: list[str], subject: str, html: str, idempotency_key: str | None = None) -> str:
    _assert_safe_email(subject, html)

    provider = (os.environ.get("EMAIL_PROVIDER") or "auto").strip().lower()
    if provider not in {"auto", "smtp", "emergent", "disabled"}:
        raise HTTPException(503, "Email provider configuration is invalid")

    if provider == "disabled":
        raise HTTPException(503, "Email delivery is disabled")

    # SMTP is preferred automatically when configured. Selecting SMTP explicitly
    # prevents any fallback to the Emergent integration or its credit system.
    if provider == "smtp" or (provider == "auto" and _smtp_configured()):
        return await asyncio.to_thread(
            _send_smtp_sync,
            to=to,
            subject=subject,
            html=html,
            idempotency_key=idempotency_key,
        )

    if provider == "smtp":
        raise HTTPException(503, "SMTP email is not configured")

    if provider == "emergent" or provider == "auto":
        key = os.environ.get("EMERGENT_EMAIL_KEY")
        if not key:
            raise HTTPException(503, "Email is not configured yet")
        email_base = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
        payload = {"to": to, "subject": subject, "html": html, "from_name": EMAIL_FROM_NAME}
        if EMAIL_REPLY_TO:
            payload["contact_email"] = EMAIL_REPLY_TO
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{email_base.rstrip('/')}/api/v1/email/send",
                headers={"X-Email-Key": key},
                json=payload,
            )
        if resp.status_code == 202:
            return resp.json().get("id", "")
        try:
            err = resp.json()
        except ValueError:
            err = {}
        if err.get("code") in BILLING_CODES:
            logger.warning("Legacy email integration paused: %s", err.get("code"))
            raise HTTPException(503, "Email is temporarily unavailable")
        if resp.status_code == 422:
            logger.warning("Legacy email rejected: %s", err.get("error") or resp.text[:200])
            raise HTTPException(422, "This email could not be sent")
        if resp.status_code == 429:
            raise HTTPException(429, "Too many emails, try again in a few minutes")
        logger.error("Legacy email send failed: %s", resp.status_code)
        raise HTTPException(502, "Failed to send email")

    raise HTTPException(503, "Email provider is not configured")
