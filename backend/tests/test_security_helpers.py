from security_helpers import safe_csv_cell, session_is_valid


def test_admin_session_expires_at_boundary():
    assert session_is_valid(101.0, 100.0)
    assert not session_is_valid(100.0, 100.0)
    assert not session_is_valid(99.0, 100.0)
    assert not session_is_valid(None, 100.0)


def test_csv_formula_prefixes_are_neutralized():
    for value in ("=1+1", "+SUM(A1:A2)", "-1+2", "@SUM(A1)", chr(9) + "=1", chr(13) + "=1"):
        assert safe_csv_cell(value).startswith("'")


def test_csv_safe_values_are_preserved():
    assert safe_csv_cell("ian@example.com") == "ian@example.com"
    assert safe_csv_cell("Weaver Pass") == "Weaver Pass"
    assert safe_csv_cell(None) == ""


def test_admin_bearer_tokens_are_hashed_before_storage():
    from security_helpers import hash_admin_token

    token = "sensitive-bearer-token"
    digest = hash_admin_token(token)
    assert digest != token
    assert len(digest) == 64
    assert digest == hash_admin_token(token)
    assert digest != hash_admin_token("different-token")
