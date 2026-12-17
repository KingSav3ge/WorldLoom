"""Standard-library helpers for constructing outbound studio email."""
import hashlib
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from html.parser import HTMLParser


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        text = data.strip()
        if text:
            self.parts.append(text)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return "\n\n".join(parser.parts)


def build_email_message(
    *,
    to: list[str],
    subject: str,
    html: str,
    from_name: str,
    from_email: str,
    reply_to: str | None = None,
    idempotency_key: str | None = None,
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((from_name, from_email))
    message["To"] = ", ".join(to)
    if reply_to:
        message["Reply-To"] = reply_to
    if idempotency_key:
        digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:24]
        domain = from_email.rsplit("@", 1)[-1]
        message["Message-ID"] = make_msgid(idstring=digest, domain=domain)
    message.set_content(html_to_text(html) or "Please view this email in an HTML-capable email client.")
    message.add_alternative(html, subtype="html")
    return message
