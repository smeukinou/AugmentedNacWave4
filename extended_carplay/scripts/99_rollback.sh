#!/bin/sh
# 99_rollback.sh — Restaure tous les fichiers originaux depuis /Data/mnt-wt/extended_carplay_backup
set -eu

BACKUP_DIR=/Data/mnt-wt/extended_carplay_backup
MANIFEST="$BACKUP_DIR/manifest.txt"
Z5_DIR=/mnt/mmc_ovip/media/datastore/ui/HMIApplications/UIFramework/UIFwkApplications/HMIInternalApplication/qml/StatusBar
LIB_HMI=/usr/share/ovip/CarPlayHMILib/libCarPlayHMILib.so.1.0.0
LIB_AL=/usr/lib/ovip/Conn/libCarPlayAL.so.1.0.0
LIB_IA=/usr/lib/ovip/HMIInternal/HMIInternalApplication/libHMIInternalApplication.so.1.0.0
LIB_PHONE=/usr/lib/ovip/Conn/libPhoneHMILib.so.1.0.0

mount -o remount,rw /

# Compatibilité anciens backups uniquement (les versions actuelles ne modifient plus ScreenAreas.ini)
[ -f "$BACKUP_DIR/ScreenAreas.ini" ] && cp -a "$BACKUP_DIR/ScreenAreas.ini" /usr/share/ovip/ScreenManager/ScreenAreas.ini
[ -f "$BACKUP_DIR/libCarPlayHMILib.so.1.0.0" ] && cp -a "$BACKUP_DIR/libCarPlayHMILib.so.1.0.0" "$LIB_HMI"
[ -f "$BACKUP_DIR/libCarPlayAL.so.1.0.0" ] && { chmod u+w "$LIB_AL" 2>/dev/null || true; cp -a "$BACKUP_DIR/libCarPlayAL.so.1.0.0" "$LIB_AL"; }
[ -f "$BACKUP_DIR/libHMIInternalApplication.so.1.0.0" ] && cp -a "$BACKUP_DIR/libHMIInternalApplication.so.1.0.0" "$LIB_IA"
[ -f "$BACKUP_DIR/libPhoneHMILib.so.1.0.0" ] && cp -a "$BACKUP_DIR/libPhoneHMILib.so.1.0.0" "$LIB_PHONE"

if [ -f "$BACKUP_DIR/LWHDScreenUILogicZ5.qml" ] || [ -f "$BACKUP_DIR/RWHDScreenUILogicZ5.qml" ]; then
    mount -o remount,rw /mnt/mmc_ovip
    [ -f "$BACKUP_DIR/LWHDScreenUILogicZ5.qml" ] && cp -a "$BACKUP_DIR/LWHDScreenUILogicZ5.qml" "$Z5_DIR/LWHDScreenUILogicZ5.qml"
    [ -f "$BACKUP_DIR/RWHDScreenUILogicZ5.qml" ] && cp -a "$BACKUP_DIR/RWHDScreenUILogicZ5.qml" "$Z5_DIR/RWHDScreenUILogicZ5.qml"
    sync
    mount -o remount,ro /mnt/mmc_ovip 2>/dev/null || true
fi

sync
mount -o remount,ro / 2>/dev/null || true

echo "=== Restauration terminée ==="
sha256sum "$LIB_HMI" "$LIB_AL" "$LIB_IA" "$LIB_PHONE"

if [ -f "$MANIFEST" ]; then
    echo ""
    echo "=== Vérification post-restauration (manifeste) ==="
    MANIFEST_PROFILE=$(sed -n 's/^profile=//p' "$MANIFEST" | head -n 1)
    [ -n "$MANIFEST_PROFILE" ] && echo "Profil sauvegardé : $MANIFEST_PROFILE"
    FAIL=0
    check_restored() {
        file="$1"
        base=$(basename "$file")
        expected=$(sed -n "s/^$base=//p" "$MANIFEST" | head -n 1)
        [ -n "$expected" ] || return 0
        actual=$(sha256sum "$file" 2>/dev/null | awk '{print $1}')
        if [ "$actual" = "$expected" ]; then
            echo "[OK]   $base"
        else
            echo "[FAIL] $base (attendu $expected, actuel $actual)"
            FAIL=1
        fi
    }
    check_restored "$LIB_HMI"
    check_restored "$LIB_AL"
    check_restored "$LIB_IA"
    check_restored "$LIB_PHONE"
    if [ "$FAIL" -ne 0 ]; then
        echo "[ERREUR] Les fichiers restaurés ne correspondent pas au manifeste."
        exit 1
    fi
    echo "SHA-256 restaurés conformes au manifeste."
fi

echo "Exécutez 'reboot' pour redémarrer sur la configuration d'origine."
