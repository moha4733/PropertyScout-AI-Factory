#!/bin/zsh
# Step 5: replace the fake endpoint with the REAL model proxy and verify key protection. The API key is read with a hidden
# prompt into a mode-600 file in your factory-runtime/secrets (never printed, never in arguments, never in the runner env).
# The only API traffic here is one deliberately invalid request (HTTP 4xx from OpenAI): no model call, no cost.
set -eu; source "${0:A:h}/env.sh"; source "${0:A:h}/lib.sh"
docker image inspect $PROXY_IMAGE >/dev/null 2>&1 || die "run 10-build.sh first"
KEYFILE=$R/secrets/model-key
source "${0:A:h}/keyinput.zsh"
[[ -s $KEYFILE ]] || acquire_key $KEYFILE || exit 1
chmod 600 $KEYFILE; [[ "$(stat -f %Lp $KEYFILE)" == 600 ]] || die "key file permissions"
containers | grep -q . && die "an agent container exists; stop it first"
docker rm -f factory-model-proxy >/dev/null 2>&1 || true
docker create --name factory-model-proxy --network factory-agent-private --ip $PROXY_IP \
  --read-only --cap-drop=ALL --security-opt=no-new-privileges --memory=256m --cpus=0.5 --pids-limit=64 \
  --user ${PROXY_USER:-1000:1000} --mount type=bind,src=$KEYFILE,dst=/run/model-key,readonly $PROXY_IMAGE >/dev/null
docker network connect --gw-priority 1 factory-proxy-egress factory-model-proxy
docker start factory-model-proxy >/dev/null
for i in {1..30}; do [[ "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" == healthy ]] && break; sleep 1; done
[[ "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" == healthy ]] || { docker logs --tail 5 factory-model-proxy 2>&1 | sed 's/sk-[A-Za-z0-9_-]*/sk-REDACTED/g'; die "proxy not healthy. If the log says EACCES for /run/model-key, re-run with PROXY_USER=$(id -u):$(id -g) (the key file is owner-only)"; }
expect "real proxy is healthy" "$(docker inspect --format '{{.State.Health.Status}}' factory-model-proxy)" healthy
# From the isolated network, as the agent would be (same image, user and restrictions).
probe() { docker run --rm --network factory-agent-private --add-host factory-model-proxy:$PROXY_IP --dns=127.0.0.254 --user $RUN_UID:$RUN_GID --cap-drop=ALL \
  --security-opt=no-new-privileges --read-only --memory=128m --pids-limit=32 --entrypoint sh $IMAGE -c "$1" 2>&1; }
status() { probe "wget -q -S -T8 -O /dev/null $1 http://factory-model-proxy:8080$2 2>&1 | head -1 | tr -s ' ' | sed 's/^ *//'" ; }
expect "GET /v1/responses is refused" "$(status '' /v1/responses | grep -o '404')" 404
expect "POST /v1/models is refused" "$(status '--post-data={}' /v1/models | grep -o '404')" 404
UP=$(status "--header=Content-Type:application/json --post-data={}" /v1/responses)
print "INFO  invalid upstream request answered: $UP   (400 = key accepted by OpenAI; 401 = key rejected)"
expect "proxy reaches OpenAI with a valid key (HTTP 400 for the empty request)" "$(print -r -- "$UP" | grep -o '400' | head -1)" 400
INSPECT=$(docker inspect factory-model-proxy)
expect "key is not in the proxy container's environment, command or labels" "$(print -r -- "$INSPECT" | grep -c 'sk-')" 0
expect "agent-side probe cannot see the key file" "$(probe 'test -e /run/model-key && echo present || echo absent')" absent
refuse "agent network cannot reach the internet" docker run --rm --network factory-agent-private --entrypoint wget $IMAGE -q -T4 -O /dev/null http://1.1.1.1
summary
