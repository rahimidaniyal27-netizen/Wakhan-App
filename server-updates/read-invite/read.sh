#!/usr/bin/env bash
# WAKHAN — read only: where salon invites are sent, and where gifts / friend requests / messages / group invites are checked.
# Prints code lines only (no keys, tokens, messages or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
F=$(ls *.py 2>/dev/null)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
L=$(grep -n "salon/invite" $F 2>/dev/null | head -3); echo "## route"; echo "$L" | cut -c1-200
FILE=$(echo "$L" | head -1 | cut -d: -f1)
if [ -n "$FILE" ]; then
  echo "$FILE sha: $(sha256sum "$FILE" | cut -c1-16)"
  grep -n "def api_invite\|def invite\|async def invite\|def _invite\|class \|self\.n\[\|ns\[" "$FILE" | cut -c1-170 | head -14
  N0=$(grep -n "def api_invite\|async def invite\|def invite" "$FILE" | head -1 | cut -d: -f1)
  [ -n "$N0" ] && { echo "## $FILE:$N0+45"; sed -n "${N0},$((N0+45))p" "$FILE" | cut -c1-210; }
  grep -n "^def install\|^    def routes\|WM_SALON\|namespace\['WK\|ns\['WK" "$FILE" | cut -c1-170 | head -8
fi
echo "## gifts_in / requests checks"; grep -n "'gifts_in'\|can_see([^)]*'requests'" $F 2>/dev/null | cut -c1-190 | head -8
echo "## chat settings group_invites"; grep -n "group_invites" $F 2>/dev/null | cut -c1-190 | head -6
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
