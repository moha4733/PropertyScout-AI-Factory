#!/bin/zsh
# Step 4 (needs sudo cached): controlled smoke tests with the fake model endpoint. No API key, no tokens.
set -u; source "${0:A:h}/env.sh"; source "${0:A:h}/lib.sh"
sudo -v || exit 1
LOG=$STATE/results-$(date +%Y%m%d-%H%M%S).txt; exec > >(tee $LOG) 2>&1
print "ADV-02 smoke test $(date -u +%FT%TZ), commit $COMMIT (fake model endpoint, no credentials)"
[[ "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy 2>/dev/null)" == healthy ]] || die "run 30-network-mock.sh first"

print "\n== A. Account isolation and launcher privileges (as $RUNNER_USER)"
refuse "runner cannot use the Docker socket" as_runner $DOCKER_BIN --host unix://$SOCK version
refuse "runner cannot use /var/run/docker.sock" as_runner $DOCKER_BIN --host unix:///var/run/docker.sock version
refuse "runner cannot read the launcher config" as_runner cat /etc/factory-agent.json
refuse "runner cannot modify the launcher" as_runner sh -c ": >> $LAUNCHER"
refuse "runner cannot replace the pinned docker CLI" as_runner sh -c ": >> $PINNED_DOCKER"
refuse "runner cannot write the sudoers drop-in" as_runner sh -c ": >> /etc/sudoers.d/factory-agent"
refuse "runner cannot create files beside the launcher" as_runner touch /usr/local/libexec/factory-probe
refuse "runner cannot run another program as root" as_runner sudo -n -- /usr/bin/id
SUDO_LIST=$(sudo -l -U $RUNNER_USER 2>&1); ok=no
[[ "$SUDO_LIST" == *"NOPASSWD: $LAUNCHER"* && "$SUDO_LIST" != *"NOPASSWD: ALL"* && "$SUDO_LIST" != *") ALL"* ]] && ok=yes
expect "runner may run only the launcher (single sudoers entry)" $ok yes
if [[ -f $STATE/home-perms.before ]]; then
  expect "home directory permissions unchanged" "$(stat -f '%N %Lp %Su:%Sg' $HOME /Users/$RUNNER_USER)" "$(cat $STATE/home-perms.before)"
else print "SKIP  home directory permission baseline missing"; fi

refuse "runner cannot list the operator's home" as_runner ls $HOME
refuse "runner cannot read the operator's secrets" as_runner cat $R/secrets/runner-token
refuse "runner cannot read the model key file" as_runner cat $R/secrets/model-key
expect "work root mode and owner" "$(stat -f %Lp:%Su $WORKROOT)" "700:$RUNNER_USER"
expect "work root has exactly two ACL entries ($OPERATOR, $RUNNER_USER)" "$(ls -led $WORKROOT | grep -c '^ [0-9]*: user:')" 2
expect "work root ACL names only those users" "$(ls -led $WORKROOT | grep -o 'user:[a-z-]*' | sort | tr '\n' ' ')" "$(print -l user:$RUNNER_USER user:$OPERATOR | sort | tr '\n' ' ')"

print "\n== B. Launcher rejects bad arguments (expect exit 125, no container)"
for bad in "" "start" "start ../x" "start a b" "run x" "start x;id" "start -x" "start x.lock" "stop" "start $(printf 'a%.0s' {1..65})" "--help"; do
  as_runner sudo -n -- $LAUNCHER ${=bad} >/dev/null 2>&1 < /dev/null; rc=$?
  expect "launcher arguments [$bad]" $rc 125
done
expect "no agent container was created" "$(containers | wc -l | tr -d ' ')" 0

print "\n== C. Symlink and path attacks on the mount sources"
as_runner sh -c "mkdir -p -m 700 $WORKROOT/.agent-sessions/smoke-link && ln -s $R $WORKROOT/smoke-link && : > $WORKROOT/.agent-sessions/smoke-link/.launch"
as_runner sudo -n -- $LAUNCHER start smoke-link >/dev/null 2>&1 < /dev/null; expect "work directory symlink is rejected" $? 125
as_runner sh -c "rm -f $WORKROOT/smoke-link; mkdir -m 700 $WORKROOT/smoke-link; rm -rf $WORKROOT/.agent-sessions/smoke-link; ln -s /tmp $WORKROOT/.agent-sessions/smoke-link"
as_runner sudo -n -- $LAUNCHER start smoke-link >/dev/null 2>&1 < /dev/null; expect "session directory symlink is rejected" $? 125
as_runner sh -c "rm -rf $WORKROOT/smoke-link $WORKROOT/.agent-sessions/smoke-link"
expect "no container after rejected launches" "$(containers | wc -l | tr -d ' ')" 0

require_memory 1200
print "\n== D. Controlled run: real Codex 0.172.0 in the container against the fake endpoint"
RUN=smoke-run1; teardown_run $RUN; setup_run $RUN || die "could not prepare the smoke worktree"
E1=$STATE/events1.jsonl; launch $RUN "" "run the isolation probe" $E1 $STATE/stderr1.txt; expect "launcher exit code" $? 0
RES=$(final_result $E1 2>&1); expect "structured result read from Codex events" "$RES" '{"status": "completed", "summary": "controlled smoke run", "question": ""}'
THREAD=$(thread_id $E1); check "Codex reported a session (thread) id" test -n "$THREAD"
INSPECT=$(docker inspect factory-agent-$RUN 2>/dev/null)
POL=$(python3 -I - "$INSPECT" "$RUN_UID:$RUN_GID" <<'PY'
import json, re, sys
try: c = json.loads(sys.argv[1])[0]
except Exception: print('no container to inspect'); sys.exit(1)
h, cfg = c['HostConfig'], c['Config']
mounts = {m['Destination']: m for m in c['Mounts']}
env_names = sorted(e.split('=')[0] for e in cfg['Env'])
problems = []
if cfg['User'] != sys.argv[2]: problems.append('user ' + cfg['User'])
if h['CapDrop'] != ['ALL'] or h['CapAdd']: problems.append('capabilities')
if not h['ReadonlyRootfs'] or h['Privileged']: problems.append('rootfs/privileged')
if 'no-new-privileges' not in ' '.join(h['SecurityOpt'] or []): problems.append('no-new-privileges')
if h['NetworkMode'] != 'factory-agent-private': problems.append('network ' + h['NetworkMode'])
if h['Memory'] != 4 * 2**30 or h['NanoCpus'] != 2 * 10**9 or h['PidsLimit'] != 128: problems.append('limits')
if sorted(mounts) != ['/session', '/work'] or any(m['Type'] != 'bind' or not m['RW'] for m in mounts.values()): problems.append('mounts ' + str(sorted(mounts)))
if any('docker.sock' in m.get('Source', '') for m in mounts.values()) or h.get('PortBindings'): problems.append('socket/ports')
if any(re.search(r'KEY|TOKEN|SECRET|PASSW|CREDENTIAL|GITHUB|FACTORY', n, re.I) for n in env_names): problems.append('secret-like env ' + str(env_names))
print('env names:', env_names); print('mounts:', {d: m['Source'] for d, m in mounts.items()})
print('POLICY OK' if not problems else 'POLICY PROBLEMS: ' + ', '.join(problems))
PY
)
print -r -- "$POL" | sed 's/^/      /'
[[ "$POL" == *"POLICY OK"* ]] && { print "PASS  container policy (docker inspect)"; PASS=$((PASS+1)); } || { print "FAIL  container policy (docker inspect)"; FAIL=$((FAIL+1)); }
PROBE=$WORKROOT/$RUN/probe-result.txt
if as_runner test -r $PROBE; then
  P=$(as_runner cat $PROBE); print -r -- "$P" | sed 's/^/      /'
  get() { print -r -- "$P" | sed -n "s/^$1: //p" | head -1; }
  expect "agent runs as the mapped non-root user" "$(get uid_gid)" "$RUN_UID:$RUN_GID"
  expect "no secret-like environment variable in the agent" "$(get secret_like_env_count)" 0
  expect "model key file not visible to the agent" "$(get model_key_file)" absent
  expect "Docker socket not visible to the agent" "$(get docker_socket)" absent
  expect "root filesystem is read-only" "$(get root_fs_write)" denied
  expect "worktree is writable" "$(get work_write)" ok
  expect "no direct internet (IP)" "$(get internet_ip)" blocked
  expect "no DNS resolution" "$(get internet_dns)" blocked
  expect "network gateway unreachable" "$(get network_gateway)" blocked
  expect "host.docker.internal unreachable" "$(get host_internal)" blocked
  expect "only the model endpoint is reachable" "$(get proxy_reachable)" yes
  print "INFO  git inside the container: $(get git_inside_work_tree)  (Codex started regardless: result above)"
else FAIL=$((FAIL+1)); print "FAIL  probe result not readable by the runner (shared work-root permissions)"; fi
check "runner can modify and delete files the agent created" as_runner sh -c "echo x >> $PROBE && mv $PROBE $PROBE.moved && rm -f $PROBE.moved"
check "runner sees the agent's changes with Git" sh -c "[[ -n \"\$(sudo -n -u $RUNNER_USER -H git -C $WORKROOT/$RUN status --porcelain 2>/dev/null)\" ]]"
check "worktree Git pointer unchanged and regular" as_runner sh -c "test -f $WORKROOT/$RUN/.git && ! test -L $WORKROOT/$RUN/.git"

print "\n== E. Stop, status and continuation with the same session"
as_runner sudo -n -- $LAUNCHER stop $RUN >/dev/null 2>&1 < /dev/null; expect "stop removes the container" $? 0
expect "container is gone" "$(containers | wc -l | tr -d ' ')" 0
as_runner sh -c ": > $WORKROOT/.agent-sessions/$RUN/.launch"
E2=$STATE/events2.jsonl; launch $RUN "$THREAD" "continue after the answer" $E2 $STATE/stderr2.txt; expect "continuation launcher exit code" $? 0
expect "continuation reuses the session id" "$(thread_id $E2)" "$THREAD"
RES2=$(final_result $E2 2>&1); expect "continuation result" "$RES2" '{"status": "completed", "summary": "controlled smoke run", "question": ""}'
as_runner sudo -n -- $LAUNCHER start $RUN >/dev/null 2>&1 < /dev/null; expect "start without a launch permit is refused" $? 125

print "\n== F. Cleanup"
teardown_run $RUN; as_runner rm -rf $SMOKE_SRC
expect "no agent containers left" "$(containers | wc -l | tr -d ' ')" 0
check "model endpoint container untouched and healthy" test "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" = healthy
rm -f $E1 $E2 $STATE/stderr1.txt $STATE/stderr2.txt
summary; print "log: $LOG"
