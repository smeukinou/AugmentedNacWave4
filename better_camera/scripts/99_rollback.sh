#!/bin/sh
# 99_rollback.sh — Supprime Better Camera v2 et restaure le comportement d'origine
set -eu

BACKUP_DIR=/Data/mnt-wt/better_camera_backup
DROPIN_PA=/etc/systemd/system/ovip-parking-aid.service.d/10-better-camera.conf
DROPIN_HMI=/etc/systemd/system/ovip-sys-hmi-uifwkappprocess.service.d/10-better-camera.conf
DROPIN_DRIVE=/etc/systemd/system/ovip-sys-veh-drive-app.service.d/10-better-camera.conf
LIB_BC=/usr/lib/ovip/Vehicle/libbetter_camera.so
LIB_HMI=/usr/lib/ovip/Vehicle/libbetter_camera_hmi.so
LIB_DRIVE_HOOK=/usr/lib/ovip/Vehicle/libbetter_camera_drive.so
LIB_DRIVE=/usr/lib/ovip/Vehicle/DriveHMILib/libDriveHMILib.so.1.0.0
QML_DIR=/mnt/mmc_ovip/media/datastore/ui/HMIApplications/Vehicle/DriveHMILib/qml/DriveHMILib
QML_FILES="DRIVE_0158SkinLogic.qml DRIVE_0166SkinLogic.qml DRIVE_0167SkinLogic.qml DRIVE_3644SkinLogic.qml DRIVE_3783SkinLogic.qml"
CONF=/etc/better_camera.conf

mount -o remount,rw /

rm -f "$DROPIN_PA" "$DROPIN_HMI" "$DROPIN_DRIVE" "$LIB_BC" "$LIB_HMI" "$LIB_DRIVE_HOOK" "$CONF"
rmdir /etc/systemd/system/ovip-parking-aid.service.d 2>/dev/null || true
rmdir /etc/systemd/system/ovip-sys-hmi-uifwkappprocess.service.d 2>/dev/null || true
rmdir /etc/systemd/system/ovip-sys-veh-drive-app.service.d 2>/dev/null || true

if [ -f "$BACKUP_DIR/libDriveHMILib.so.1.0.0" ]; then
    chmod u+w "$LIB_DRIVE" 2>/dev/null || true
    cp -a "$BACKUP_DIR/libDriveHMILib.so.1.0.0" "$LIB_DRIVE"
    echo "[OK] Restauré : $LIB_DRIVE"
fi

restored_qml=0
for qml_name in $QML_FILES; do
    if [ -f "$BACKUP_DIR/$qml_name" ]; then
        if [ "$restored_qml" -eq 0 ]; then
            mount -o remount,rw /mnt/mmc_ovip
            restored_qml=1
        fi
        cp -a "$BACKUP_DIR/$qml_name" "$QML_DIR/$qml_name"
        echo "[OK] Restauré : $QML_DIR/$qml_name"
    fi
done
if [ "$restored_qml" -eq 1 ]; then
    sync
    mount -o remount,ro /mnt/mmc_ovip 2>/dev/null || true
fi

sync
mount -o remount,ro / 2>/dev/null || true

systemctl daemon-reload
systemctl restart ovip-parking-aid.service || true
rm -f /tmp/better_camera.log /tmp/better_camera_drive.log

echo "=== Restauration terminée ==="
echo "Exécutez 'reboot' pour restaurer complètement l'affichage caméra et les bandeaux Z5 d'origine."
