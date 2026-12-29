#!/bin/sh
# deploy_logos.sh — copies the logos of ONE country to the NAC and installs them,
# in one SSH connection (one password prompt). Runs on your computer (Linux, macOS,
# Git Bash / WSL on Windows).
#
# Usage:
#   sh deploy_logos.sh [--reboot] <COUNTRY> [root@192.168.4.2]
#   sh deploy_logos.sh --rollback [--reboot] <COUNTRY> [root@192.168.4.2]
#
# What it sends: stationLogos/<COUNTRY>/, stationLogos/<COUNTRY>.sha256 and the
# scripts install_logos.sh / rollback_logos.sh, into /tmp/new_radio_icons on the
# NAC (/tmp is in RAM and is emptied by the restart). Then it runs
# install_logos.sh <COUNTRY> there. Extra ssh options: SSH_OPTS="-p 22 -o ...".
set -eu

usage() {
    echo "Usage: sh $0 [--rollback] [--reboot] <COUNTRY> [user@host]   (default host root@192.168.4.2)" >&2
    exit 2
}

ACTION=install
REBOOT=""
CC=""
HOST=""
for arg in "$@"; do
    case "$arg" in
        --rollback) ACTION=rollback ;;
        --reboot) REBOOT="--reboot" ;;
        -*) usage ;;
        *)
            if [ -z "$CC" ]; then CC=$arg
            elif [ -z "$HOST" ]; then HOST=$arg
            else usage
            fi ;;
    esac
done
CC=$(printf '%s' "$CC" | tr 'a-z' 'A-Z')
case "$CC" in
    [A-Z][A-Z][A-Z]) ;;
    *) usage ;;
esac
HOST=${HOST:-root@192.168.4.2}
SSH_OPTS=${SSH_OPTS:-}

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
LOGOS="$SCRIPT_DIR/../stationLogos"

if [ "$ACTION" = rollback ]; then
    echo "Restoring the stock $CC logos on $HOST ..."
    # shellcheck disable=SC2086
    ssh $SSH_OPTS "$HOST" "sh -s -- $REBOOT $CC" < "$SCRIPT_DIR/rollback_logos.sh"
    exit $?
fi

[ -d "$LOGOS/$CC" ] || {
    echo "[ERROR] no logo folder $LOGOS/$CC (available: $(cd "$LOGOS" && ls -d */ 2>/dev/null | tr -d / | tr '\n' ' '))" >&2
    exit 1
}
SUMS=""
[ -f "$LOGOS/$CC.sha256" ] && SUMS="$CC.sha256"

files=$(ls -1 "$LOGOS/$CC" | wc -l | tr -d ' ')
size=$(du -sk "$LOGOS/$CC" | awk '{print int($1 / 1024)}')
echo "Sending $files files ($size MB) of $CC to $HOST:/tmp/new_radio_icons and installing them ..."

# One tar stream: logos + checksums + the two NAC scripts. COPYFILE_DISABLE keeps
# macOS from adding ._ files.
# shellcheck disable=SC2086
COPYFILE_DISABLE=1 tar -cf - -C "$LOGOS" "$CC" $SUMS -C "$SCRIPT_DIR" install_logos.sh rollback_logos.sh \
    | ssh $SSH_OPTS "$HOST" "rm -rf /tmp/new_radio_icons && mkdir -p /tmp/new_radio_icons && tar -xf - -C /tmp/new_radio_icons && { sh /tmp/new_radio_icons/install_logos.sh $REBOOT $CC; rc=\$?; rm -rf /tmp/new_radio_icons/$CC; exit \$rc; }"
