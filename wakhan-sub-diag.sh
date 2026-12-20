#!/usr/bin/env bash
# WAKHAN — read-only diagnosis: why /sub/<token> answered 404 on 127.0.0.1:10010.
# Changes nothing. Prints no token, no UUID, no secrets (file names are masked, bodies are only counted).
set -u
Y=$'\e[1;33m'; N=$'\e[0m'
say(){ printf '%s\n' "$*"; }
FRONT=/etc/nginx/conf.d/wakhan-front.conf
STATE=/var/lib/wakhan-sub
SUBDIR=/var/www/sub
mask(){ sed -E 's/[0-9a-f]{32}/<token>/g; s/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/<uuid>/g'; }
probe(){ # probe <url> -> code, bytes, content-type, decoded vless lines, body kind
  local u=$1 tf; tf=$(mktemp)
  local code ctype; code=$(curl -s -o "$tf" -w '%{http_code}' --max-time 10 "$u" 2>/dev/null); code=${code:-000}
  ctype=$(curl -sI --max-time 10 "$u" 2>/dev/null | tr -d '\r' | awk 'tolower($1)=="content-type:"{c=$2} tolower($1)=="server:"{s=$2} END{printf "%s server=%s", c, s}')
  local bytes vl kind; bytes=$(stat -c %s "$tf"); vl=$(base64 -d "$tf" 2>/dev/null | grep -c '^vless://')
  if head -c 1 "$tf" | grep -q '<'; then kind="html:$(grep -o '<title>[^<]*' "$tf" | head -1 | cut -c8-40 | mask)"; else kind="text"; fi
  rm -f "$tf"; say "  $u -> $code bytes=$bytes ctype=$ctype decoded_vless=$vl kind=$kind"
}
say "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
say "DIAG sub $(date -u +%FT%TZ) host=$(hostname)"
say "nginx_user=$(grep -E '^\s*user' /etc/nginx/nginx.conf | tr -s ' ' | head -1)  nginx_pid=$(systemctl show -p MainPID --value nginx)  active=$(systemctl is-active nginx)"
say "listeners_10010_10011_10020:"; ss -ltnp 2>/dev/null | awk '$4 ~ /:(10010|10011|10020)$/ {print "  "$4"  "$6}' | sed -E 's/,fd=[0-9]+//g'
say "front_conf: $(stat -c '%s bytes, %y' "$FRONT" | cut -c1-40)  has_sub=$(grep -c 'location.*\/sub\/' "$FRONT")  backups=$(ls "$FRONT".bak-* 2>/dev/null | wc -l)"
say "all_nginx_sub_locations: $(nginx -T 2>/dev/null | grep -nE 'location[^{]*/sub' | wc -l)"
say "config_shape (nginx -T):"
nginx -T 2>/dev/null | grep -nE '^\s*(server\s*\{|listen|server_name|location|root|alias|error_page|proxy_intercept_errors|proxy_pass|include|try_files)' | grep -vE 'include\s+/etc/nginx/(mime|modules)' | sed -E 's/^\s+//' | head -60 | sed 's/^/  /'
say "files:"
say "  $(stat -c '%a %U:%G %n' /var/www 2>&1)"; say "  $(stat -c '%a %U:%G %n' "$SUBDIR" 2>&1)"
find "$SUBDIR" -maxdepth 1 -type f -printf '  %m %u:%g %s bytes %f\n' 2>/dev/null | mask
say "  state_dir=$(stat -c '%a %U' "$STATE" 2>&1)  token_len=$(wc -c < "$STATE/token-owner" 2>/dev/null || echo 0)  last_ip=$(cat "$STATE/last-ip" 2>/dev/null)"
T=$(cat "$STATE/token-owner" 2>/dev/null)
say "  sub_file_for_token=$([ -n "$T" ] && [ -f "$SUBDIR/$T" ] && echo yes || echo NO)  decoded_vless_in_file=$([ -n "$T" ] && base64 -d "$SUBDIR/$T" 2>/dev/null | grep -c '^vless://')"
say "  www_user_can_read=$(sudo -u www-data test -r "$SUBDIR/$T" 2>/dev/null && echo yes || echo NO)"
say "timer: $(systemctl is-active wakhan-sub.timer) next=$(systemctl show -p NextElapseUSecRealtime --value wakhan-sub.timer)  last_run=$(systemctl show -p ExecMainStatus --value wakhan-sub.service)"
say "probes (bodies are counted, never printed):"
probe "http://127.0.0.1:10010/sub/notatoken"
probe "http://127.0.0.1:10011/sub/notatoken"
probe "http://127.0.0.1:10010/sub/"
[ -n "$T" ] && probe "http://127.0.0.1:10010/sub/$T" | mask
[ -n "$T" ] && probe "http://127.0.0.1:10011/sub/$T" | mask
probe "http://127.0.0.1:10010/panel/"
say "app_routes_named_sub: $(grep -rlE '/sub[/"'"'"']' /opt/wakhan-app-*/ --include='*.py' 2>/dev/null | wc -l) file(s)"
grep -rnE '/sub[/"'"'"']' /opt/wakhan-app-*/ --include='*.py' 2>/dev/null | cut -c1-120 | head -5 | sed 's/^/  /'
say "DIAG_DONE"
say "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
