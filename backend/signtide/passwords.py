"""Password hashing: argon2id, with verification of legacy bcrypt hashes."""
import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_ph = PasswordHasher()  # argon2id, library defaults (RFC 9106 low-memory profile)

MIN_LENGTH = 8
MAX_LENGTH = 256  # bounds hashing cost; bcrypt also truncates at 72 bytes
# Ian's rule of 17 December 2026. Shown as written on the sign-up and reset screens.
RULE = "Use at least 10 characters with a number and a symbol, or at least 8 characters with two numbers and two symbols"


def policy_error(password: str):
    """Return a user-facing reason the password is unacceptable, or None.

    Applies to new passwords only (sign-up and reset); existing passwords keep working.
    A symbol is anything that is not a letter, a digit or a space.
    """
    if not password or len(password) < MIN_LENGTH:
        return RULE
    if len(password) > MAX_LENGTH:
        return f"Password must be at most {MAX_LENGTH} characters"
    if len(set(password)) < 4:
        return "Password is too simple"
    digits = sum(c.isdigit() for c in password)
    symbols = sum(not c.isalnum() and not c.isspace() for c in password)
    if (len(password) >= 10 and digits >= 1 and symbols >= 1) or (digits >= 2 and symbols >= 2):
        return None
    return RULE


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
