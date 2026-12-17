#!/bin/sh
# Stage the newest KingSav3ge/WorldLoom main (WorldLoom joined product; repository renamed from WorldWard) for the backend (worldward.refresh_engine).
# The new copy is verified by the official checks and a trial host start on a copy of the saves,
# then left in $DATA/stage/worldward with state "staged". The backend starts it on the second port,
# switches over and only then stops the old host. On any failure the running engine stays.
# WORLDWARD_REFRESH_FORCE=1 re-stages main even when it is already running (zero-downtime check).
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${WORLDWARD_DATA:-/app/worldward_data}"
CHECKOUT="${WORLDWARD_CHECKOUT:-/app/upstream_ww/WorldWard}"
STAGE="$DATA/stage"
STATUS="$DATA/refresh_status.json"
mkdir -p "$DATA"
status() { printf '{"state": "%s", "detail": "%s", "checked_at": "%s"}\n' "$1" "$2" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$STATUS"; }

REPO_URL="https://github.com/KingSav3ge/WorldLoom.git"
# WORLDWARD_GIT_AUTH is set by the backend for this run only (a token from the owner's GitHub connection). It is
# given to git as a -c option on the command line, so it never reaches .git/config or any file, and is unset after.
GIT_AUTH="${WORLDWARD_GIT_AUTH:-}"
unset WORLDWARD_GIT_AUTH
git_net() { if [ -n "$GIT_AUTH" ]; then git -c "http.extraHeader=$GIT_AUTH" "$@"; else git "$@"; fi; }
if [ ! -d "$CHECKOUT/.git" ]; then
  mkdir -p "$(dirname "$CHECKOUT")"
  git_net clone -q "$REPO_URL" "$CHECKOUT" || { GIT_AUTH=""; status failed "could not download main"; exit 0; }
fi
cd "$CHECKOUT" || exit 0
if [ -n "$GIT_AUTH" ]; then FETCH_FROM="$REPO_URL"; else FETCH_FROM=origin; fi
git_net fetch -q "$FETCH_FROM" +refs/heads/main:refs/remotes/origin/main
FETCHED=$?
GIT_AUTH=""
[ "$FETCHED" = 0 ] && git reset -q --hard origin/main && git clean -qfd || { status failed "could not fetch the newest main"; exit 0; }
if [ "${WORLDWARD_REFRESH_FAIL:-}" = "1" ]; then status failed "forced failure (admin test hook); the running engine stays"; exit 0; fi
HEAD_COMMIT="$(git rev-parse HEAD)"
# Keep the official release notes of each edition this app has run (Library "What's new" and archive).
keep_notes() {
  VER="$(python3 -c "import json;print(json.load(open('$CHECKOUT/VERSION.json'))['version'].replace('.', '_'))" 2>/dev/null)"
  mkdir -p "$APP_DIR/worldward_notes"
  [ -n "$VER" ] && cp "$CHECKOUT/docs/releases/CHANGES_$VER.md" "$APP_DIR/worldward_notes/" 2>/dev/null
  return 0
}
count_campaigns() { curl -sf -H "Host: 127.0.0.1:$1" "http://127.0.0.1:$1/api/campaigns" | python3 -c "import sys,json;print(len(json.load(sys.stdin).get('campaigns') or []))" 2>/dev/null; }
CURRENT="$(python3 -c "import json;print(json.load(open('$APP_DIR/worldward/VENDOR.json'))['source_commit'])" 2>/dev/null)"
if [ "$HEAD_COMMIT" = "$CURRENT" ] && [ "${WORLDWARD_REFRESH_FORCE:-}" != "1" ]; then keep_notes; status current "$HEAD_COMMIT"; exit 0; fi

rm -rf "$STAGE" && mkdir -p "$STAGE/scripts"
cp "$APP_DIR/scripts/vendor_fulcrum.py" "$APP_DIR/scripts/worldward_host.py" "$STAGE/scripts/"
# The official checks need Python 3.12+; use a managed interpreter when the system one is older.
PY="${WORLDWARD_PYTHON:-$(uv python find '>=3.12' 2>/dev/null || { uv python install -q 3.12 >/dev/null 2>&1 && uv python find '>=3.12'; })}"
[ -x "$PY" ] || PY=python3
if ! "$PY" -B "$STAGE/scripts/vendor_fulcrum.py" "$CHECKOUT" > "$DATA/refresh.log" 2>&1; then
  status failed "main $HEAD_COMMIT did not pass its own checks"; exit 0
fi
cp "$APP_DIR/scripts/worldward_host.py" "$STAGE/worldward/emergent_host.py"
TRIAL_PORT=8799
# The trial runs on a copy of the real saves, so the new engine must open every existing campaign.
mkdir -p "$STAGE/trial_saves"
SAVES_DIR="${WORLDWARD_SAVES:-$DATA/saves}"
[ -d "$SAVES_DIR" ] && cp -a "$SAVES_DIR/." "$STAGE/trial_saves/"
LIVE_COUNT="$(count_campaigns "${WORLDWARD_PORT:-8765}")"
cd "$STAGE/worldward" && WORLDWARD_PORT=$TRIAL_PORT WORLDWARD_SAVES="$STAGE/trial_saves" "$PY" -B emergent_host.py >> "$DATA/refresh.log" 2>&1 &
TRIAL_PID=$!
OK=""
for _ in $(seq 1 60); do
  sleep 2
  TRIAL_COUNT="$(count_campaigns $TRIAL_PORT)"
  if [ -n "$TRIAL_COUNT" ]; then OK=1; break; fi
done
kill "$TRIAL_PID" 2>/dev/null
cd "$APP_DIR"
if [ -z "$OK" ]; then status failed "main $HEAD_COMMIT did not start"; exit 0; fi
if [ -n "$LIVE_COUNT" ] && [ "$TRIAL_COUNT" != "$LIVE_COUNT" ]; then
  status failed "main $HEAD_COMMIT opened $TRIAL_COUNT of $LIVE_COUNT saved campaigns"; exit 0
fi
rm -rf "$STAGE/trial_saves"
status staged "$HEAD_COMMIT"
