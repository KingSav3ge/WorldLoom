import httpx
from conftest import API, T, mdb, PLAN, new_user


def test_store_stripe_only_and_simulated_410():
    h, uid = new_user("checkout")
    items = httpx.get(f"{API}/store/items", headers=h, timeout=T).json()
    assert items["stripe_configured"] is True and items["providers"] == []
    mdb.entitlements.insert_one({"user_id": uid, "item_id": PLAN, "kind": "subscription", "provider": "stripe",
                                 "subscription_id": "sub_tscheck_keep", "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False})
    try:
        before = mdb.entitlements.find_one({"user_id": uid}, {"_id": 0})
        r = httpx.post(f"{API}/store/checkout", headers=h, json={"item_id": PLAN, "provider": "paypal"}, timeout=T)
        assert r.status_code == 410 and "retired" in r.json()["detail"]
        assert mdb.entitlements.find_one({"user_id": uid}, {"_id": 0}) == before
    finally:
        mdb.entitlements.delete_many({"user_id": uid})
