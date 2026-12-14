#!/bin/zsh
# Step 1 (no sudo): build the agent and proxy images from the exact reviewed commit. Changes only Docker images.
set -eu; source "${0:A:h}/env.sh"
cd $REPO
git cat-file -e "$COMMIT^{commit}" 2>/dev/null || die "commit $COMMIT not found in $REPO"
[[ "$(git rev-parse "$COMMIT^{commit}")" == "$COMMIT" ]] || die "commit $COMMIT not found"
rm -rf $BUILD; mkdir -m 700 $BUILD
git archive $COMMIT factory/runner/agent-image factory/runner/container | tar -x -C $BUILD
print "source commit $COMMIT; launcher sha256 $(shasum -a 256 $BUILD/factory/runner/container/launcher.py | cut -c1-64)"
docker pull -q --platform linux/arm64 $NODE_BASE >/dev/null
id=$(docker image inspect --format '{{.Id}}' $NODE_BASE)
[[ "$id" == "$NODE_ID" || "$id" == "${NODE_ID_OK:-}" ]] || die "node base image ID is $id, expected the T004-recorded $NODE_ID. Review, then re-run with NODE_ID_OK=$id to accept explicitly."
digest=$(docker image inspect --format '{{index .RepoDigests 0}}' $NODE_BASE)
docker build -q --platform linux/arm64 --build-arg "NODE_BASE=$digest" -t $IMAGE $BUILD/factory/runner/agent-image
docker build -q --platform linux/arm64 --build-arg "NODE_BASE=$digest" -t $PROXY_IMAGE $BUILD/factory/runner/container
print "codex in image: $(docker run --rm --network none --entrypoint codex $IMAGE --version)"
print "BUILD OK ($IMAGE, $PROXY_IMAGE)"
