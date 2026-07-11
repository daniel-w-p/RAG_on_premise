#!/usr/bin/env bash
set -euo pipefail
: "${API_URL:=http://127.0.0.1:8080/api/ask}"
for i in 1 2 3; do
  curl -sS "$API_URL" -H 'Content-Type: application/json' -d "{\"question\":\"Jak zgłosić brak odbioru odpadów?\",\"device_id\":\"test-$i\"}" &
done
wait

