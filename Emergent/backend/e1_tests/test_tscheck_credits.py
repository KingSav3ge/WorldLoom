import httpx
from conftest import API, T


def test_credits():
    r = httpx.get(f"{API}/public/credits", timeout=T)
    assert r.status_code == 200
    libs = {x["name"]: x["licence"] for x in r.json()["libraries"]}
    assert libs.get("react") == "MIT" and len(libs) >= 20
    assert "Stripe" in " ".join(r.json()["services"])
