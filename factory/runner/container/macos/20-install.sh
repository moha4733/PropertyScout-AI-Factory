#!/bin/zsh
# Step 2 (needs your sudo password): install the root-owned launcher, config, sudoers rule, pinned docker CLI, work root and the
# container-mode runner start files. Refuses to run while the runner is up, and refuses to overwrite any file it did not install
# itself (tracked by a root-owned manifest of SHA-256 hashes). Nothing in either home directory is changed.
set -eu; source "${0:A:h}/env.sh"
[[ $(id -u) -ne 0 ]] || die "run as your normal user; the script calls sudo itself"
pgrep -f 'factory\.runner' >/dev/null && die "the runner is running; stop it first (Ctrl-C in its terminal), then re-run"
[[ -f $BUILD/factory/runner/container/launcher.py ]] || die "run 10-build.sh first"
[[ -x $DOCKER_BIN ]] && /usr/bin/codesign --verify --strict $DOCKER_BIN || die "Docker CLI missing or not validly signed"
MANIFEST=/usr/local/libexec/factory/adv02.manifest
T=$(mktemp -d); trap 'rm -rf $T' EXIT
C=$BUILD/factory/runner/container

# Trusted locations: every directory on the path must be root-owned and not writable by group/others.
trusted_dir() { local d=$(python3 -I -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' $1) o m
  while [[ $d != / ]]; do o=$(stat -f %Su $d); m=$(stat -f %Lp $d); [[ $o == root && ${m: -2} != *[2367]* ]] || die "untrusted directory $d ($o, $m)"; d=${d:h}; done; }
for d in /usr/local/libexec/factory /etc/sudoers.d /etc; do trusted_dir $d; done

# Never overwrite something we did not install.
ours() { [[ -e $1 || -L $1 ]] || return 0; [[ -f $MANIFEST && -f $1 && ! -L $1 ]] || return 1
  local want=$(awk -v p="$1" '$2==p{print $1}' $MANIFEST); [[ -n $want && "$(sudo shasum -a 256 $1 | cut -c1-64)" == "$want" ]]; }
FILES=($PINNED_DOCKER $LAUNCHER /etc/factory-agent.json /etc/sudoers.d/factory-agent /usr/local/libexec/factory/run-runner-container.sh)
sudo -v
for f in $FILES; do ours $f || die "$f already exists and is not an unmodified file of this installation; refusing to overwrite it"; done
[[ -e $R/start-runner-container.sh ]] && { [[ -f $MANIFEST ]] && [[ "$(shasum -a 256 $R/start-runner-container.sh | cut -c1-64)" == "$(awk -v p=$R/start-runner-container.sh '$2==p{print $1}' $MANIFEST)" ]] || die "$R/start-runner-container.sh exists and is not ours"; }
[[ ! -e $WORKROOT ]] || { [[ -f $MANIFEST ]] && grep -q "^dir  $WORKROOT\$" $MANIFEST || die "$WORKROOT already exists and was not created by this installation"; }

# Launcher: installed byte for byte from the reviewed commit. It uses the root-owned Docker CLI copy and pins its mount sources.
print "== launcher: $(shasum -a 256 $C/launcher.py | cut -c1-16)... from commit $COMMIT"
grep -q "^DOCKER = '$PINNED_DOCKER'" $C/launcher.py || die "launcher.py does not use $PINNED_DOCKER"
/usr/bin/python3 -m py_compile $C/launcher.py && rm -rf $C/__pycache__
cp $C/launcher.py $T/factory-agent
python3 -I - "$T/factory-agent.json" <<PY
import json, sys
json.dump({'work_root': '$WORKROOT', 'docker_host': 'unix://$SOCK', 'uid': $RUN_UID, 'gid': $RUN_GID, 'image': '$IMAGE'}, open(sys.argv[1], 'w'), indent=2)
PY
print "$RUNNER_USER ALL=(root) NOPASSWD: $LAUNCHER" > $T/sudoers
# Derived runner start files: verify that ONLY the intended lines differ.
sed -e 's#--work-root $HOME/factory/worktrees#--work-root '$WORKROOT' --container#' /usr/local/libexec/factory/run-runner.sh > $T/run-runner-container.sh
sed -e 's#,FACTORY_CODEX_API_KEY##' -e '/FACTORY_CODEX_API_KEY/d' -e 's#run-runner.sh#run-runner-container.sh#' $R/start-runner-isolated.sh > $T/start-runner-container.sh
[[ $(diff /usr/local/libexec/factory/run-runner.sh $T/run-runner-container.sh | grep -c '^[<>]') -eq 2 ]] && grep -q -- '--container' $T/run-runner-container.sh || die "unexpected runner launcher derivation"
[[ $(diff $R/start-runner-isolated.sh $T/start-runner-container.sh | grep -c '^[<>]') -eq 3 ]] || die "unexpected start script derivation"
for v in FACTORY_RUNNER_TOKEN FACTORY_GITHUB_TOKEN FACTORY_DELIVERY_TOKEN; do grep -q "export $v=" $T/start-runner-container.sh || die "start script lost $v"; done
grep -q 'exec sudo -u factory-runner -H --preserve-env=FACTORY_RUNNER_TOKEN,FACTORY_GITHUB_TOKEN,FACTORY_DELIVERY_TOKEN /usr/local/libexec/factory/run-runner-container.sh' $T/start-runner-container.sh || die "start script exec line changed unexpectedly"
print "\n== derived start files (diff against the originals):"
diff /usr/local/libexec/factory/run-runner.sh $T/run-runner-container.sh | grep '^[<>]' || true
diff $R/start-runner-isolated.sh $T/start-runner-container.sh | grep '^[<>]' | sed 's/\(TOKEN=\).*/\1.../' || true
print "\n== plan (root:wheel unless noted):"
print "  $PINNED_DOCKER  (copy of the signed Docker CLI)    $LAUNCHER  (patched launcher)"
print "  /etc/factory-agent.json 600   /etc/sudoers.d/factory-agent 440   /usr/local/libexec/factory/run-runner-container.sh 755"
print "  $WORKROOT: owner $RUNNER_USER, mode 700, ACL entries for $OPERATOR and $RUNNER_USER only; manifest $MANIFEST"
print "  $R/start-runner-container.sh (yours)"
stat -f '%N %Lp %Su:%Sg' $HOME /Users/$RUNNER_USER > $STATE/home-perms.before
read -q "?Proceed with the privileged installation? [y/N] " || { print "\naborted"; exit 1; }; print
sudo visudo -cf $T/sudoers >/dev/null || die "sudoers syntax check failed"
sudo install -o root -g wheel -m 755 $DOCKER_BIN $PINNED_DOCKER
sudo install -o root -g wheel -m 755 $T/factory-agent $LAUNCHER
sudo install -o root -g wheel -m 600 $T/factory-agent.json /etc/factory-agent.json
sudo install -o root -g wheel -m 440 $T/sudoers /etc/sudoers.d/factory-agent
sudo install -o root -g wheel -m 755 $T/run-runner-container.sh /usr/local/libexec/factory/run-runner-container.sh
install -m 700 $T/start-runner-container.sh $R/start-runner-container.sh
if [[ ! -e $WORKROOT ]]; then sudo install -d -o $RUNNER_USER -g staff -m 700 $WORKROOT; fi
ACE="allow list,add_file,search,add_subdirectory,delete_child,delete,readattr,writeattr,readextattr,writeextattr,readsecurity,file_inherit,directory_inherit"
sudo chmod -N $WORKROOT
sudo chmod +a "user:$OPERATOR $ACE" $WORKROOT
sudo chmod +a "user:$RUNNER_USER $ACE" $WORKROOT
{ for f in $FILES; do print -r -- "$(sudo shasum -a 256 $f | cut -c1-64)  $f"; done
  print -r -- "$(shasum -a 256 $R/start-runner-container.sh | cut -c1-64)  $R/start-runner-container.sh"
  print -r -- "dir  $WORKROOT"; } > $T/manifest
sudo install -o root -g wheel -m 644 $T/manifest $MANIFEST
print "\n== verification"
sudo -l -U $RUNNER_USER | sed -n '/may run/,$p'
ls -ld $LAUNCHER /etc/factory-agent.json /etc/sudoers.d/factory-agent $PINNED_DOCKER $WORKROOT | awk '{print $1,$3,$4,$9}'
ACES=$(ls -led $WORKROOT | grep -c '^ [0-9]*: user:'); [[ $ACES -eq 2 && "$(stat -f %Lp:%Su $WORKROOT)" == 700:$RUNNER_USER ]] || die "work root permissions are not as intended"
ls -led $WORKROOT | sed -n '2,3p' | cut -c1-80
print "INSTALL OK"
