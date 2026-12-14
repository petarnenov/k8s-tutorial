#!/usr/bin/env bash
set -euo pipefail

test_id="hello-gateway-test-$RANDOM-$$"
network="$test_id"
upstream="$test_id-upstream"
gateway="$test_id-gateway"
scratch="$(mktemp -d)"

cleanup() {
  if [[ "$?" != 0 ]]; then
    docker logs "$gateway" 2>&1 || true
    docker logs "$upstream" 2>&1 || true
  fi
  docker container rm --force "$gateway" "$upstream" >/dev/null 2>&1 || true
  docker network rm "$network" >/dev/null 2>&1 || true
  if [[ -f "$scratch/headers" ]]; then unlink "$scratch/headers"; fi
  if [[ -f "$scratch/body" ]]; then unlink "$scratch/body"; fi
  rmdir "$scratch"
}
trap cleanup EXIT

docker network create "$network" >/dev/null
docker run -d --name "$upstream" --network "$network" --network-alias hello-server "$1" >/dev/null
docker run -d --name "$gateway" --network "$network" -p 127.0.0.1::8080 "$2" >/dev/null
address="$(docker port "$gateway" 8080/tcp)"

curl -fsS --retry 15 --retry-delay 1 --retry-all-errors "http://$address/health" -o /dev/null

curl -fsS -D "$scratch/headers" -o "$scratch/body" \
  -H 'X-Request-ID: gateway-ci-test' "http://$address/api/hello"
grep -iq '^X-Request-ID: gateway-ci-test[[:space:]]*$' "$scratch/headers"
grep -q '^Hello from ' "$scratch/body"
grep -Eq '^UTC time: [0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$' "$scratch/body"
docker logs "$upstream" 2>&1 | grep -Fx 'request_id=gateway-ci-test'

curl -fsS -D "$scratch/headers" -o "$scratch/body" \
  -H 'X-Request-ID: invalid id' "http://$address/api/hello"
generated_id="$(tr -d '\r' < "$scratch/headers" | awk 'tolower($1) == "x-request-id:" {print $2}')"
printf '%s\n' "$generated_id" | grep -Eq '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
docker logs "$upstream" 2>&1 | grep -Fx "request_id=$generated_id"

docker stop "$upstream" >/dev/null
status="$(curl -sS -D "$scratch/headers" -o "$scratch/body" -w '%{http_code}' \
  -H 'X-Request-ID: unavailable-test' "http://$address/api/hello")"
test "$status" = 502
grep -iq '^X-Request-ID: unavailable-test[[:space:]]*$' "$scratch/headers"
