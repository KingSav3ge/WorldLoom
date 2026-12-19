# Iteration 19 fixture: a fresh TEST_ player with two new Rise games (household tour JRN-126..129 at 360px).
import json, sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests
from test_phase7 import new_rise, API, T, hdr

email = f"test_it19b_{uuid.uuid4().hex[:8]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_it19b"}, timeout=T)
h = hdr(r.json()["token"])
out = {"email": email, "cids": [new_rise(h, "TEST it19 Rise A"), new_rise(h, "TEST it19 Rise B")]}
Path("/tmp/it19_b.json").write_text(json.dumps(out))
print(out)
