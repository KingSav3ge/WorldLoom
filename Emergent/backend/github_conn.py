"""Read-only GitHub access through the owner's Emergent GitHub connection (GITHUB_CONNECTION_ID).

The access token is fetched at run time from Emergent's access-token endpoint and kept in this process's memory
only: never in files, logs, Mongo, git config or API responses. Nothing here writes to GitHub.
"""
import base64
import os

import httpx

PROXY = os.environ.get("INTEGRATION_PROXY_URL") or "https://integrations.emergentagent.com"
REPO = "KingSav3ge/WorldLoom"
REPO_URL = f"https://github.com/{REPO}.git"
REASONS = {409: "the GitHub connection has expired; reconnect GitHub", 404: "the GitHub connection was not found",
           429: "too many requests to the connection service; try again later",
           502: "the connection service is unavailable", 503: "the connection service is unavailable"}
_mem = {"token": None}


class GitHubUnavailable(Exception):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)


async def token(refresh: bool = False, expired_hook: bool = False) -> str:
    if expired_hook:
        _mem["token"] = None
        raise GitHubUnavailable("connection_expired: the GitHub connection has expired (admin test hook)")
    if _mem["token"] and not refresh:
        return _mem["token"]
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(f"{PROXY}/connectors/v2/access-token", json={"connection_id": os.environ["GITHUB_CONNECTION_ID"]},
                             headers={"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}"})
    except httpx.HTTPError as e:
        raise GitHubUnavailable(f"the connection service could not be reached ({type(e).__name__})")
    if r.status_code != 200:
        code = ""
        try:
            code = r.json().get("code") or r.json().get("error") or ""
        except ValueError:
            pass
        raise GitHubUnavailable(f"{code or r.status_code}: {REASONS.get(r.status_code, f'the connection service answered {r.status_code}')}")
    tok = (r.json() or {}).get("access_token")
    if not tok:
        raise GitHubUnavailable("the connection service returned no token")
    _mem["token"] = tok
    return tok


async def get(path: str, expired_hook: bool = False, **params) -> httpx.Response:
    """GET on the GitHub REST API (read-only); a 401 fetches a fresh token once."""
    for attempt in (0, 1):
        tok = await token(refresh=attempt == 1, expired_hook=expired_hook)
        try:
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.get(f"https://api.github.com{path}", params=params or None, headers={
                    "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28"})
        except httpx.HTTPError as e:
            raise GitHubUnavailable(f"GitHub could not be reached ({type(e).__name__})")
        if r.status_code == 401 and not attempt:
            continue
        return r
    return r


async def git_auth_header(expired_hook: bool = False) -> str:
    """The http.extraHeader value for one git fetch; the caller passes it on the git command line only."""
    tok = await token(refresh=True, expired_hook=expired_hook)  # fresh for each fetch
    return "Authorization: Basic " + base64.b64encode(f"x-access-token:{tok}".encode()).decode()
