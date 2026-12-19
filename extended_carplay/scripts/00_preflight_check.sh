#!/bin/sh
# 00_preflight_check.sh — Vérification lecture seule avant patch Extended CarPlay
# Profils pris en charge : NAC Wave4 44.07.33.32_NAC-r0 et 42.03.33.42_NAC-r0
set -u

ERR=0

echo "=== 1. Points de montage ==="
mount | grep -E ' / |mmc_ovip|datastore|mnt-wt' || true

check_bytes() {
    file="$1"
    offset="$2"
    count="$3"
    expected="$4"
    actual=$(dd if="$file" bs=1 skip="$offset" count="$count" 2>/dev/null | hexdump -ve '1/1 "%02x"')
    if [ "$actual" = "$expected" ]; then
        echo "[OK]   $(basename "$file") @ $offset ($count o) = $actual"
    else
        echo "[FAIL] $(basename "$file") @ $offset (attendu $expected, actuel $actual)"
        ERR=1
    fi
}

LIB_HMI=/usr/share/ovip/CarPlayHMILib/libCarPlayHMILib.so.1.0.0
LIB_AL=/usr/lib/ovip/Conn/libCarPlayAL.so.1.0.0
LIB_IA=/usr/lib/ovip/HMIInternal/HMIInternalApplication/libHMIInternalApplication.so.1.0.0
LIB_PHONE=/usr/lib/ovip/Conn/libPhoneHMILib.so.1.0.0

echo ""
echo "=== 2. Détection du profil firmware (SHA-256 des 4 libs) ==="

sha_of() {
    sha256sum "$1" 2>/dev/null | awk '{print $1}'
}

HMI_SHA=$(sha_of "$LIB_HMI")
AL_SHA=$(sha_of "$LIB_AL")
IA_SHA=$(sha_of "$LIB_IA")
PHONE_SHA=$(sha_of "$LIB_PHONE")

PROFILE=""
STATE=""

case "$HMI_SHA:$AL_SHA:$IA_SHA:$PHONE_SHA" in
    "6841e16cdba3536285cbc9f2ebaaed29dffe1567aa2b7b9b72217464b6288245:d413022b0a324ac14c890c90892cc3ba246786a1d2e7e36a366f03d4d7c18377:aa2364a06f826f4562da9aa063e6909fadd9ac30287f1a8337671b18101483b6:414cd00aae1e177f056e219dcc5126bf91e9754926c4bbaacb1c85a927c066eb")
        PROFILE="44.07.33.32_NAC-r0"
        STATE="original"
        ;;
    "e9e63c9a369f923691f75073532d3d464c5fc92b0c33d9d8c139b5ee89eba8e6:de3fa63d87b7902cdeabe7d64ed0e5f12f29a92526f7d13ff0f23793ec74c732:a1092fe43d2ccc8c2fb9f824946c3ad30d01286b643ac5325d3cb11f28d4c1b9:8e95f80e3590219f92a06226c1a725d7306d06f4debbeeec255d3c23a69bb95d")
        PROFILE="42.03.33.42_NAC-r0"
        STATE="original"
        ;;
    "e1457407cbdb8200f987b898ac314498b74711547e57c95024409b6186393024:d043f2bdc1bfefccae3e43dc945e4a5ea5e451e003ec62e03b14bb66f22b5e21:f3a63b44bc4aad5bdaa24e8a8f14030d4771e603c9b251e7a3ff69606fbb0a87:97d9ab1669c5a998755b7da526dedebc3f0ad0b3e55718bd0b4874b9e4ad9bc7")
        PROFILE="44.07.33.32_NAC-r0"
        STATE="patched"
        ;;
    "917fee1acec675791bf4136f781aa15d4f66770507a8aac82464617abd00d59c:950a43cf6b5749dc0ac19bd9c60105d358f659d1d7d32aa1bf528fd64c1cecac:363824b54d7e00b7912abb760b5cc531b3ad0b357bcada79eefcb888784507c0:a1660005a43683c82f8c7d21c7610343f9153a3c91f08c2e07215938f0f4fb51")
        PROFILE="42.03.33.42_NAC-r0"
        STATE="patched"
        ;;
esac

if [ -z "$PROFILE" ]; then
    echo "[FAIL] Profil firmware non reconnu (empreintes inconnues ou libs de profils mélangés)."
    echo "       $LIB_HMI : $HMI_SHA"
    echo "       $LIB_AL  : $AL_SHA"
    echo "       $LIB_IA  : $IA_SHA"
    echo "       $LIB_PHONE : $PHONE_SHA"
    echo ""
    echo "PREFLIGHT ÉCHOUÉ : firmware non pris en charge ou fichiers déjà modifiés manuellement."
    exit 1
fi

echo "[OK]   Profil détecté : $PROFILE (état : $STATE)"

if [ "$STATE" = "patched" ]; then
    echo ""
    echo "Patch Extended CarPlay déjà appliqué pour $PROFILE."
    echo "Exécutez 99_rollback.sh avant de réinstaller."
    exit 1
fi

echo ""
echo "=== 3. Vérification des octets ARM ==="

if [ "$PROFILE" = "44.07.33.32_NAC-r0" ]; then
    check_bytes "$LIB_HMI" $((0x032170)) 4  0170a093
    check_bytes "$LIB_HMI" $((0x03f52c)) 24 0120a01308109ce50220a0030500a0e1cce18de58158ffeb
    check_bytes "$LIB_HMI" $((0x043868)) 24 f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2
    check_bytes "$LIB_AL"  $((0x0958b0)) 4  b780a0e3
    check_bytes "$LIB_AL"  $((0x096548)) 4  9980a0e3
    check_bytes "$LIB_IA"  $((0x01de70)) 48 000052e3000098e524008de50600001a244095e5060054e37100000a070054e3040054137040d5050000000a0140a0e3
    check_bytes "$LIB_PHONE" $((0x057b20)) 4 34609605
else
    check_bytes "$LIB_HMI" $((0x031ef8)) 4  0170a093
    check_bytes "$LIB_HMI" $((0x03de64)) 24 0120a01308109ce50220a0030500a0e1cce18de5075effeb
    check_bytes "$LIB_HMI" $((0x041734)) 24 f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2
    check_bytes "$LIB_AL"  $((0x0b936c)) 4  b780a0e3
    check_bytes "$LIB_AL"  $((0x0ba004)) 4  9980a0e3
    check_bytes "$LIB_IA"  $((0x01dd0c)) 48 000052e3000098e524008de50600001a244095e5060054e37100000a070054e3040054137040d5050000000a0140a0e3
    check_bytes "$LIB_PHONE" $((0x057b6c)) 4 34609605
fi

echo ""
if [ "$ERR" -eq 0 ]; then
    echo "PREFLIGHT OK : tous les fichiers correspondent au firmware $PROFILE."
else
    echo "PREFLIGHT ÉCHOUÉ : exécutez 99_rollback.sh si un ancien patch est présent, sinon NE PAS APPLIQUER !"
fi
exit "$ERR"
