#!/bin/bash
SSID=$(nmcli -t -f ACTIVE,SSID device wifi 2>/dev/null | grep '^yes:' | cut -d: -f2- | head -1)
if [ -n "$SSID" ]; then
    printf '\uf1eb %s\n' "$SSID"
else
    WIFI=$(nmcli -t -f TYPE,STATE device 2>/dev/null | grep '^wifi:' | cut -d: -f2)
    if [ "$WIFI" = "disconnected" ] || [ "$WIFI" = "connected" ]; then
        printf '\uf1eb Off\n'
    else
        printf '\uf1eb Off\n'
    fi
fi
