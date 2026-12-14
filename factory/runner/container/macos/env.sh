# Shared settings for the ADV-02 macOS scripts (source this file; it changes nothing by itself).
A=${${(%):-%x}:A:h}                       # this directory (scripts live in the repository)
REPO=${A:h:h:h:h}                         # repository root (factory/runner/container/macos -> root)
OPERATOR=${ADV02_OPERATOR:-$(id -un)}        # the account that owns Docker Desktop and runs these scripts
R=$HOME/factory-runtime                   # operator runtime directory (secrets, runner start scripts); never inside the repository
STATE=$R/adv02-state                      # logs and baselines stay outside the repository
mkdir -p -m 700 $STATE
# Exact commit that is built and installed: the commit checked out in this repository (override with ADV02_COMMIT).
COMMIT=${ADV02_COMMIT:-$(git -C $REPO rev-parse HEAD)}
BUILD=$R/adv02-build
WORKROOT=/Users/Shared/factory-work            # canonical path (no symlinks), outside both home directories
RUNNER_USER=factory-runner; RUN_UID=502; RUN_GID=20
SOCK=$HOME/.docker/run/docker.sock       # Docker Desktop socket (owned by the operator, unreachable for the runner)
DOCKER_BIN=/Applications/Docker.app/Contents/Resources/bin/docker
PINNED_DOCKER=/usr/local/libexec/factory/docker # root-owned copy used by the launcher
LAUNCHER=/usr/local/libexec/factory-agent
IMAGE=factory-agent:0.172.0
PROXY_IMAGE=factory-model-proxy:1
NODE_BASE=node:24.22.3-alpine
# Verified 2026-12-14: the T004 evidence (test-environment.md) has a one-character typo (...85d5). The local image, its repository
# digest and the parent of the T004 runtime image (factory-t004-codex:0.172.0-linux-arm64) all say ...85f5 (arm64, linux).
NODE_ID=sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5
PROXY_IP=172.30.245.2
SMOKE_SRC=/Users/factory-runner/factory/smoke-src
die() { print -u2 "ERROR: $*"; exit 1; }
# Always switch to / first: the runner account cannot read the operator's directories, so inheriting the caller's working
# directory would print getcwd warnings.
as_runner() { ( cd / && sudo -n -u $RUNNER_USER -H env -i PATH=/usr/bin:/bin HOME=/Users/$RUNNER_USER "$@" ); }
