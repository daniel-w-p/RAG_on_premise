#!/usr/bin/env bash
set -euo pipefail
: "${SERVER_URL:=http://192.168.10.10:8080}"
: "${DEVICE_ID:=rpi-01}"
until curl -fsS --max-time 2 "$SERVER_URL/health" >/dev/null; do sleep 2; done
exec chromium-browser --kiosk "$SERVER_URL/?device=$DEVICE_ID" --noerrdialogs --disable-session-crashed-bubble --disable-features=TranslateUI

