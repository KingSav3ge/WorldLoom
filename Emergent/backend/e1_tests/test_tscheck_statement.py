import httpx, datetime, pytest
from conftest import API, T


def test_statement_names(admin):
    months = httpx.get(f"{API}/creators/statements", headers=admin, timeout=T).json()
    if not months:
        pytest.skip("no creator activity for admin; cannot download a statement without touching store config")
    m = months[0]["month"]
    for fmt in ("csv", "pdf"):
        r = httpx.get(f"{API}/creators/statements/{m}.{fmt}", headers=admin, timeout=T)
        assert r.status_code == 200, r.text[:300]
        cd = r.headers.get("content-disposition", "")
        assert f"worldloom-creator-statement-{m}.{fmt}" in cd, cd
        if fmt == "csv":
            assert "WorldLoom" in r.text and "WorldWard" not in r.text, r.text[:200]
        else:
            assert r.content[:4] == b"%PDF"
