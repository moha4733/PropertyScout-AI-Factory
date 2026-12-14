#!/bin/zsh
# Step 3 (no sudo): create the two Docker networks and start the CONTROLLED FAKE model endpoint in the proxy's place.
# No API key, no tokens. Replaced by the real proxy in 50-real-proxy.sh. Existing containers and networks are not touched.
set -eu; source "${0:A:h}/env.sh"
docker image inspect $IMAGE >/dev/null 2>&1 || die "run 10-build.sh first"
for n in factory-agent-private factory-proxy-egress; do docker network inspect $n >/dev/null 2>&1 && die "network $n already exists (run 99-rollback.sh first)"; done
docker container inspect factory-model-proxy >/dev/null 2>&1 && die "container factory-model-proxy already exists"
docker network create --internal --driver bridge --subnet 172.30.245.0/29 \
  -o com.docker.network.bridge.gateway_mode_ipv4=isolated factory-agent-private >/dev/null
docker network create --driver bridge factory-proxy-egress >/dev/null
docker run -d --name factory-model-proxy --network factory-agent-private --ip $PROXY_IP \
  --read-only --cap-drop=ALL --security-opt=no-new-privileges --memory=256m --cpus=0.5 --pids-limit=64 --user 1000:1000 \
  --entrypoint python3 -v $A/mock_model.py:/mock_model.py:ro \
  --health-cmd "python3 -c \"import socket;socket.create_connection(('$PROXY_IP',8080),2).close()\"" --health-interval 2s --health-retries 3 \
  $IMAGE -I /mock_model.py $PROXY_IP 8080 /work >/dev/null
for i in {1..30}; do [[ "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" == healthy ]] && break; sleep 1; done
[[ "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" == healthy ]] || die "mock endpoint is not healthy"
docker network inspect factory-agent-private --format 'private network: internal={{.Internal}} ipv6={{.EnableIPv6}} gateway_mode={{index .Options "com.docker.network.bridge.gateway_mode_ipv4"}} members={{range .Containers}}{{.Name}}@{{.IPv4Address}} {{end}}'
print "NETWORK + MOCK OK (the mock replaces the proxy only for the smoke tests)"
