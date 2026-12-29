#!/usr/bin/env bash
# runs the installer against the made-up server: same script, only the folder of the app, the port and the public address are replaced
S=/home/claude/new36/m34/sim
sed -e "s#^APP=/home/ubuntu/wakhan#APP=$S/app#" -e "s#/home/ubuntu/wakhan/.wkart.new34#$S/app/.wkart.new34#g" -e 's#^PORT=10003#PORT=10078#' -e 's#https://sub.kabulcafe.uk#http://127.0.0.1:10077#' -e 's#sleep 10$#sleep 1#; s#^sleep 6$#sleep 1#; s#; sleep 2      \# the journal#; sleep 1      \# the journal#' /home/claude/new36/repo/wakhan-guard-mini34.sh > $S/inst.sh
grep -c "$S/app" $S/inst.sh >/dev/null
PATH="$S/bin:$PATH" bash $S/inst.sh 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | sed -n '/▼▼▼/,/▲▲▲/p'
