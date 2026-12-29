#!/bin/sh
# install_logos.sh — installs the new_radio_icons logos of ONE country on the NAC.
#
# Usage (on the NAC, as root):
#   sh install_logos.sh [--reboot] <COUNTRY>      e.g.  sh install_logos.sh DEU
#
# <COUNTRY> is the logo folder name, as in stationLogos/ (FRA, DEU, ...).
# The logos are looked up next to this script, in this order:
#   ./<COUNTRY>/                 (layout of deploy_logos.sh and of a manual copy to /tmp/new_radio_icons)
#   ../stationLogos/<COUNTRY>/   (the whole new_radio_icons folder copied to the NAC)
# and <COUNTRY>.sha256 next to that folder, if present, is checked against every file.
#
# Steps: check the files, check free space, back up the stock logos once
# (/Data/mnt-wt/radio_logos_backup/<COUNTRY>), copy, check the copy, set the
# partition back to read-only. Only the folder of that one country is touched.
# Undo with rollback_logos.sh <COUNTRY>.
set -eu

STORE_ROOT=${NRI_STORE_ROOT:-/mnt/mmc_ovip/media/datastore/radio/stationLogos}
MOUNTPOINT=${NRI_MOUNTPOINT:-/mnt/mmc_ovip}
BACKUP_ROOT=${NRI_BACKUP_ROOT:-/Data/mnt-wt/radio_logos_backup}
# NRI_NO_REMOUNT=1 skips the remount (for tests on a PC).
NO_REMOUNT=${NRI_NO_REMOUNT:-0}

usage() {
    echo "Usage: sh $0 [--reboot] <COUNTRY>   (e.g. FRA, DEU)" >&2
    exit 2
}
die() {
    echo "[ERROR] $*" >&2
    exit 1
}
# Same content? (no cmp: not every BusyBox build of the NAC has it)
same() {
    [ "$(cat "$1")" = "$(cat "$2")" ]
}

REBOOT=0
CC=""
for arg in "$@"; do
    case "$arg" in
        --reboot) REBOOT=1 ;;
        -h|--help) usage ;;
        -*) usage ;;
        *) [ -z "$CC" ] || usage; CC=$arg ;;
    esac
done
CC=$(printf '%s' "$CC" | tr 'a-z' 'A-Z')
case "$CC" in
    [A-Z][A-Z][A-Z]) ;;
    *) usage ;;
esac

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
SRC=""
for cand in "$SCRIPT_DIR/$CC" "$SCRIPT_DIR/../stationLogos/$CC"; do
    if [ -d "$cand" ]; then
        SRC=$(cd "$cand" && pwd)
        break
    fi
done
[ -n "$SRC" ] || die "logo folder $CC not found next to $0 (expected $SCRIPT_DIR/$CC)"
SUMS="$SRC.sha256"
TARGET="$STORE_ROOT/$CC"
BACKUP="$BACKUP_ROOT/$CC"

[ -d "$TARGET" ] || die "$TARGET does not exist: $CC is not a logo folder of this NAC"

TMP=$(mktemp -d /tmp/nri_install.XXXXXX)
MOUNTED_RW=0
cleanup() {
    rm -rf "$TMP"
    if [ "$MOUNTED_RW" -eq 1 ]; then
        sync
        mount -o remount,ro "$MOUNTPOINT" 2>/dev/null || echo "[WARN] could not set $MOUNTPOINT back to read-only" >&2
    fi
}
trap cleanup EXIT
trap 'exit 1' INT TERM

echo "=== new_radio_icons: install $CC ==="
echo "    from $SRC"
echo "    to   $TARGET"

# 1. The files: only <code>.png / <code>.tga, always as pairs --------------------
ls -1 "$SRC" > "$TMP/names"
total=$(wc -l < "$TMP/names")
[ "$total" -gt 0 ] || die "$SRC is empty"
bad=$(grep -v -E '^[0-9A-Fa-f]{4}\.(png|tga)$' "$TMP/names" || true)
[ -z "$bad" ] || die "unexpected files in $SRC: $(echo $bad)"
png=$(grep -c '\.png$' "$TMP/names" || true)
tga=$(grep -c '\.tga$' "$TMP/names" || true)
sed 's/\.[a-z]*$//' "$TMP/names" | sort | uniq -c | awk '$1 != 2 {print $2}' > "$TMP/unpaired"
[ ! -s "$TMP/unpaired" ] || die "logos without their PNG/TGA partner: $(cat "$TMP/unpaired" | tr '\n' ' ')"
echo "[OK] $total files ($png PNG + $tga TGA)"

# 2. Checksums: the files arrived intact ----------------------------------------
(cd "$SRC" && sha256sum $(cat "$TMP/names")) | awk '{print $1, $2}' | sort -k2 > "$TMP/src.sum"
if [ -f "$SUMS" ]; then
    awk '{print $1, $2}' "$SUMS" | sort -k2 > "$TMP/ref.sum"
    if ! same "$TMP/src.sum" "$TMP/ref.sum"; then
        n_ref=$(wc -l < "$TMP/ref.sum")
        echo "[ERROR] the files do not match $(basename "$SUMS") ($n_ref files listed, $total present):" >&2
        awk 'NR == FNR {ref[$2] = $1; next}
             {seen[$2] = 1; if (!($2 in ref)) print "  not in the list: " $2; else if (ref[$2] != $1) print "  damaged:         " $2}
             END {for (n in ref) if (!(n in seen)) print "  missing:         " n}' \
            "$TMP/ref.sum" "$TMP/src.sum" | sort | head -20 >&2
        die "copy the $CC folder again"
    fi
    echo "[OK] all files match $(basename "$SUMS")"
else
    echo "[INFO] no $(basename "$SUMS") next to the folder: checksums not checked"
fi

# 3. Free space: what the copy adds, minus the files it replaces ------------------
# ls -ln: field 5 = size, field 9 = name.
ls -ln "$TARGET" | awk 'NF >= 9 {print $9, $5}' > "$TMP/old.size"
ls -ln "$SRC" | awk 'NF >= 9 {print $9, $5}' > "$TMP/new.size"
need_kb=$(awk 'NR == FNR {old[$1] = $2; next} {d += $2 - ($1 in old ? old[$1] : 0)} END {d = int(d / 1024) + 1024; print (d > 0 ? d : 0)}' "$TMP/old.size" "$TMP/new.size")
free_kb=$(df -Pk "$TARGET" | awk 'NR == 2 {print $4}')
[ "$free_kb" -ge "$need_kb" ] || die "not enough space on $MOUNTPOINT: $need_kb KB needed, $free_kb KB free"
echo "[OK] free space: $free_kb KB, needed: $need_kb KB"

# 4. Back up the stock logos (first installation only) ---------------------------
if [ -d "$BACKUP" ] && [ -n "$(ls -A "$BACKUP" 2>/dev/null)" ]; then
    echo "[OK] backup already there, kept: $BACKUP ($(ls -1 "$BACKUP" | wc -l) files)"
else
    mkdir -p "$BACKUP_ROOT"
    rm -rf "$BACKUP.partial"
    mkdir "$BACKUP.partial"
    if [ -n "$(ls -A "$TARGET")" ]; then
        cp -a "$TARGET"/. "$BACKUP.partial"/
    fi
    n_target=$(ls -1 "$TARGET" | wc -l)
    n_backup=$(ls -1 "$BACKUP.partial" | wc -l)
    [ "$n_target" -eq "$n_backup" ] || die "backup incomplete ($n_backup of $n_target files), nothing installed"
    rm -rf "$BACKUP"
    mv "$BACKUP.partial" "$BACKUP"
    sync
    echo "[OK] stock logos backed up: $BACKUP ($n_backup files)"
fi

# 5. Copy -------------------------------------------------------------------------
if [ "$NO_REMOUNT" != 1 ]; then
    if awk -v m="$MOUNTPOINT" '$2 == m {split($4, o, ","); for (i in o) if (o[i] == "rw") found = 1} END {exit !found}' /proc/mounts; then
        echo "[INFO] $MOUNTPOINT is already writable, it stays so"
    else
        mount -o remount,rw "$MOUNTPOINT"
        MOUNTED_RW=1
    fi
fi
cp -f "$SRC"/* "$TARGET"/
(cd "$TARGET" && chmod 0644 $(cat "$TMP/names"))
sync

# 6. Check the copy -----------------------------------------------------------------
(cd "$TARGET" && sha256sum $(cat "$TMP/names")) | awk '{print $1, $2}' | sort -k2 > "$TMP/dst.sum"
same "$TMP/src.sum" "$TMP/dst.sum" || die "the copied files differ from the source; run the script again, or rollback_logos.sh $CC"
echo "[OK] $total files copied and checked"

cleanup
MOUNTED_RW=0
trap - EXIT
echo "=== $CC installed. The new logos show after a restart of the NAC. ==="
if [ "$REBOOT" -eq 1 ]; then
    echo "Restarting the NAC ..."
    reboot
else
    echo "Restart now with: reboot"
fi
