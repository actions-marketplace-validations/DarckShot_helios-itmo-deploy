#!/usr/bin/env bash
set -euo pipefail

fail() {
    printf '::error::%s\n' "$1" >&2
    exit 1
}

[[ ${DEPLOY_HOST:-} =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || fail 'Invalid SSH host'
[[ ${DEPLOY_USER:-} =~ ^[A-Za-z_][A-Za-z0-9_-]*$ ]] || fail 'Invalid SSH login'
[[ ${DEPLOY_PORT:-} =~ ^[0-9]{1,5}$ ]] || fail 'Invalid SSH port'
(( 10#$DEPLOY_PORT >= 1 && 10#$DEPLOY_PORT <= 65535 )) || fail 'Invalid SSH port'
[[ -n ${DEPLOY_KEY:-} && -n ${DEPLOY_KNOWN_HOSTS:-} ]] || fail 'Provide both SSH key and known_hosts'

# Only plain path components are accepted because rsync passes the path to a remote shell.
destination=${DEPLOY_DESTINATION:-}
destination=${destination%/}
component='[A-Za-z0-9_][A-Za-z0-9_.-]*'
[[ $destination =~ ^/?$component(/$component)+$ ]] || fail 'Use a dedicated remote subdirectory'
remote="$DEPLOY_USER@$DEPLOY_HOST:$destination/"

[[ -n ${DEPLOY_SOURCE:-} ]] || fail 'Provide a local source directory'
source=$(CDPATH= cd -- "$DEPLOY_SOURCE" 2>/dev/null && pwd -P) || fail 'Source directory is inaccessible'
[[ $source != / ]] || fail 'Use a dedicated local source directory'

options=(-rtz --delay-updates --chmod=D755,F644)
case ${DEPLOY_DELETE:-false} in
    false) ;;
    true)
        # An empty build must not erase a published site.
        [[ -n $(find "$source" -type f -print -quit) ]] || fail 'Deletion requires a source containing regular files'
        options+=(--delete-delay)
        ;;
    *) fail 'delete must be true or false' ;;
esac

umask 077
ssh_dir=$(mktemp -d /tmp/helios-deploy.XXXXXXXXXX)
trap 'rm -rf -- "$ssh_dir"' EXIT
printf '%s\n' "$DEPLOY_KEY" > "$ssh_dir/key"
printf '%s\n' "$DEPLOY_KNOWN_HOSTS" > "$ssh_dir/known_hosts"
unset DEPLOY_KEY DEPLOY_KNOWN_HOSTS

ssh_command="ssh -p $((10#$DEPLOY_PORT)) -i $ssh_dir/key -o BatchMode=yes"
ssh_command+=" -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$ssh_dir/known_hosts"
rsync "${options[@]}" -e "$ssh_command" -- "$source/" "$remote"
printf 'destination=%s\n' "$remote" >> "$GITHUB_OUTPUT"
