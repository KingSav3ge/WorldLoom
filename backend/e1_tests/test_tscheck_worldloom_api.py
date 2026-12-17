import json
import httpx
from conftest import API, T, new_user


def test_api_name_status_openapi():
    assert httpx.get(f"{API}/", timeout=T).json()["app"] == "WorldLoom"
    h, _ = new_user("wlapi")
    st = httpx.get(f"{API}/ww/status", headers=h, timeout=T).json()
    assert st["build"]["edition"] == json.loads(open("/app/worldward/VERSION.json").read())["version"], st.get("build")
    assert st["refresh"]["state"] in ("current", "updated"), st["refresh"]
    paths = httpx.get(f"{API}/openapi.json", timeout=T).json()["paths"]
    for p in ("/api/ww/status", "/api/ww/campaigns/{cid}", "/api/ww/rise/create", "/api/ww/admin/sustained-play"):
        assert p in paths
