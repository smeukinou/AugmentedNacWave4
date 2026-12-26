#!/bin/sh
# 01_backup.sh — Sauvegarde persistante avant installation Better Camera v2
set -eu

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
BACKUP_DIR=/Data/mnt-wt/better_camera_backup
QML_DIR=/mnt/mmc_ovip/media/datastore/ui/HMIApplications/Vehicle/DriveHMILib/qml/DriveHMILib
QML_FILES="DRIVE_0158SkinLogic.qml DRIVE_0166SkinLogic.qml DRIVE_0167SkinLogic.qml DRIVE_3644SkinLogic.qml DRIVE_3783SkinLogic.qml"

mkdir -p "$BACKUP_DIR"

backup_file() {
    src="$1"
    dst="$BACKUP_DIR/$(basename "$src")"
    if [ ! -f "$src" ]; then
        echo "[SKIP] Absent : $src"
    elif [ -f "$dst" ]; then
        echo "[SKIP] Sauvegarde déjà présente : $dst"
    else
        cp -a "$src" "$dst"
        echo "[OK]   Sauvegardé : $dst"
    fi
}

backup_file /etc/systemd/system/ovip-parking-aid.service
for qml_name in $QML_FILES; do
    backup_file "$QML_DIR/$qml_name"
done

if [ -f "$SCRIPT_DIR/99_rollback.sh" ]; then
    cp -f "$SCRIPT_DIR/99_rollback.sh" "$BACKUP_DIR/99_rollback.sh"
    chmod 755 "$BACKUP_DIR/99_rollback.sh"
    echo "[OK]   Script de rollback copié : $BACKUP_DIR/99_rollback.sh"
else
    echo "[ERREUR] $SCRIPT_DIR/99_rollback.sh introuvable"
    exit 1
fi

sha256sum /usr/bin/ovip/Vehicle/parkaid /usr/lib/ovip/Vehicle/libVP1.so /usr/lib/ovip/Vehicle/libVP2.so /usr/lib/ovip/Vehicle/libvpcore_g*.so \
    "$QML_DIR/DRIVE_0158SkinLogic.qml" "$QML_DIR/DRIVE_0166SkinLogic.qml" "$QML_DIR/DRIVE_0167SkinLogic.qml" "$QML_DIR/DRIVE_3644SkinLogic.qml" "$QML_DIR/DRIVE_3783SkinLogic.qml" \
    > "$BACKUP_DIR/stock.sha256" 2>/dev/null || true
sync

echo ""
echo "=== Contenu de $BACKUP_DIR ==="
ls -la "$BACKUP_DIR"
