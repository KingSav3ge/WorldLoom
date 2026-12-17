# Iteration 19: set/reset the fake newer main edition hook via API (JRN-131 player-no-banner check). Usage: python iter19_hook.py on|off
import os, sys, requests
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
tok = requests.post(f"{API}/auth/login", json={"email": "admin", "password": os.environ["ADMIN_PASSWORD"]}, timeout=30).json()["token"]
h = {"Authorization": f"Bearer {tok}"}
on = sys.argv[1] == "on"
r = requests.put(f"{API}/ww/admin/engine-update/hooks", headers=h, json={"fake_main_edition": "3.5.9.10" if on else None, "force_fail": False, "fake_expired": False}, timeout=30)
print("hooks", r.status_code, r.json()["hooks"])
c = requests.post(f"{API}/ww/admin/engine-update/check", headers=h, timeout=60).json()
print("check", c["check"]["status"], c["banner"])
