# Iteration 19: engine update single flight (JRN-133) with force_fail on: two concurrent POSTs, only one starts.
import asyncio, os, httpx
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

async def main():
    async with httpx.AsyncClient(timeout=60) as c:
        tok = (await c.post(f"{API}/auth/login", json={"email": "admin", "password": os.environ["ADMIN_PASSWORD"]})).json()["token"]
        h = {"Authorization": f"Bearer {tok}"}
        st = (await c.get(f"{API}/ww/admin/engine-update", headers=h)).json()
        print("hooks:", st["hooks"], "updating:", st["updating"])
        assert st["hooks"]["force_fail"], "force_fail must be on for this check"
        rs = await asyncio.gather(*[c.post(f"{API}/ww/admin/engine-update/update", headers=h) for _ in range(3)])
        print("concurrent:", [(r.status_code, r.json().get("started"), r.json().get("detail")) for r in rs])
        for _ in range(30):
            await asyncio.sleep(2)
            st = (await c.get(f"{API}/ww/admin/engine-update", headers=h)).json()
            if not st["updating"]:
                break
        print("final update:", {k: st["update"].get(k) for k in ("status", "from_edition", "to_edition", "reason")})
        print("status ready:", (await c.get(f"{API}/ww/status")).json().get("ready"))

asyncio.run(main())
