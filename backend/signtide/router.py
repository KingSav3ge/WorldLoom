"""HTTP routes for S!gnT!de: /api/signtide/*.

Refresh tokens travel in the httpOnly cookie "signtide_refresh" (web, studio) or
in the JSON body (mobile, windows), never in a URL.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from . import account, keys, service, tokens

router = APIRouter(prefix="/api/signtide", tags=["signtide"])
REFRESH_COOKIE = "signtide_refresh"


def _db():
    from db import db  # late import: keeps the package importable in tests
    return db


async def _mailer(to, subject, html, kind):
    import emails
    await emails.send_email(to=to, subject=subject, html=html, kind=kind)


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(REFRESH_COOKIE, token, httponly=True, secure=True, samesite="lax",
                        max_age=tokens.REFRESH_DAYS * 24 * 3600, path="/api/signtide")


def _presented(request: Request, body_token: Optional[str]) -> str:
    return body_token or request.cookies.get(REFRESH_COOKIE) or ""


class RefreshIn(BaseModel):
    refresh_token: Optional[str] = None


class TokenIn(BaseModel):
    token: str


class EmailIn(BaseModel):
    email: str


class ResetIn(BaseModel):
    token: str
    new_password: str


class DeleteIn(BaseModel):
    password: Optional[str] = None
    confirm_email: Optional[str] = None


@router.post("/token/refresh")
async def refresh(request: Request, response: Response, body: RefreshIn = RefreshIn()):
    import auth
    result = await tokens.rotate(_db(), _presented(request, body.refresh_token))
    if not result:
        response.delete_cookie(REFRESH_COOKIE, path="/api/signtide")
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    user_id, new_refresh = result
    user = await _db().users.find_one({"user_id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")
    access = auth.create_access_token(user_id, user.get("email") or "", user.get("token_version", 0))
    if body.refresh_token is None:
        # Browser: both tokens stay in httpOnly cookies, out of reach of page scripts.
        set_refresh_cookie(response, new_refresh)
        auth.set_access_cookie(response, access)
        return {"user": auth._public_user(user)}
    return {"token": access, "refresh_token": new_refresh, "user": auth._public_user(user)}


@router.post("/signout")
async def signout(request: Request, response: Response, body: RefreshIn = RefreshIn()):
    await tokens.revoke(_db(), _presented(request, body.refresh_token))
    response.delete_cookie(REFRESH_COOKIE, path="/api/signtide")
    return {"ok": True}


@router.get("/jwks.json")
async def jwks():
    """Public keys for checking access tokens. Empty until SIGNTIDE_SIGNING_KEY is set."""
    return keys.jwks()


@router.get("/sessions")
async def sessions(request: Request):
    import auth
    user = await auth.get_current_user(request)
    return {"sessions": await tokens.list_sessions(_db(), user["user_id"], request.cookies.get(REFRESH_COOKIE, ""))}


@router.post("/signout-everywhere")
async def signout_everywhere(request: Request, response: Response):
    import auth
    user = await auth.get_current_user(request)
    await service.sign_out_everywhere(_db(), user["user_id"], "signout_everywhere")
    response.delete_cookie(REFRESH_COOKIE, path="/api/signtide")
    response.delete_cookie("access_token", path="/", secure=True, samesite="lax")
    response.delete_cookie("session_token", path="/", secure=True, samesite="lax")
    return {"ok": True}


@router.get("/account/export")
async def account_export(request: Request, response: Response):
    import auth
    user = await auth.get_current_user(request)
    response.headers["Content-Disposition"] = 'attachment; filename="worldloom-my-data.json"'
    response.headers["Cache-Control"] = "no-store"
    return await account.export_account(_db(), user["user_id"])


@router.post("/account/delete")
async def account_delete(body: DeleteIn, request: Request, response: Response):
    import auth
    user = await _db().users.find_one({"user_id": (await auth.get_current_user(request))["user_id"]}, {"_id": 0})
    if not account.confirmed(user, body.password, body.confirm_email):
        raise HTTPException(status_code=403, detail="That did not match this account. Nothing was deleted.")
    blocker = await account.deletion_blocker(_db(), user)
    if blocker:
        raise HTTPException(status_code=409, detail=blocker)
    await account.delete_account(_db(), user)
    response.delete_cookie(REFRESH_COOKIE, path="/api/signtide")
    response.delete_cookie("access_token", path="/", secure=True, samesite="lax")
    response.delete_cookie("session_token", path="/", secure=True, samesite="lax")
    return {"ok": True}


@router.post("/email/verify")
async def verify_email(body: TokenIn):
    if not await service.verify_email(_db(), body.token):
        raise HTTPException(status_code=400, detail="This link is invalid or has expired")
    return {"ok": True}


@router.post("/email/resend")
async def resend(body: EmailIn):
    await service.resend_verification(_db(), _mailer, body.email)
    return {"ok": True}  # same answer whether or not the address has an account


@router.post("/password/forgot")
async def forgot(body: EmailIn):
    await service.request_password_reset(_db(), _mailer, body.email)
    return {"ok": True}


@router.post("/password/reset")
async def reset(body: ResetIn):
    ok, err = await service.reset_password(_db(), body.token, body.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    return {"ok": True}
