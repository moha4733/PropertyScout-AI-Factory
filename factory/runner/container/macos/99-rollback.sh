#!/bin/zsh
# Rollback: removes ONLY what 20-install.sh/30-network-mock.sh created and only if it is still unmodified (manifest of SHA-256
# hashes). Never touches n8n, its volumes, other containers, workflows, credentials, runner state, the host-mode runner files,
# either home directory, or the work root. Run only while no container-mode run is pending (a restarting container-mode runner
# needs the launcher to clean up).
set -u; source "${0:A:h}/env.sh"
[[ $(id -u) -ne 0 ]] || die "run as your normal user"
pgrep -f 'factory\.runner' >/dev/null && die "stop the runner first (Ctrl-C in its terminal)"
MANIFEST=/usr/local/libexec/factory/adv02.manifest
print "Will remove (if still ours): containers factory-agent-* and factory-model-proxy; networks factory-agent-private and"
print "factory-proxy-egress (subnet-checked); images $IMAGE and $PROXY_IMAGE; the files listed in $MANIFEST whose hash is unchanged."
print "Kept: $WORKROOT (inspect, then delete yourself), $R/secrets/model-key, everything else."
read -q "?Proceed? [y/N] " || { print "\naborted"; exit 1; }; print; sudo -v
for c in $(docker ps -a --format '{{.Names}}' | grep -E '^(factory-agent-|factory-model-proxy$)' || true); do docker rm -f $c >/dev/null && print "removed container $c"; done
subnet=$(docker network inspect factory-agent-private --format '{{(index .IPAM.Config 0).Subnet}}' 2>/dev/null || true)
if [[ -n $subnet ]]; then [[ $subnet == 172.30.245.0/29 ]] && docker network rm factory-agent-private >/dev/null && print "removed network factory-agent-private" || print "KEPT network factory-agent-private (subnet $subnet is not ours)"; fi
docker network inspect factory-proxy-egress >/dev/null 2>&1 && docker network rm factory-proxy-egress >/dev/null 2>&1 && print "removed network factory-proxy-egress"
for i in $IMAGE $PROXY_IMAGE; do docker image inspect $i >/dev/null 2>&1 && docker rmi $i >/dev/null && print "removed image $i"; done
if [[ -f $MANIFEST ]]; then
  while read -r h p; do
    [[ $h == dir ]] && continue
    [[ -e $p ]] || continue
    cur=$( [[ -r $p ]] && shasum -a 256 $p | cut -c1-64 || sudo shasum -a 256 $p | cut -c1-64 )
    if [[ $cur == $h ]]; then ( [[ -w ${p:h} ]] && rm -f $p ) || sudo rm -f $p; print "removed $p"; else print "KEPT $p (modified since installation)"; fi
  done < $MANIFEST
  sudo rm -f $MANIFEST
else print "no manifest: no files removed"; fi
rm -f $STATE/home-perms.before
print "Rollback done. Host mode is unchanged: start the runner with $R/start-runner-isolated.sh."
sudo -l -U $RUNNER_USER 2>&1 | grep -c factory-agent | sed 's/^/remaining sudo entries mentioning the launcher: /'
