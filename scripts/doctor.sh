#!/usr/bin/env bash
# Health check for a dev setup (codespace or local). Checks each step in order and stops at the
# first problem, printing exactly which step failed and what to do. Prints "OK" when the whole
# path works: packages, database, API, web app, the API through the web app, and a real sign-in
# with the test account sent from the browser's address.
#
#   scripts/doctor.sh        (exit code 0 = OK, 1 = a step failed)
set -uo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

web_url="$(bash scripts/web-url.sh)"
db_url="postgresql://examutor:examutor@localhost:5432/examutor"
jar="$(mktemp)"
trap 'rm -f "$jar"' EXIT

python_bin="${UV_PROJECT_ENVIRONMENT:-$root/backend/.venv}/bin/python"
n=0
ok() { n=$((n + 1)); printf '  ok  %2d. %s\n' "$n" "$1"; }
fail() {
  n=$((n + 1))
  printf '  FAIL %d. %s\n\n  What to do: %s\n' "$n" "$1" "$2"
  exit 1
}
sql() {  # one value from the dev database (no psql needed)
  "$python_bin" -c 'import sys, psycopg
with psycopg.connect(sys.argv[1], connect_timeout=5) as c: print(c.execute(sys.argv[2]).fetchone()[0])' \
    "$db_url" "$1" 2>/dev/null
}
code() { curl -s -o /dev/null -w '%{http_code}' --max-time "${2:-60}" "${@:3}" "$1" 2>/dev/null; }

echo "Examutor health check"

# Tools and packages
"$python_bin" -c "import fastapi, sqlalchemy, alembic, psycopg, redis" 2>/dev/null \
  && ok "Python 3.12 and backend packages ($python_bin)" \
  || fail "Python backend packages are missing ($python_bin)" "run: bash .devcontainer/install.sh"
node -e 'process.exit(+process.versions.node.split(".")[0] >= 22 ? 0 : 1)' 2>/dev/null \
  && ok "Node $(node --version)" \
  || fail "Node 22 or newer is not installed" "rebuild the container: F1 > Codespaces: Rebuild Container"
[ -x web/node_modules/.bin/next ] \
  && ok "Web packages (web/node_modules)" \
  || fail "Web packages are not installed" "run: bash .devcontainer/install.sh"

# Database and Redis
[ "$(sql "select 1")" = "1" ] \
  && ok "Postgres answers on localhost:5432" \
  || fail "Postgres is not running on localhost:5432" \
          "in a codespace: F1 > Codespaces: Rebuild Container; locally: docker compose up -d"
"$python_bin" -c "import redis; redis.Redis.from_url('redis://localhost:6379/0').ping()" 2>/dev/null \
  && ok "Redis answers on localhost:6379" \
  || fail "Redis is not running on localhost:6379" \
          "in a codespace: F1 > Codespaces: Rebuild Container; locally: docker compose up -d"
current=$(cd backend && uv run --quiet alembic current 2>/dev/null)
case "$current" in
  *"(head)"*) ok "Database migrations are up to date" ;;
  *) fail "Database migrations are not applied" "run: bash .devcontainer/setup-db.sh" ;;
esac
questions=$(sql "select count(*) from question_bank_questions")
files=$("$python_bin" -c "import json,glob; print(sum(len(json.load(open(f))['items']) for f in glob.glob('content/sat/items/*.json')))" 2>/dev/null)
if [ -n "$questions" ] && [ -n "$files" ] && [ "$questions" -ge "$files" ]; then
  ok "Question bank imported ($questions questions)"
else
  fail "Question bank is not fully imported (${questions:-0} in the database, ${files:-?} in content/sat/items)" \
       "run: bash .devcontainer/setup-db.sh"
fi
[ "$(sql "select count(*) from identity_users where email = 'e2e@example.com'")" = "1" ] \
  && ok "Test account e2e@example.com exists" \
  || fail "Test account is missing" "run: bash .devcontainer/setup-db.sh"

# Running app
[ "$(code http://localhost:8000/api/v1/health 10)" = "200" ] \
  && ok "API answers on localhost:8000" \
  || fail "API is not running" "run: scripts/dev.sh restart, then read /tmp/examutor-dev/api.log"
status=$(code http://localhost:3000/ 300)
[ "$status" = "200" ] \
  && ok "Web app answers on port 3000 (home page)" \
  || fail "Web app home page returned HTTP ${status:-nothing}" \
          "run: scripts/dev.sh restart, then read /tmp/examutor-dev/web.log"
status=$(code http://localhost:3000/api/v1/health 10)
[ "$status" = "200" ] \
  && ok "API reachable through the web app (/api/v1)" \
  || fail "Web app cannot reach the API (HTTP ${status:-nothing})" \
          "run: scripts/dev.sh restart, then read /tmp/examutor-dev/web.log"

# Sign in exactly as the browser does: through the web app, from the public address.
status=$(code http://localhost:3000/api/v1/auth/login 30 -c "$jar" -X POST \
  -H "Origin: $web_url" -H "Content-Type: application/json" \
  --data '{"email":"e2e@example.com","password":"correct horse battery staple 42"}')
case "$status" in
  200) ok "Sign-in works from $web_url" ;;
  403) fail "Sign-in was refused: the API does not accept requests from $web_url" \
            "run: scripts/dev.sh restart (it allows this address); if you set EXAMUTOR_ALLOWED_ORIGINS yourself, add $web_url" ;;
  *) fail "Sign-in returned HTTP ${status:-nothing}" "read /tmp/examutor-dev/api.log" ;;
esac
grep -q examutor_session "$jar" \
  && ok "Session cookie set" \
  || fail "Sign-in did not set the session cookie" "read /tmp/examutor-dev/api.log"
[ "$(code http://localhost:3000/api/v1/me 10 -b "$jar")" = "200" ] \
  && ok "Signed-in API call works (/api/v1/me)" \
  || fail "Signed-in API call failed" "read /tmp/examutor-dev/api.log"
status=$(code http://localhost:3000/app 300 -b "$jar")
[ "$status" = "200" ] \
  && ok "Student home page renders (/app)" \
  || fail "Student home page returned HTTP ${status:-nothing}" "read /tmp/examutor-dev/web.log"

if [ "$web_url" != "http://localhost:3000" ]; then
  # A private forwarded port answers outside callers with a GitHub sign-in redirect, which still
  # proves it is forwarded. This is informational: some networks block the call from inside.
  status=$(code "$web_url/" 20)
  case "$status" in
    200|302|401) ok "Port 3000 is forwarded ($web_url)" ;;
    *) printf '  note    Could not confirm port 3000 is forwarded from inside the codespace (HTTP %s).\n          If the page does not open: Ports tab > port 3000 > globe icon.\n' "${status:-none}" ;;
  esac
fi

printf '\nOK: Examutor is running at %s\n' "$web_url"
