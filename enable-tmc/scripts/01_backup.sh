#!/bin/sh
# 01_backup.sh - Sauvegarde persistante des fichiers originaux avant patch Enable Pay-TMC + BetterTrafic
set -eu

BACKUP_DIR=/Data/mnt-wt/enable_tmc_backup
NAV=/usr/bin/NavKitApp
LIB_NAV=/usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0
MCTX_DIR=/media/datastore_rw/nav/navengine/home

mkdir -p "$BACKUP_DIR"

if [ -f "$BACKUP_DIR/NavKitApp" ]; then
    echo "[SKIP] Sauvegarde déjà présente : $BACKUP_DIR/NavKitApp"
else
    cp -a "$NAV" "$BACKUP_DIR/NavKitApp"
    echo "[OK]   Sauvegardé : $BACKUP_DIR/NavKitApp"
fi

LIB_BASE=$(basename "$LIB_NAV")
if [ -f "$BACKUP_DIR/$LIB_BASE" ]; then
    echo "[SKIP] Sauvegarde déjà présente : $BACKUP_DIR/$LIB_BASE"
else
    cp -a "$LIB_NAV" "$BACKUP_DIR/$LIB_BASE"
    echo "[OK]   Sauvegardé : $BACKUP_DIR/$LIB_BASE"
fi

if [ ! -f "$BACKUP_DIR/mctx_state_before.txt" ]; then
    ls -la "$MCTX_DIR"/*mctx* > "$BACKUP_DIR/mctx_state_before.txt" 2>&1 || true
    echo "[OK]   État mctx.dat enregistré : $BACKUP_DIR/mctx_state_before.txt"
fi

sync
echo ""
echo "=== Contenu de $BACKUP_DIR ==="
sha256sum "$BACKUP_DIR/NavKitApp" "$BACKUP_DIR/$LIB_BASE"
cat "$BACKUP_DIR/mctx_state_before.txt"
