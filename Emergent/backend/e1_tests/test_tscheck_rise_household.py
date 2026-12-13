import sys
from pathlib import Path
from dotenv import dotenv_values
sys.path.insert(0, "/app/backend")
from sustained_play import Journey
from conftest import login, API, T, view, play_one
import httpx

DAY = 86400
SAVES = ["7aa744a2e4a6667f0b1a948d22d0ff43", "ae8ccb375527412e671f26e1b979dd47"]


def test_rise_household_and_provision():
    j = Journey(dotenv_values("/app/backend/.env")["JOURNEY_API_URL"])
    j.register()
    cid = j.rise()
    data = j.ok("GET", f"/ww/campaigns/{cid}")
    sheet = data["household"]
    assert sheet["schema"] == "fulcrum-household-1"
    for s in ("health", "skills", "animals"):
        assert sheet["sections"][s]["available"] is False
    st = j.view(cid)["settlement"]
    print("elapsed", st["elapsed_seconds"], "provision", st["provision"])
    assert st["elapsed_seconds"] > DAY
    if st["provision"] is not None:
        assert DAY < st["provision"]["at"] <= st["elapsed_seconds"]


def test_old_saves_reopen():
    h = login("player.test@worldloom.app", "Passw0rd!")
    for cid in SAVES:
        v = view(h, cid)
        assert v["intent_control"]["capabilities"], cid
