#!/usr/bin/env bash
set -euo pipefail

project=${1:?provide an isolated Compose project}
out=${2:?provide an evidence directory}
case "$project" in
  consultation-test-*) ;;
  *) echo 'Use a dedicated consultation-test-* project' >&2; exit 2 ;;
esac
export PORT STUDENT_A_TOKEN STUDENT_B_TOKEN
: "${PORT:?set PORT}" "${STUDENT_A_TOKEN:?set STUDENT_A_TOKEN}" "${STUDENT_B_TOKEN:?set STUDENT_B_TOKEN}"
current=${RELEASE_IMAGE:?set RELEASE_IMAGE}
previous=${PREVIOUS_IMAGE:?set PREVIOUS_IMAGE}
compose=("${COMPOSE_COMMAND:-docker}" compose)
if [[ ${COMPOSE_COMMAND:-} == docker-compose ]]; then compose=(docker-compose); fi
compose+=(--env-file .env.example -f deploy/compose.yaml -p "$project")
mkdir -p "$out"
: > "$out/service.log"
exec > >(tee "$out/acceptance.log") 2>&1
cleanup() {
  "${compose[@]}" logs --no-color >> "$out/service.log" || true
  "${compose[@]}" down -v
}
trap cleanup EXIT

printf 'start_utc=%s candidate=%s previous=%s\n' "$(date -u +%FT%TZ)" "$current" "$previous"
"${compose[@]}" up -d --wait --no-build
python3 scripts/demo.py
api="http://127.0.0.1:$PORT"
temporary_dir="$(mktemp -d)"
trap 'rm -r "$temporary_dir"; cleanup' EXIT
[[ $(curl -sS -o "$temporary_dir/body" -w '%{http_code}' "$api/v1/slots") == 401 ]]
[[ $(python3 -c 'print(" " * 4097, end="")' | curl -sS -o "$temporary_dir/body" -w '%{http_code}' -H "Authorization: Bearer $STUDENT_A_TOKEN" -H 'Content-Type: application/json' --data-binary @- "$api/v1/bookings") == 413 ]]
echo 'Unauthenticated request: 401; oversized request: 413'

# Fixture dates are UTC and the isolated database is fresh.
"${compose[@]}" exec -T api python - <<'PY'
import sqlite3
from datetime import datetime, timedelta, timezone

now = datetime.now(timezone.utc)
with sqlite3.connect("/data/consultations.db") as db:
    db.execute("DELETE FROM slots")
    db.executemany("INSERT INTO slots VALUES (?, ?)", (
        (n + 1, (now + timedelta(days=1, minutes=n)).isoformat(timespec="seconds"))
        for n in range(1000)
    ))
PY
python3 scripts/load.py > "$out/load.json"
python3 -c 'import json,sys; print("Load p95_ms:",json.load(open(sys.argv[1]))["p95_ms"])' "$out/load.json"

booking=$(curl -fsS -H "Authorization: Bearer $STUDENT_A_TOKEN" -H 'Content-Type: application/json' -d '{"slot_id":1}' "$api/v1/bookings")
booking_id=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<< "$booking")
assert_booked() {
  curl -fsS -H "Authorization: Bearer $STUDENT_A_TOKEN" "$api/v1/slots" |
    python3 -c 'import json,sys; sys.exit(any(item["id"] == 1 for item in json.load(sys.stdin)["slots"]))'
}
"${compose[@]}" exec -T api python - /data/consultations.db /data/backup.sqlite < scripts/database.py
"${compose[@]}" restart api
"${compose[@]}" up -d --wait --no-build
assert_booked
echo 'Restart retained the booking'

curl -fsS -X DELETE -H "Authorization: Bearer $STUDENT_A_TOKEN" "$api/v1/bookings/$booking_id"
start=$SECONDS
"${compose[@]}" stop api
"${compose[@]}" run --rm -T --no-deps api python - /data/backup.sqlite /data/consultations.db < scripts/database.py
"${compose[@]}" up -d --wait --no-build
assert_booked
elapsed=$((SECONDS-start))
echo "Restore verified in ${elapsed}s"
[[ $elapsed -le 300 ]]

"${compose[@]}" logs --no-color >> "$out/service.log"
grep -Eq 'method=POST status=409 elapsed_ms=[0-9.]+' "$out/service.log"
if grep -Fq -e "$STUDENT_A_TOKEN" -e "$STUDENT_B_TOKEN" "$out/service.log"; then
  echo 'Unexpected token in logs' >&2
  exit 1
fi
echo 'Conflict log contains method, status and elapsed time; no student tokens'
export RELEASE_IMAGE="$previous"
"${compose[@]}" up -d --wait --no-build
container=$("${compose[@]}" ps -q api)
actual="$(docker inspect -f '{{.Image}}' "$container")"
expected="$(docker image inspect -f '{{.Id}}' "$previous")"
[[ "$actual" == "$expected" ]]
assert_booked
curl -fsS "$api/health"
echo 'Rollback health and existing booking verified'
export RELEASE_IMAGE="$current"
"${compose[@]}" up -d --wait --no-build
assert_booked
echo 'Candidate restored after rollback'
