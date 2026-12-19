# JRN-95 / REQ-100..101: a creator downloads a monthly statement as CSV and PDF; files are named
# worldloom-creator-statement-<month>.<ext> and the heading says "WorldLoom creator statement".
# Uses a synthetic TEST_ creator and sale (no Stripe call); cleaned up softly afterwards.
import base64
import os
import re
import uuid
import zlib
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv
from pymongo import MongoClient

from test_worldward_engine import API, T, hdr

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
MONTH = "2026-11"


def _pdf_text(data: bytes) -> str:
    out = []
    for raw in re.findall(rb"stream\r?\n(.*?)endstream", data, re.S):
        raw = raw.strip()
        if raw.endswith(b"~>"):  # reportlab: /ASCII85Decode then /FlateDecode
            raw = base64.a85decode(raw.removeprefix(b"<~").removesuffix(b"~>"))
        try:
            out.append(zlib.decompress(raw).decode("latin-1"))
        except zlib.error:
            out.append(raw.decode("latin-1"))
    return "".join(out)


def test_creator_statement_downloads():
    tag = uuid.uuid4().hex[:8]
    r = requests.post(f"{API}/auth/register", json={"email": f"test_stmt_{tag}@example.com", "password": "Passw0rd!!",
                                                     "name": f"TEST_creator_{tag}"}, timeout=T)
    assert r.status_code in (200, 201), r.text
    h = hdr(r.json()["token"])
    uid = requests.get(f"{API}/auth/me", headers=h, timeout=T).json()["user_id"]
    acct, item, sid = f"acct_TEST_{tag}", f"TEST_item_{tag}", f"cs_test_TEST_stmt_{tag}"
    now = datetime.now(timezone.utc).isoformat()
    DB.creators.insert_one({"user_id": uid, "mode": "test", "account_id": acct, "created_at": now})
    DB.item_creators.insert_one({"item_id": item, "creator_user_id": uid, "created_at": now, "removed_at": None})
    DB.payment_transactions.insert_one({"session_id": sid, "user_id": "user_TEST_buyer", "item_id": item, "title": "TEST_Statement Item",
                                        "amount": 10.0, "amount_total": 10.0, "payment_status": "paid", "status": "completed",
                                        "creator_account": acct, "created_at": f"{MONTH}-15T10:00:00+00:00", "updated_at": now})
    try:
        st = requests.get(f"{API}/creators/statements", headers=h, timeout=T).json()
        nov = next(m for m in st if m["month"] == MONTH)
        assert nov["gross"] == 10.0 and nov["share"] == 8.0
        c = requests.get(f"{API}/creators/statements/{MONTH}.csv", headers=h, timeout=T)
        assert c.status_code == 200 and "text/csv" in c.headers["content-type"]
        assert f'filename="worldloom-creator-statement-{MONTH}.csv"' in c.headers["content-disposition"]
        lines = c.text.splitlines()
        assert lines[0].startswith(f"WorldLoom creator statement,{MONTH}")
        assert lines[1].startswith("type,date,item") and "10.00" in c.text and "8.00" in c.text
        p = requests.get(f"{API}/creators/statements/{MONTH}.pdf", headers=h, timeout=T)
        assert p.status_code == 200 and p.content[:4] == b"%PDF"
        assert f'filename="worldloom-creator-statement-{MONTH}.pdf"' in p.headers["content-disposition"]
        text = _pdf_text(p.content)
        assert "WorldLoom creator statement" in text and "T!DEMarch Studios" in text
        assert "WorldWard" not in text and "WorldWard" not in c.text
    finally:  # soft clean-up: the item is unassigned, the synthetic records are marked removed
        DB.item_creators.update_many({"item_id": item}, {"$set": {"removed_at": now}})
        DB.payment_transactions.update_many({"session_id": sid}, {"$set": {"payment_status": "TEST_removed", "removed_at": now}})
        DB.creators.update_many({"account_id": acct}, {"$set": {"removed_at": now}})
    assert requests.get(f"{API}/creators/statements", headers=h, timeout=T).json() == []
