"""Password hashing: argon2id, with verification of legacy bcrypt hashes."""
import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_ph = PasswordHasher()  # argon2id, library defaults (RFC 9106 low-memory profile)

MIN_LENGTH = 8  # NIST SP 800-63B minimum; existing accounts/tests use 9+
MAX_LENGTH = 256  # bounds hashing cost; bcrypt also truncates at 72 bytes


def policy_error(password: str):
    """Return a user-facing reason the password is unacceptable, or None."""
    if not password or len(password) < MIN_LENGTH:
        return f"Password must be at least {MIN_LENGTH} characters"
    if len(password) > MAX_LENGTH:
        return f"Password must be at most {MAX_LENGTH} characters"
    if password.strip() == "" or len(set(password)) < 4:
        return "Password is too simple"
    return None


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify(password: str, stored: str) -> tuple:
    """Return (ok, needs_rehash). Accepts argon2id and legacy bcrypt hashes."""
    if not stored or not password:
        return False, False
    if stored.startswith("$argon2"):
        try:
            _ph.verify(stored, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False, False
        return True, _ph.check_needs_rehash(stored)
    if stored.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            ok = bcrypt.checkpw(password.encode("utf-8"), stored.encode("utf-8"))
        except ValueError:
            return False, False
        return ok, ok
    return False, False
