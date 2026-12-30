S=/home/claude/new36/vsim; sed -e "s#^APP=/home/ubuntu/wakhan#APP=$S/app#" -e 's#^PORT=10003#PORT=10083#' -e 's#sleep 25;#sleep 1;#g; s#sleep 10$#sleep 1#' -e "s#/var/tmp/wk-voice1#$S/work#g" /home/claude/new36/repo/wakhan-guard-voice1.sh > $S/inst.sh
PATH="$S/bin:$PATH" bash $S/inst.sh 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | sed -n '/▼▼▼/,/▲▲▲/p'
