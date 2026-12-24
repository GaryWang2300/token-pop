#!/bin/zsh
# Builds Token Pop, puts it in Applications, connects the plan limits and opens it.
set -e
cd "${0:A:h}"; zsh ./build.sh
pkill -x TokenPop 2>/dev/null && sleep 1 || true
rm -rf "/Applications/Token Pop.app"; ditto "build/Token Pop.app" "/Applications/Token Pop.app"
if [ -n "$CLAUDE_CONFIG_DIR" ]; then defaults write local.token-pop claudeFolder "${CLAUDE_CONFIG_DIR:A}"; else defaults delete local.token-pop claudeFolder 2>/dev/null || true; fi
C=$(whence -p claude || true); if [ -n "$C" ]; then defaults write local.token-pop claude "$C"; fi
/usr/bin/python3 connect.py '/usr/bin/python3 "/Applications/Token Pop.app/Contents/Resources/limits.py"'
open "/Applications/Token Pop.app"
