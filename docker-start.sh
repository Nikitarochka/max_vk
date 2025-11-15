#!/bin/bash
set -e

# Backend (FastAPI + miniapp)
cd /app/backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Long polling бот
cd /app
python -m bot.app.poller &
POLLER_PID=$!

wait -n $BACKEND_PID $POLLER_PID
