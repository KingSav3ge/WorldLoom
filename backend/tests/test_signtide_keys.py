"""S!gnT!de access-token signing: HS256 by default, ES256 with a published JWKS once a key is set.

Run: cd backend && python -m pytest -n 0 tests/test_signtide_keys.py
"""
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from signtide import keys


def pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-of-a-sensible-length-0123456789")
    monkeypatch.delenv("SIGNTIDE_SIGNING_KEY", raising=False)
    monkeypatch.delenv("SIGNTIDE_ISSUER", raising=False)
    return monkeypatch


def test_without_a_key_tokens_are_hs256_as_before(env):
    token = keys.encode({"sub": "user_1"})
    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    assert keys.decode(token)["sub"] == "user_1"
    assert keys.jwks() == {"keys": []}


def test_with_a_key_tokens_are_es256_and_check_against_the_jwks(env):
    env.setenv("SIGNTIDE_SIGNING_KEY", pem(ec.generate_private_key(ec.SECP256R1())).replace("\n", "\\n"))  # one-line form
    env.setenv("SIGNTIDE_ISSUER", "https://signtide.example")
    token = keys.encode({"sub": "user_1"})
    header = jwt.get_unverified_header(token)
    published = keys.jwks()["keys"]
    assert header["alg"] == "ES256" and [k["kid"] for k in published] == [header["kid"]]
    assert "d" not in published[0]   # the private part is never published
    # What another service does: check with the published key only.
    claims = jwt.decode(token, jwt.PyJWK(published[0]).key, algorithms=["ES256"], issuer="https://signtide.example")
    assert claims["sub"] == "user_1" and keys.decode(token)["sub"] == "user_1"


def test_older_hs256_tokens_still_work_after_the_switch(env):
    old = keys.encode({"sub": "user_1"})
    env.setenv("SIGNTIDE_SIGNING_KEY", pem(ec.generate_private_key(ec.SECP256R1())))
    assert keys.decode(old)["sub"] == "user_1"


def test_forgeries_are_refused(env):
    env.setenv("SIGNTIDE_SIGNING_KEY", pem(ec.generate_private_key(ec.SECP256R1())))
    other = jwt.encode({"sub": "admin"}, ec.generate_private_key(ec.SECP256R1()), algorithm="ES256")
    wrong_secret = jwt.encode({"sub": "admin"}, "another-secret-of-a-sensible-length-0123456789", algorithm="HS256")
    unsigned = jwt.encode({"sub": "admin"}, None, algorithm="none")
    for forged in (other, wrong_secret, unsigned, "not-a-token"):
        with pytest.raises(jwt.InvalidTokenError):
            keys.decode(forged)


def test_es256_token_is_refused_when_no_key_is_configured(env):
    token = jwt.encode({"sub": "admin"}, ec.generate_private_key(ec.SECP256R1()), algorithm="ES256")
    with pytest.raises(jwt.InvalidTokenError):
        keys.decode(token)


def test_wrong_kind_of_key_is_refused(env):
    env.setenv("SIGNTIDE_SIGNING_KEY", pem(rsa.generate_private_key(public_exponent=65537, key_size=2048)))
    with pytest.raises(ValueError):
        keys.encode({"sub": "user_1"})
