"""Engine update notice (F-43, F-44): a check on backend start and daily (check only, never a swap: REQ-160), a read-only check of main's VERSION.json on KingSav3ge/WorldLoom through
the owner's GitHub connection, an admin-only banner when main is newer, and "Update now", which runs the existing
safe refresh (trial host, same-campaign check, zero-downtime swap; the old engine keeps serving on any failure).
"""
import asyncio
import json
import re

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

import auth
import emails
import github_conn
import worldward
from db import db, now_iso

router = APIRouter(prefix="/api/ww/admin/engine-update")
cron = APIRouter(prefix="/api/cron")
_task: dict = {"update": None}


def _admin(user: dict):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admins only")


def _edition(v) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(v or "")))


def running_edition() -> Optional[str]:
    try:
        return json.loads((worldward.ROOT / "VERSION.json").read_text())["version"]
    except (OSError, ValueError, KeyError):
        return (worldward._state.get("build") or {}).get("edition")


async def _doc(key: str) -> dict:
    return await db.engine_update.find_one({"key": key}, {"_id": 0}) or {}


async def _save(key: str, fields: dict):
    await db.engine_update.update_one({"key": key}, {"$set": {"key": key, **fields}}, upsert=True)


async def run_check(trigger: str) -> dict:
    """Read main's edition (read-only) and record the result; a failure records its reason and changes nothing."""
    hooks = await _doc("hooks")
    running = running_edition()
    out = {"checked_at": now_iso(), "trigger": trigger, "running_edition": running, "main_edition": None, "reason": None}
    try:
        r = await github_conn.get(f"/repos/{github_conn.REPO}/contents/VERSION.json", expired_hook=bool(hooks.get("fake_expired")), ref="main")
        if r.status_code != 200:
            raise github_conn.GitHubUnavailable({404: "VERSION.json was not found on main", 403: "GitHub refused the request (403)",
                                                 429: "GitHub rate limit; try again later"}.get(r.status_code, f"GitHub answered {r.status_code}"))
        try:
            main = r.json()["version"]
        except (ValueError, KeyError, TypeError):
            raise github_conn.GitHubUnavailable("main's VERSION.json could not be read")
        out["main_edition"] = hooks.get("fake_main_edition") or main
        out["status"] = "update_available" if _edition(out["main_edition"]) > _edition(running) else "up_to_date"
    except github_conn.GitHubUnavailable as e:
        out.update(status="failed", reason=e.reason)
    await _save("check", out)
    if trigger == "startup":
        await _save("startup", {"checked_at": out["checked_at"], "status": out["status"], "running_edition": running})
    return out


async def _run_update(before: Optional[str]):
    await worldward.refresh_engine(force=True)
    st = worldward.refresh_status()
    after = running_edition()
    ok = st.get("state") in ("updated", "current")
    if ok:  # the faked newer main (test hook) stands for the edition this update applied
        await db.engine_update.update_one({"key": "hooks"}, {"$set": {"fake_main_edition": None}})
    await _save("update", {"status": "succeeded" if ok else "failed", "finished_at": now_iso(), "from_edition": before,
                           "to_edition": after, "reason": None if ok else st.get("detail") or "the refresh did not finish"})
    await run_check("after update")


def _updating() -> bool:
    return bool((_task["update"] and not _task["update"].done()) or worldward._refresh_lock.locked())


def _banner(check: dict) -> dict:
    show = check.get("status") == "update_available"
    return {"show": show, "text": f"WorldLoom {check['main_edition']} is available (running {check['running_edition']})" if show else None}


async def _state() -> dict:
    check, update, hooks = await _doc("check"), await _doc("update"), await _doc("hooks")
    if _updating():
        update = {**update, "status": "running"}
    return {"running_edition": running_edition(), "check": check or None, "update": update or None,
            "banner": _banner(check), "updating": _updating(),
            "hooks": {k: hooks.get(k) for k in ("fake_main_edition", "force_fail", "fake_expired")}}


@router.get("")
async def state(user: dict = Depends(auth.get_current_user)):
    _admin(user)
    return await _state()


@router.post("/check")
async def check_now(user: dict = Depends(auth.get_current_user)):
    _admin(user)
    await run_check("admin")
    return await _state()


@router.post("/update")
async def update_now(user: dict = Depends(auth.get_current_user)):
    """Single flight: while an update (or any engine refresh) runs, a second request starts nothing."""
    _admin(user)
    if _updating():
        return {**await _state(), "started": False, "detail": "An update is already running"}
    before = running_edition()
    await _save("update", {"status": "running", "started_at": now_iso(), "from_edition": before, "to_edition": None,
                           "reason": None, "finished_at": None, "by": user["user_id"]})
    worldward._write_status("refreshing", "updating to the newest WorldLoom main")
    _task["update"] = asyncio.create_task(_run_update(before))
    return {**await _state(), "started": True}


class HooksIn(BaseModel):
    fake_main_edition: Optional[str] = None
    force_fail: bool = False
    fake_expired: bool = False


@router.put("/hooks")
async def set_hooks(body: HooksIn, user: dict = Depends(auth.get_current_user)):
    """Admin test hooks: fake a newer main edition, force the update to fail, fake an expired GitHub connection."""
    _admin(user)
    fake = (body.fake_main_edition or "").strip() or None
    if fake and not re.fullmatch(r"\d+(\.\d+){1,5}", fake):
        raise HTTPException(status_code=400, detail="Use an edition such as 3.5.9.10")
    await _save("hooks", {"fake_main_edition": fake, "force_fail": body.force_fail, "fake_expired": body.fake_expired})
    return await _state()


@cron.post("/engine-check")
async def cron_engine_check(request: Request, tasks: BackgroundTasks):
    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    if not await emails._accept_cron(request, "engine-check"):
        return {"accepted": True, "duplicate": True}
    tasks.add_task(run_check, "daily")
    return {"accepted": True}

