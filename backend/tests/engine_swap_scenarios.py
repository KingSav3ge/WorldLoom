# Zero-downtime engine switch (F-7, Q-4), run in its own process on spare ports with a temporary tree and saves.
# Prints one JSON line. Used by test_engine_swap.py.
import asyncio
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="ww_swap_"))
shutil.copytree("/app/worldward", TMP / "worldward", symlinks=True)
os.environ.update(WORLDWARD_ROOT=str(TMP / "worldward"), WORLDWARD_PORT="8865", WORLDWARD_SAVES=str(TMP / "data" / "saves"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import worldward as ww  # noqa: E402


async def poll(stats, stop):
    while not stop.is_set():
        try:
            await ww.host("campaigns")
            stats["ok"] += 1
        except Exception as e:  # any failed request during a switch is a regression
            stats["failed"].append(repr(e)[:120])
        stats["ports"].add(ww._state["port"])
        await asyncio.sleep(0.5)


async def switch(tree, label):
    stats, stop = {"ok": 0, "failed": [], "ports": set()}, asyncio.Event()
    task = asyncio.create_task(poll(stats, stop))
    await asyncio.sleep(1)
    ok = await ww.switch_engine(tree, label)
    await asyncio.sleep(1.5)
    stop.set()
    await task
    return ok, {**stats, "ports": sorted(stats["ports"])}


async def main():
    out = {}
    try:
        await ww.ensure_host()
        out["start_port"] = ww._state["port"]
        out["started"] = bool(await ww._probe())
        ok, stats = await switch(TMP / "worldward", "test tree")
        out["good"] = {"switched": ok, "port": ww._state["port"], "old_stopped": not ww._host_pids(8865) and not await ww._probe(8865),
                       "new_serves": bool(await ww._probe(8866)), "saved_port": ww.ACTIVE_PORT.read_text(), **stats}
        broken = TMP / "broken"
        shutil.copytree(TMP / "worldward", broken, symlinks=True)
        with open(broken / "WorldWard" / "server.py", "a") as f:
            f.write("\n# changed after vendoring: the host refuses to start\n")
        ok, stats = await switch(broken, "broken tree")
        out["broken"] = {"switched": ok, "port": ww._state["port"], "old_serves": bool(await ww._probe(8866)),
                         "trial_stopped": not ww._host_pids(8865), "status": ww.refresh_status().get("state"), **stats}
    finally:
        await ww._stop(8865)
        await ww._stop(8866)
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps(out))


asyncio.run(main())
