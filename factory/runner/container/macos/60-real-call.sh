#!/bin/zsh
# Step 6 (OPTIONAL, spends a small amount of API credit): one real minimal Codex run through the launcher and real proxy.
# The prompt forbids commands, so it is a single short model call. Requires 50-real-proxy.sh.
set -u; source "${0:A:h}/env.sh"; source "${0:A:h}/lib.sh"
sudo -v || exit 1
require_memory 1500
read -q "?This makes one real, minimal model call and costs a few cents. Continue? [y/N] " || { print "\naborted"; exit 1; }; print
RUN=smoke-real1; teardown_run $RUN; setup_run $RUN || die "could not prepare the worktree"
E=$STATE/events-real.jsonl
launch $RUN "" "Reply with status completed, summary 'ok' and an empty question. Do not run any commands or edit files." $E $STATE/stderr-real.txt; rc=$?
expect "launcher exit code" $rc 0
RES=$(final_result $E 2>&1); print "INFO  result: $RES"
expect "result has the required fields" "$(print -r -- "$RES" | python3 -I -c "import json,sys; d=json.load(sys.stdin); print(d['status'])" 2>/dev/null)" completed
check "session id reported" test -n "$(thread_id $E)"
refuse "worktree unchanged by the agent" test -n "$(as_runner git -C $WORKROOT/$RUN status --porcelain)"
teardown_run $RUN; as_runner rm -rf $SMOKE_SRC; rm -f $E $STATE/stderr-real.txt
expect "no agent containers left" "$(containers | wc -l | tr -d ' ')" 0
summary
