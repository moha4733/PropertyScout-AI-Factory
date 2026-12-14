# Helpers for the smoke tests (source after env.sh).
PASS=0; FAIL=0
check() { # check <label> <command...>: pass when the command succeeds
  local label=$1; shift
  if "$@" >/dev/null 2>&1; then print "PASS  $label"; PASS=$((PASS+1)); else print "FAIL  $label"; FAIL=$((FAIL+1)); fi
}
refuse() { # refuse <label> <command...>: pass when the command FAILS
  local label=$1; shift
  if "$@" >/dev/null 2>&1; then print "FAIL  $label (it succeeded)"; FAIL=$((FAIL+1)); else print "PASS  $label"; PASS=$((PASS+1)); fi
}
expect() { # expect <label> <actual> <expected>
  if [[ "$2" == "$3" ]]; then print "PASS  $1 ($2)"; PASS=$((PASS+1)); else print "FAIL  $1: got '$2', expected '$3'"; FAIL=$((FAIL+1)); fi
}
containers() { docker ps -a --format '{{.Names}}' --filter name='^factory-agent-' ; }
setup_run() { # setup_run <run-id>: worktree + session directory + launch permit, created as the runner like the real runner does
  local run=$1
  as_runner sh -c "[ -d $SMOKE_SRC/.git ] || { mkdir -p $SMOKE_SRC && cd $SMOKE_SRC && git init -q -b main && git -c user.name=smoke -c user.email=smoke@example.invalid commit -q --allow-empty -m init; }
    cd $SMOKE_SRC && git worktree add -q $WORKROOT/$run -b $run &&
    mkdir -p -m 700 $WORKROOT/.agent-sessions/$run/.codex && : > $WORKROOT/.agent-sessions/$run/.launch"
}
envelope() { # envelope <session-or-empty> <prompt>: the launch envelope the runner sends (JSON line, then the prompt)
  python3 -I - "$1" "$2" <<'PY'
import json, sys
schema = {'type': 'object', 'additionalProperties': False,
          'properties': {'status': {'type': 'string', 'enum': ['completed', 'needs_input']},
                         'summary': {'type': 'string'}, 'question': {'type': 'string'}},
          'required': ['status', 'summary', 'question']}
sys.stdout.write(json.dumps({'schema': schema, 'session': sys.argv[1] or None}) + '\n' + sys.argv[2])
PY
}
launch() { # launch <run-id> <session> <prompt> <events-file> <stderr-file>; returns the launcher exit code
  envelope "$2" "$3" | as_runner sudo -n -- $LAUNCHER start "$1" > "$4" 2> "$5"
}
thread_id() { python3 -I -c "
import json,sys
for l in open(sys.argv[1]):
    if l.startswith('{'):
        e=json.loads(l)
        if e.get('type')=='thread.started': print(e.get('thread_id','')); break" "$1"
}
final_result() { python3 -I - "$1" <<PY
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('execution', '$BUILD/factory/runner/container/execution.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print(json.dumps(m.result_from_events(Path(sys.argv[1]))))
PY
}
teardown_run() { # teardown_run <run-id>
  as_runner sudo -n -- $LAUNCHER stop "$1" >/dev/null 2>&1
  as_runner sh -c "cd $SMOKE_SRC 2>/dev/null && git worktree remove --force $WORKROOT/$1 2>/dev/null; git -C $SMOKE_SRC branch -D $1 >/dev/null 2>&1; rm -rf $WORKROOT/$1 $WORKROOT/.agent-sessions/$1" 2>/dev/null
  return 0
}
require_memory() { # require_memory <MiB>: the Docker VM must have this much available before a real run
  local avail=$(docker run --rm --network none --entrypoint sh alpine:latest -c "awk '/MemAvailable/{print int(\$2/1024)}' /proc/meminfo" 2>/dev/null)
  print "INFO  Docker VM memory available: ${avail:-unknown} MiB (need $1)"
  [[ -n $avail && $avail -ge $1 ]] || die "not enough free memory in the Docker VM; close heavy apps or stop non-essential containers first"
}
summary() { print "\n== RESULT: $PASS passed, $FAIL failed"; [[ $FAIL -eq 0 ]]; }
