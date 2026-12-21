#!/bin/sh
# 02_apply_extended_carplay.sh — Applique les patchs CarPlay Fullscreen 1920x720
# Profils pris en charge : NAC Wave4 44.07.33.32_NAC-r0 et 42.03.33.42_NAC-r0
set -eu

BACKUP_DIR=/Data/mnt-wt/extended_carplay_backup
LIB_HMI=/usr/share/ovip/CarPlayHMILib/libCarPlayHMILib.so.1.0.0
LIB_AL=/usr/lib/ovip/Conn/libCarPlayAL.so.1.0.0
LIB_IA=/usr/lib/ovip/HMIInternal/HMIInternalApplication/libHMIInternalApplication.so.1.0.0
LIB_PHONE=/usr/lib/ovip/Conn/libPhoneHMILib.so.1.0.0

# 1. Vérifier que les sauvegardes existent
for base in libCarPlayHMILib.so.1.0.0 libCarPlayAL.so.1.0.0 libHMIInternalApplication.so.1.0.0 libPhoneHMILib.so.1.0.0; do
    if [ ! -f "$BACKUP_DIR/$base" ]; then
        echo "[ERREUR] Sauvegarde manquante : $BACKUP_DIR/$base — exécutez 01_backup.sh d'abord !"
        exit 1
    fi
done

# 2. Détecter le profil firmware à partir des SHA-256 des fichiers actuels
sha_of() {
    sha256sum "$1" 2>/dev/null | awk '{print $1}'
}

HMI_SHA=$(sha_of "$LIB_HMI")
AL_SHA=$(sha_of "$LIB_AL")
IA_SHA=$(sha_of "$LIB_IA")
PHONE_SHA=$(sha_of "$LIB_PHONE")

PROFILE=""
case "$HMI_SHA:$AL_SHA:$IA_SHA:$PHONE_SHA" in
    "6841e16cdba3536285cbc9f2ebaaed29dffe1567aa2b7b9b72217464b6288245:d413022b0a324ac14c890c90892cc3ba246786a1d2e7e36a366f03d4d7c18377:aa2364a06f826f4562da9aa063e6909fadd9ac30287f1a8337671b18101483b6:414cd00aae1e177f056e219dcc5126bf91e9754926c4bbaacb1c85a927c066eb")
        PROFILE="44.07.33.32_NAC-r0"
        ;;
    "e9e63c9a369f923691f75073532d3d464c5fc92b0c33d9d8c139b5ee89eba8e6:de3fa63d87b7902cdeabe7d64ed0e5f12f29a92526f7d13ff0f23793ec74c732:a1092fe43d2ccc8c2fb9f824946c3ad30d01286b643ac5325d3cb11f28d4c1b9:8e95f80e3590219f92a06226c1a725d7306d06f4debbeeec255d3c23a69bb95d")
        PROFILE="42.03.33.42_NAC-r0"
        ;;
    "e1457407cbdb8200f987b898ac314498b74711547e57c95024409b6186393024:d043f2bdc1bfefccae3e43dc945e4a5ea5e451e003ec62e03b14bb66f22b5e21:f3a63b44bc4aad5bdaa24e8a8f14030d4771e603c9b251e7a3ff69606fbb0a87:97d9ab1669c5a998755b7da526dedebc3f0ad0b3e55718bd0b4874b9e4ad9bc7")
        echo "[ERREUR] Patch déjà appliqué (profil 44.07.33.32_NAC-r0) — exécutez 99_rollback.sh d'abord."
        exit 1
        ;;
    "917fee1acec675791bf4136f781aa15d4f66770507a8aac82464617abd00d59c:950a43cf6b5749dc0ac19bd9c60105d358f659d1d7d32aa1bf528fd64c1cecac:363824b54d7e00b7912abb760b5cc531b3ad0b357bcada79eefcb888784507c0:a1660005a43683c82f8c7d21c7610343f9153a3c91f08c2e07215938f0f4fb51")
        echo "[ERREUR] Patch déjà appliqué (profil 42.03.33.42_NAC-r0) — exécutez 99_rollback.sh d'abord."
        exit 1
        ;;
esac

if [ -z "$PROFILE" ]; then
    echo "[ERREUR] Profil firmware non reconnu ou fichiers déjà modifiés — lancez 00_preflight_check.sh."
    echo "         $LIB_HMI : $HMI_SHA"
    echo "         $LIB_AL  : $AL_SHA"
    echo "         $LIB_IA  : $IA_SHA"
    echo "         $LIB_PHONE : $PHONE_SHA"
    exit 1
fi

echo "Profil détecté : $PROFILE"

# 3. Paramètres propres au profil
if [ "$PROFILE" = "44.07.33.32_NAC-r0" ]; then
    IS_OFF=0x032170; IS_ORIG=0170a093
    VA_OFF=0x03f52c;  VA_ORIG=0120a01308109ce50220a0030500a0e1cce18de58158ffeb
    SS_OFF=0x043868;  SS_ORIG=f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2
    AL12_OFF=0x0958b0
    AL10_OFF=0x096548
    IA_OFF=0x01de70
    PHONE_OFF=0x057b20
    SHA_HMI_PATCHED=e1457407cbdb8200f987b898ac314498b74711547e57c95024409b6186393024
    SHA_AL_PATCHED=d043f2bdc1bfefccae3e43dc945e4a5ea5e451e003ec62e03b14bb66f22b5e21
    SHA_IA_PATCHED=f3a63b44bc4aad5bdaa24e8a8f14030d4771e603c9b251e7a3ff69606fbb0a87
    SHA_PHONE_PATCHED=97d9ab1669c5a998755b7da526dedebc3f0ad0b3e55718bd0b4874b9e4ad9bc7
else
    IS_OFF=0x031ef8; IS_ORIG=0170a093
    VA_OFF=0x03de64;  VA_ORIG=0120a01308109ce50220a0030500a0e1cce18de5075effeb
    SS_OFF=0x041734;  SS_ORIG=f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2
    AL12_OFF=0x0b936c
    AL10_OFF=0x0ba004
    IA_OFF=0x01dd0c
    PHONE_OFF=0x057b6c
    SHA_HMI_PATCHED=917fee1acec675791bf4136f781aa15d4f66770507a8aac82464617abd00d59c
    SHA_AL_PATCHED=950a43cf6b5749dc0ac19bd9c60105d358f659d1d7d32aa1bf528fd64c1cecac
    SHA_IA_PATCHED=363824b54d7e00b7912abb760b5cc531b3ad0b357bcada79eefcb888784507c0
    SHA_PHONE_PATCHED=a1660005a43683c82f8c7d21c7610343f9153a3c91f08c2e07215938f0f4fb51
fi

# 4. Vérifier les octets originaux avant patch
check_orig_bytes() {
    file="$1"
    offset="$2"
    count="$3"
    expected="$4"
    actual=$(dd if="$file" bs=1 skip=$((offset)) count="$count" 2>/dev/null | hexdump -ve '1/1 "%02x"')
    [ "$actual" = "$expected" ] || {
        echo "[ERREUR] $(basename "$file") @ $offset inattendu (attendu $expected, actuel $actual) — faites 99_rollback.sh d'abord"
        exit 1
    }
}

check_orig_bytes "$LIB_HMI"   "$IS_OFF"    4  "$IS_ORIG"
check_orig_bytes "$LIB_HMI"   "$VA_OFF"   24  "$VA_ORIG"
check_orig_bytes "$LIB_HMI"   "$SS_OFF"   24  "$SS_ORIG"
check_orig_bytes "$LIB_AL"    "$AL12_OFF"  4  b780a0e3
check_orig_bytes "$LIB_AL"    "$AL10_OFF"  4  9980a0e3
check_orig_bytes "$LIB_IA"    "$IA_OFF"   48  000052e3000098e524008de50600001a244095e5060054e37100000a070054e3040054137040d5050000000a0140a0e3
check_orig_bytes "$LIB_PHONE" "$PHONE_OFF" 4  34609605

# 5. Remontage RW de /
mount -o remount,rw /

# Helper atomique compatible BusyBox v1.21.1 (où dd ne supporte pas conv=notrunc)
patch_bytes() {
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

# 6. Patch libCarPlayHMILib.so.1.0.0 :
#    - isOffsetNeeded() -> false (supprime les marges de 40 px à gauche et 40 px à droite sur WHD)
#    - getVisibleArea(bool) et getScreenSize(ScreenStatus) -> QRect(0, 0, 1919, 719) (1920x720)
chmod u+w "$LIB_HMI" 2>/dev/null || true
patch_bytes "$LIB_HMI" $((IS_OFF)) 4  '\x00\x70\xa0\x93'
patch_bytes "$LIB_HMI" $((VA_OFF)) 24 '\xcc\xe1\x8d\xe5\x00\x00\xa0\xe3\x00\x10\xa0\xe3\x7f\x27\x00\xe3\xcf\x32\x00\xe3\x0f\x00\x85\xe8'
patch_bytes "$LIB_HMI" $((SS_OFF)) 24 '\x00\x10\xa0\xe3\x00\x20\xa0\xe3\x7f\x37\x00\xe3\xcf\xc2\x00\xe3\x0e\x10\x80\xe8\x1e\xff\x2f\xe1'

# 7. Patch libCarPlayAL.so.1.0.0 :
#    - 12.3" HD : widthPhysical 183 mm -> 288 mm (0x120) pour hauteur 109 mm
#    - 10.25" HD : widthPhysical 153 mm -> 243 mm (0xf3) pour hauteur 91 mm (ratio 2.670 = pixels carrés)
chmod u+w "$LIB_AL" 2>/dev/null || true
patch_bytes "$LIB_AL" $((AL12_OFF)) 4 '\x12\x8e\xa0\xe3'
patch_bytes "$LIB_AL" $((AL10_OFF)) 4 '\xf3\x80\xa0\xe3'
chmod 555 "$LIB_AL" 2>/dev/null || true

# 8. Patch libHMIInternalApplication.so.1.0.0 :
#    - CStatusLineManager::isStatusLineAllowed() : retourne false sur WHD lorsque state==OFFBOARD (6) && offboardType==CARPLAY (1),
#      ce qui fait appeler nativement ScreenManager::requestHide(LWHDStatusBar) et requestHide(RWHDStatusBar) dans showWHDStatusBar().
chmod u+w "$LIB_IA" 2>/dev/null || true
patch_bytes "$LIB_IA" $((IA_OFF)) 48 '\x24\x40\x95\xe5\x00\x00\x98\xe5\x24\x00\x8d\xe5\x07\x00\x54\xe3\x04\x00\x54\x13\x70\x40\xd5\x05\x04\x00\x00\x0a\x06\x00\x54\xe3\x74\x40\x95\x05\x01\x00\x54\x03\x00\x40\xa0\x03\x01\x40\xa0\x13'

# 9. Patch libPhoneHMILib.so.1.0.0 :
#    - HMIAdaptor::sltShowCarPlayMainScreen(bool) : ldreq r6, [r6, #0x34] -> ldreq r6, [r6, #0x30]
#      La touche physique Téléphone appelle requestShowCPMainScreen() au lieu de requestShowCPPhoneScreen().
chmod u+w "$LIB_PHONE" 2>/dev/null || true
patch_bytes "$LIB_PHONE" $((PHONE_OFF)) 4 '\x30\x60\x96\x05'

# 10. Sync & remontage RO
sync
mount -o remount,ro / 2>/dev/null || true

echo "=== Patchs appliqués avec succès (profil $PROFILE) ==="
sha256sum "$LIB_HMI" "$LIB_AL" "$LIB_IA" "$LIB_PHONE"
echo "Attendus :"
echo "  $SHA_HMI_PATCHED  $LIB_HMI"
echo "  $SHA_AL_PATCHED  $LIB_AL"
echo "  $SHA_IA_PATCHED  $LIB_IA"
echo "  $SHA_PHONE_PATCHED  $LIB_PHONE"
echo "Exécutez 'reboot' pour activer Extended CarPlay."
