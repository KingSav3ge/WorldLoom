import httpx
from conftest import API, T, new_user, create_hyw, play_one


def test_share_404_in_trash_back_after_restore():
    h, _ = new_user("share")
    cid = create_hyw(h)
    play_one(h, cid)
    s = httpx.post(f"{API}/ww/campaigns/{cid}/shares", headers=h, json={"mode": "live"}, timeout=T).json()["share_id"]
    assert httpx.get(f"{API}/public/stories/{s}", timeout=T).status_code == 200
    assert httpx.get(f"{API}/s/{s}", timeout=T).status_code == 200
    assert httpx.post(f"{API}/ww/campaigns/{cid}/trash", headers=h, timeout=T).json()["status"] == "trashed"
    assert httpx.get(f"{API}/public/stories/{s}", timeout=T).status_code == 404
    assert httpx.get(f"{API}/s/{s}", timeout=T).status_code == 404
    assert httpx.post(f"{API}/ww/campaigns/{cid}/restore", headers=h, timeout=T).json()["status"] == "active"
    assert httpx.get(f"{API}/public/stories/{s}", timeout=T).status_code == 200
    assert httpx.get(f"{API}/s/{s}", timeout=T).status_code == 200
