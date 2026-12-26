#!/bin/sh
# 00_preflight_check.sh - Vérification lecture seule avant patch Enable Pay-TMC + BetterTrafic
# Cible : NAC Wave4 44.07.33.32_NAC-r0
set -u

ERR=0

echo "=== 1. Points de montage ==="
mount | grep -E ' / |datastore_rw|mnt-wt' || true

echo ""
echo "=== 2. État actuel de mctx.dat ==="
ls -la /media/datastore_rw/nav/navengine/home/*mctx* /usr/share/navkit/data/home/mctx.dat 2>&1 || true

check_sha256() {
    file="$1"
    expected="$2"
    actual=$(sha256sum "$file" 2>/dev/null | awk '{print $1}')
    if [ "$actual" = "$expected" ]; then
        echo "[OK]   $file"
    else
        echo "[FAIL] $file"
        echo "       attendu: $expected"
        echo "       actuel : $actual"
        ERR=1
    fi
}

check_bytes() {
    file="$1"
    offset="$2"
    count="$3"
    expected="$4"
    actual=$(dd if="$file" bs=1 skip="$offset" count="$count" 2>/dev/null | hexdump -ve '1/1 "%02x"')
    if [ "$actual" = "$expected" ]; then
        echo "[OK]   $file @ $offset ($count o) = $actual"
    else
        echo "[FAIL] $file @ $offset (attendu $expected, actuel $actual)"
        ERR=1
    fi
}

NAV=/usr/bin/NavKitApp
LIB_NAV=/usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0
MCTX=/usr/share/navkit/data/home/mctx.dat

echo ""
echo "=== 3. Empreintes SHA-256 (firmware 44.07.33.32_NAC-r0) ==="
check_sha256 "$NAV" aed78b5b212e0f084f2bd6cfdc63bb46a0bfff378cedc2c225e1ac32887573df
check_sha256 "$LIB_NAV" 656c54691cf840ab43aa67b01378dd50108bc83565bac09a068d4d6c5c1f31fb
check_sha256 "$MCTX" 706c5634a80d042819974d22eb43ec9cd3bdaecf47e47b87a306bd5905c4afef

echo ""
echo "=== 4. Vérification des octets ARM ==="
echo "--- Enable Pay-TMC : CRDSTMCServiceLinux::DoOnAcquire ---"
check_bytes "$NAV" $((0x0379c4)) 4 c78900eb

echo "--- BetterTrafic : CServicesActivator ---"
check_bytes "$LIB_NAV" $((0x5cf634)) 4 1c00d0e5
check_bytes "$LIB_NAV" $((0x5d1af4)) 4 1c20d0e5

echo ""
if [ "$ERR" -eq 0 ]; then
    echo "PREFLIGHT OK : tous les fichiers correspondent au firmware 44.07.33.32_NAC-r0."
else
    echo "PREFLIGHT ÉCHOUÉ : NE PAS APPLIQUER LES PATCHS sans vérification !"
    echo "Si un ancien patch est déjà présent, exécutez 99_rollback.sh avant de réessayer."
fi
exit "$ERR"
