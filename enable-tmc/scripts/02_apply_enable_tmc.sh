#!/bin/sh
# 02_apply_enable_tmc.sh - Active Pay-TMC + BetterTrafic (NAC Wave4 44.07.33.32_NAC-r0)
set -eu

BACKUP_DIR=/Data/mnt-wt/enable_tmc_backup
NAV=/usr/bin/NavKitApp
LIB_NAV=/usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0
LIB_BASE=$(basename "$LIB_NAV")
MCTX_SRC=/usr/share/navkit/data/home/mctx.dat
MCTX_DIR=/media/datastore_rw/nav/navengine/home
EXPECTED_NAV_POST_SHA=be3c8422867ff426f89d013e5e3c393ba12ac8050c76610c37d9f0efe5fedaab
EXPECTED_LIB_POST_SHA=90ab46424a26e0e8af263ee86e9841d89a926a6a751c6a27503e303003f8017a

read_bytes() {
    file="$1"
    offset="$2"
    count="$3"
    dd if="$file" bs=1 skip="$offset" count="$count" 2>/dev/null | hexdump -ve '1/1 "%02x"'
}

# 1. Vérifier que les sauvegardes existent
if [ ! -f "$BACKUP_DIR/NavKitApp" ] || [ ! -f "$BACKUP_DIR/$LIB_BASE" ]; then
    echo "[ERREUR] Sauvegardes manquantes dans $BACKUP_DIR - exécutez 01_backup.sh d'abord !"
    exit 1
fi

# 2. Vérifier les octets avant patch
[ "$(read_bytes "$NAV" $((0x0379c4)) 4)" = "c78900eb" ] || {
    echo "[ERREUR] Offset 0x0379c4 inattendu dans $NAV (déjà patché ou firmware différent)"
    exit 1
}
[ "$(read_bytes "$LIB_NAV" $((0x5cf634)) 4)" = "1c00d0e5" ] || {
    echo "[ERREUR] Offset 0x5cf634 inattendu dans $LIB_NAV (déjà patché ou firmware différent)"
    exit 1
}
[ "$(read_bytes "$LIB_NAV" $((0x5d1af4)) 4)" = "1c20d0e5" ] || {
    echo "[ERREUR] Offset 0x5d1af4 inattendu dans $LIB_NAV (déjà patché ou firmware différent)"
    exit 1
}

# 3. Arrêter proprement GenKit et NavKit (évite Text file busy sur les binaires)
echo "=== Arrêt de genkit.service et navkit.service ==="
systemctl stop genkit.service navkit.service 2>/dev/null || true
sleep 1

# 4. Remontage RW de /
mount -o remount,rw /

# Helper atomique compatible BusyBox v1.21.1 (où dd ne supporte pas conv=notrunc)
patch_bytes_replace() {
    file="$1"
    offset="$2"
    nbytes="$3"
    hex_payload="$4"
    tmp="${file}.tmp.$$"
    head -c "$offset" "$file" > "$tmp"
    printf "$hex_payload" >> "$tmp"
    tail -c +"$((offset + nbytes + 1))" "$file" >> "$tmp"
    chmod 755 "$tmp"
    mv "$tmp" "$file"
}

patch_bytes_inplace() {
    file="$1"
    offset="$2"
    nbytes="$3"
    hex_payload="$4"
    tmp="${file}.tmp.$$"
    head -c "$offset" "$file" > "$tmp"
    printf "$hex_payload" >> "$tmp"
    tail -c +"$((offset + nbytes + 1))" "$file" >> "$tmp"
    cat "$tmp" > "$file"
    rm -f "$tmp"
}

restore_from_backup() {
    cp -a "$BACKUP_DIR/NavKitApp" "$NAV"
    chmod u+w "$LIB_NAV" 2>/dev/null || true
    cp -a "$BACKUP_DIR/$LIB_BASE" "$LIB_NAV"
    sync
    mount -o remount,ro / 2>/dev/null || true
}

# 5. Patch /usr/bin/NavKitApp (0x0379c4 : bl #0x620e8 -> nop)
patch_bytes_replace "$NAV" $((0x0379c4)) 4 '\x00\xf0\x20\xe3'

# 6. Patch /usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0
#    - CServicesActivator::liveServicesAllowed() (0x5cf634) : ldrb r0, [r0, #0x1c] -> mov r0, #1
#    - CServicesActivator::checkIfServicesStatesCanBeChanged() (0x5d1af4) : ldrb r2, [r0, #0x1c] -> mov r2, #1
chmod u+w "$LIB_NAV" 2>/dev/null || true
patch_bytes_inplace "$LIB_NAV" $((0x5cf634)) 4 '\x01\x00\xa0\xe3'
patch_bytes_inplace "$LIB_NAV" $((0x5d1af4)) 4 '\x01\x20\xa0\xe3'

# 7. Vérification des SHA-256 après patch
ACTUAL_NAV_SHA=$(sha256sum "$NAV" | awk '{print $1}')
ACTUAL_LIB_SHA=$(sha256sum "$LIB_NAV" | awk '{print $1}')
if [ "$ACTUAL_NAV_SHA" != "$EXPECTED_NAV_POST_SHA" ] || [ "$ACTUAL_LIB_SHA" != "$EXPECTED_LIB_POST_SHA" ]; then
    echo "[ERREUR] SHA-256 post-patch inattendu"
    echo "         NavKitApp                : $ACTUAL_NAV_SHA"
    echo "         libNavigationAppLogicLib : $ACTUAL_LIB_SHA"
    echo "         Restauration automatique depuis $BACKUP_DIR..."
    restore_from_backup
    exit 1
fi

# 8. Restauration de mctx.dat dans /media/datastore_rw/nav/navengine/home/
if [ -e "$MCTX_DIR/disabled_mctx.dat" ] && [ ! -e "$MCTX_DIR/mctx.dat" ]; then
    mv "$MCTX_DIR/disabled_mctx.dat" "$MCTX_DIR/mctx.dat"
    echo "[OK]   Renommé : disabled_mctx.dat -> mctx.dat"
elif [ ! -e "$MCTX_DIR/mctx.dat" ]; then
    ln -sf "$MCTX_SRC" "$MCTX_DIR/mctx.dat"
    echo "[OK]   Lien créé : $MCTX_DIR/mctx.dat -> $MCTX_SRC"
else
    echo "[OK]   $MCTX_DIR/mctx.dat déjà présent"
fi
rm -f "$MCTX_DIR/disabled_mctx.dat"

# 9. Sync & remontage RO
sync
mount -o remount,ro / 2>/dev/null || true

echo ""
echo "=== Patchs Enable Pay-TMC + BetterTrafic appliqués avec succès ==="
sha256sum "$NAV" "$LIB_NAV"
ls -la "$MCTX_DIR"/*mctx* 2>&1 || true
echo "Exécutez 'reboot' pour redémarrer NavKit avec les patchs actifs."
