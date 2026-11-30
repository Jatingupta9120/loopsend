#!/bin/sh
# v0.1 single-container mode: API + one worker share the local file store.
# Scale-out mode (separate worker services + R2) only needs different start commands.
set -e
rq worker convert --url "$REDIS_URL" &
exec uvicorn loopsend.api:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips '*'
