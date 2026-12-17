"""Pure helpers for admin session validation and safe CSV export."""


def session_is_valid(expires_at: float | None, now: float) -> bool:
    return expires_at is not None and expires_at > now


def safe_csv_cell(value) -> str:
    text = "" if value is None else str(value)
    if text.lstrip().startswith(("=", "+", "-", "@", chr(9), chr(13))):
        return "'" + text
    return text


def hash_admin_token(token: str) -> str:
    import hashlib
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
