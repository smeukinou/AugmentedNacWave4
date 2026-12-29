#!/bin/sh
# rollback_logos.sh — restores the stock logos of ONE country on the NAC.
#
# Usage (on the NAC, as root):
#   sh rollback_logos.sh [--reboot] <COUNTRY>      e.g.  sh rollback_logos.sh DEU
#
# Restores /Data/mnt-wt/radio_logos_backup/<COUNTRY> (made by install_logos.sh or
# by the manual procedure of the README) and removes the logos the module added,
# so the folder is exactly as the firmware shipped it.
set -eu

STORE_ROOT=${NRI_STORE_ROOT:-/mnt/mmc_ovip/media/datastore/radio/stationLogos}
MOUNTPOINT=${NRI_MOUNTPOINT:-/mnt/mmc_ovip}
BACKUP_ROOT=${NRI_BACKUP_ROOT:-/Data/mnt-wt/radio_logos_backup}
NO_REMOUNT=${NRI_NO_REMOUNT:-0}

usage() {
    echo "Usage: sh $0 [--reboot] <COUNTRY>   (e.g. FRA, DEU)" >&2
    exit 2
}
die() {
    echo "[ERROR] $*" >&2
    exit 1
}

REBOOT=0
CC=""
for arg in "$@"; do
    case "$arg" in
        --reboot) REBOOT=1 ;;
        -*) usage ;;
        *) [ -z "$CC" ] || usage; CC=$arg ;;
    esac
done
CC=$(printf '%s' "$CC" | tr 'a-z' 'A-Z')
case "$CC" in
    [A-Z][A-Z][A-Z]) ;;
    *) usage ;;
esac

TARGET="$STORE_ROOT/$CC"
BACKUP="$BACKUP_ROOT/$CC"
[ -d "$TARGET" ] || die "$TARGET does not exist"
[ -d "$BACKUP" ] && [ -n "$(ls -A "$BACKUP" 2>/dev/null)" ] || die "no backup in $BACKUP: nothing to restore"

MOUNTED_RW=0
cleanup() {
    if [ "$MOUNTED_RW" -eq 1 ]; then
        sync
        mount -o remount,ro "$MOUNTPOINT" 2>/dev/null || echo "[WARN] could not set $MOUNTPOINT back to read-only" >&2
    fi
}
trap cleanup EXIT
trap 'exit 1' INT TERM

echo "=== new_radio_icons: rollback $CC ($(ls -1 "$BACKUP" | wc -l) stock files in $BACKUP) ==="
if [ "$NO_REMOUNT" != 1 ]; then
    if ! awk -v m="$MOUNTPOINT" '$2 == m {split($4, o, ","); for (i in o) if (o[i] == "rw") found = 1} END {exit !found}' /proc/mounts; then
        mount -o remount,rw "$MOUNTPOINT"
        MOUNTED_RW=1
    fi
fi

# First put the stock files back, then remove what the firmware did not have:
# an interrupted run never leaves a stock logo missing.
cp -a "$BACKUP"/. "$TARGET"/
removed=0
for f in "$TARGET"/*; do
    [ -e "$f" ] || continue
    name=$(basename "$f")
    if [ ! -e "$BACKUP/$name" ]; then
        rm -f "$f"
        removed=$((removed + 1))
    fi
done
sync

n_target=$(ls -1 "$TARGET" | wc -l)
n_backup=$(ls -1 "$BACKUP" | wc -l)
[ "$n_target" -eq "$n_backup" ] || die "$TARGET has $n_target files, the backup $n_backup"
echo "[OK] $n_backup stock files restored, $removed added logos removed"

cleanup
MOUNTED_RW=0
trap - EXIT
echo "=== $CC restored. The backup stays in $BACKUP. ==="
if [ "$REBOOT" -eq 1 ]; then
    echo "Restarting the NAC ..."
    reboot
else
    echo "Restart now with: reboot"
fi
