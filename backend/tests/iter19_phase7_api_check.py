# Iteration 19 light API checks: People (JRN-120..124), household tour (JRN-127), engine-update auth (JRN-131).
import os, uuid, json, requests
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
T = 60

def login(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=T)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}

p = login("player.test@worldloom.app", "Passw0rd!")
r = requests.get(f"{API}/ww/campaigns/65d6c21abfe57af1e0243714dad0a7ae/people", headers=p, timeout=T)
print("rise people", r.status_code)
d = r.json()
print("note:", d["note"])
for x in d["people"]:
    print(" ", x["id"], x["name"], x["first_met"], x["line_count"], x["relationship"], [e["text"][:70] if e["text"] else None for e in x["entries"]][:6])
r = requests.get(f"{API}/ww/campaigns/ae8ccb375527412e671f26e1b979dd47/people", headers=p, timeout=T)
print("1415 people", r.status_code, [(x["id"], x["name"], x["first_met"]["how"]) for x in r.json().get("people", [])])
print("player tour", requests.get(f"{API}/ww/household-tour", headers=p, timeout=T).json())
print("player engine-update", requests.get(f"{API}/ww/admin/engine-update", headers=p, timeout=T).status_code)
print("player engine-update/update", requests.post(f"{API}/ww/admin/engine-update/update", headers=p, timeout=T).status_code)
email = f"test_it19_{uuid.uuid4().hex[:8]}@example.com"
r = requests.post(f"{API}/auth/register", json={"email": email, "password": "Passw0rd!!", "name": "TEST_it19"}, timeout=T)
h = {"Authorization": f"Bearer {r.json()['token']}"}
print("fresh other's people", requests.get(f"{API}/ww/campaigns/65d6c21abfe57af1e0243714dad0a7ae/people", headers=h, timeout=T).status_code)
print("fresh tour", requests.get(f"{API}/ww/household-tour", headers=h, timeout=T).json())
print("unauth people", requests.get(f"{API}/ww/campaigns/65d6c21abfe57af1e0243714dad0a7ae/people", timeout=T).status_code)
print("status", requests.get(f"{API}/ww/status", timeout=T).json())
