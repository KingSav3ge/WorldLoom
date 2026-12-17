import os, requests, json
B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
s = requests.Session()
r = s.get(f"{B}/api/"); print("root", r.status_code, r.json())
o = s.get(f"{B}/api/openapi.json").json()
print("title", o["info"]["title"], "ww paths", len([p for p in o["paths"] if p.startswith("/api/ww/")]))
for p in ["/worldloom-icon-192.png", "/favicon-32.png", "/favicon-16.png", "/favicon.ico", "/apple-touch-icon.png"]:
    x = s.get(B + p); print(p, x.status_code, x.headers.get("content-type"), len(x.content))
t = s.post(f"{B}/api/auth/login", json={"email": "player.test@worldloom.app", "password": "Passw0rd!"}).json()
tok = t.get("token") or t.get("access_token"); s.headers["Authorization"] = f"Bearer {tok}"
for cid in ["65d6c21abfe57af1e0243714dad0a7ae", "7aa744a2e4a6667f0b1a948d22d0ff43", "ae8ccb375527412e671f26e1b979dd47"]:
    r = s.get(f"{B}/api/ww/campaigns/{cid}"); d = r.json()
    hh = d.get("household"); view = d.get("view") or {}
    st = (view.get("settlement") or {})
    print(cid, r.status_code, "household" in d, json.dumps(hh)[:400] if hh else hh)
    print("  equal view.settlement.household:", hh == st.get("household"), "provision", st.get("provision"))
    recs = st.get("receipts") or []
    print("  receipts", len(recs), "with lines", sum(1 for x in recs if x.get("lines")))
    for x in recs:
        if x.get("lines"): print("   ", json.dumps(x)[:300])
