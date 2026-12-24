#!/bin/zsh
# Takes Token Pop off this Mac: the app, its settings, opening at login, and its line in Claude Code's settings.
cd "${0:A:h}"
pkill -x TokenPop 2>/dev/null; sleep 0.5
A="/Applications/Token Pop.app"; [ -d "$A" ] && "$A/Contents/MacOS/TokenPop" --no-login
/usr/bin/python3 connect.py
rm -rf "$A" "$HOME/Library/Application Support/Token Pop"; defaults delete local.token-pop 2>/dev/null
echo "Token Pop is gone."
