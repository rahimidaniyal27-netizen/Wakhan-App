#!/usr/bin/env bash
# WAKHAN — read only (3): attach() (how a method is written to an account), email_send, and the provider link step.
# Code lines only (no keys, tokens, e-mails or names). Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
Y='\033[1;33m'; N='\033[0m'
cd "$A" || exit 1
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
N0=$(grep -n "    def attach" wakhan_app.py | head -1 | cut -d: -f1); echo "## attach"; [ -n "$N0" ] && sed -n "${N0},$((N0+16))p" wakhan_app.py | cut -c1-200
N1=$(grep -n "async def email_send" wakhan_app.py | head -1 | cut -d: -f1); echo "## email_send"; [ -n "$N1" ] && sed -n "${N1},$((N1+30))p" wakhan_app.py | cut -c1-200
echo "## signin link step"; sed -n '272,296p' wakhan_signin.py | cut -c1-200
echo "## intent body (client)"; grep -n "def account_intent" -A16 wakhan_signin.py | cut -c1-180
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
