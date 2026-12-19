#!/bin/sh
# 99_rollback.sh - Restaure /usr/bin/NavKitApp et libNavigationAppLogicLib.so.1.0.0 depuis /Data/mnt-wt/enable_tmc_backup
set -eu

BACKUP_DIR=/Data/mnt-wt/enable_tmc_backup
NAV=/usr/bin/NavKitApp
LIB_NAV=/usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0
LIB_BASE=$(basename "$LIB_NAV")

if [ ! -f "$BACKUP_DIR/NavKitApp" ] || [ ! -f "$BACKUP_DIR/$LIB_BASE" ]; then
    echo "[ERREUR] Sauvegarde introuvable dans $BACKUP_DIR"
    echo "         Fichiers requis : NavKitApp et $LIB_BASE"
    exit 1
fi

systemctl stop genkit.service navkit.service 2>/dev/null || true
sleep 1

mount -o remount,rw /
cp -a "$BACKUP_DIR/NavKitApp" "$NAV"
chmod u+w "$LIB_NAV" 2>/dev/null || true
cp -a "$BACKUP_DIR/$LIB_BASE" "$LIB_NAV"
sync
mount -o remount,ro / 2>/dev/null || true

echo "=== Restauration terminée ==="
sha256sum "$NAV" "$LIB_NAV"
echo "Attendu :"
echo "  aed78b5b212e0f084f2bd6cfdc63bb46a0bfff378cedc2c225e1ac32887573df  $NAV"
echo "  656c54691cf840ab43aa67b01378dd50108bc83565bac09a068d4d6c5c1f31fb  $LIB_NAV"
echo "Exécutez 'reboot' pour redémarrer sur la configuration d'origine."
