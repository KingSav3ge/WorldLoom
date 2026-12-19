"""Access-token signing for S!gnT!de.

With SIGNTIDE_SIGNING_KEY set (an EC P-256 private key in PEM, from the environment
only), access tokens are signed ES256 and the public half is published as a JWKS, so
the studio site and any other T!DEMarch service can check a token without holding a
secret. Without it, tokens are signed HS256 with JWT_SECRET exactly as before.

HS256 tokens stay accepted after the switch, so nobody is signed out by it; they are
only ever checked against JWT_SECRET, and ES256 tokens only against the public key.
"""
import base64
import hashlib
import os
from functools import lru_cache

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


@lru_cache(maxsize=2)
def _load(pem: str):
    key = serialization.load_pem_private_key(pem.encode("utf-8"), password=None)
    if not isinstance(key, ec.EllipticCurvePrivateKey) or not isinstance(key.curve, ec.SECP256R1):
        raise ValueError("SIGNTIDE_SIGNING_KEY must be an EC P-256 private key")
    public = key.public_key()
    der = public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    kid = base64.urlsafe_b64encode(hashlib.sha256(der).digest())[:16].decode("ascii")
    return key, public, kid


def _signing():
    """(private, public, kid), or None while no signing key is configured."""
    pem = os.environ.get("SIGNTIDE_SIGNING_KEY") or ""
    # Hosting panels often store a PEM on one line with literal \n.
    return _load(pem.replace("\\n", "\n").strip()) if pem.strip() else None


def _b64(number: int) -> str:
    return base64.urlsafe_b64encode(number.to_bytes(32, "big")).rstrip(b"=").decode("ascii")


def jwks() -> dict:
    signing = _signing()
    if not signing:
        return {"keys": []}
    numbers = signing[1].public_numbers()
    return {"keys": [{"kty": "EC", "crv": "P-256", "use": "sig", "alg": "ES256", "kid": signing[2],
                      "x": _b64(numbers.x), "y": _b64(numbers.y)}]}


def encode(payload: dict) -> str:
    signing = _signing()
    issuer = os.environ.get("SIGNTIDE_ISSUER")
    if issuer:
        payload = {**payload, "iss": issuer}
    if signing:
        return jwt.encode(payload, signing[0], algorithm="ES256", headers={"kid": signing[2]})
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm="HS256")


def decode(token: str) -> dict:
    """Return the claims or raise jwt.InvalidTokenError. The algorithm picks the key, never the reverse."""
    alg = jwt.get_unverified_header(token).get("alg")
    signing = _signing()
    if alg == "ES256" and signing:
        return jwt.decode(token, signing[1], algorithms=["ES256"])
    if alg == "HS256":
        return jwt.decode(token, os.environ["JWT_SECRET"], algorithms=["HS256"])
    raise jwt.InvalidTokenError("unsupported token")
