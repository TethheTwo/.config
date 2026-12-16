#!/bin/bash
POWERED=$(bluetoothctl show 2>/dev/null | grep 'Powered:' | awk '{print $2}')
if [ "$POWERED" = "yes" ]; then
    CONN=$(bluetoothctl devices Connected 2>/dev/null | head -1)
    if [ -n "$CONN" ]; then
        MAC=$(echo "$CONN" | awk '{print $2}')
        NAME=$(echo "$CONN" | cut -d' ' -f3-)
        BAT=$(bluetoothctl info "$MAC" 2>/dev/null | grep 'Battery Percentage' | grep -o '[0-9]*' | tail -1)
        if [ -n "$BAT" ]; then
            printf '\uf293 %s %s%%\n' "$NAME" "$BAT"
        else
            printf '\uf293 %s\n' "$NAME"
        fi
    else
        printf '\uf293 On\n'
    fi
else
    printf '\uf293 Off\n'
fi
