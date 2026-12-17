"""Standard-library helpers for constructing outbound studio email."""
import hashlib
import re
from email.message import EmailMessage
from email.utils import formataddr
from html.parser import HTMLParser


_BLOCK_TAGS = {"address", "article", "blockquote", "br", "div", "h1", "h2", "h3", "h4", "li", "ol", "p", "section", "table", "tr", "ul"}


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() in _BLOCK_TAGS:
            self.parts.append("\n")


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    text = "".join(parser.parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]*\n[ \t]*\n+", "\n\n", text)
    return text.strip()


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
        message["Message-ID"] = f"<{digest}@{domain}>"
    message.set_content(html_to_text(html) or "Please view this email in an HTML-capable email client.")
    message.add_alternative(html, subtype="html")
    return message
