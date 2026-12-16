#!/bin/bash
LOCK=/tmp/wifi-popup.lock
if [ -f "$LOCK" ]; then
    PID=$(cat "$LOCK")
    kill "$PID" 2>/dev/null
    rm -f "$LOCK"
    exit 0
fi
exec python3 ~/.config/waybar/scripts/wifi-popup.py
