#!/bin/sh
# 00_preflight_check.sh — Vérification lecture seule pour better_icockpit_cp
# Cible : NAC Wave4 44.07.33.32_NAC-r0 (libNmeCarPlay 320.17.2)
set -eu

echo "=== Preflight better_icockpit_cp ==="

check_sha256() {
    file="$1"
    expected="$2"
    label="$3"
    if [ ! -e "$file" ]; then
        echo "[ERREUR] $label manquant : $file"
        exit 1
    fi
    actual=$(sha256sum "$file" | awk '{print $1}')
    if [ "$actual" != "$expected" ]; then
        echo "[ERREUR] $label inattendu sur $file"
        echo "         attendu : $expected"
        echo "         actuel  : $actual"
        exit 1
    fi
    echo "[OK] $label"
}

# 1. Prérequis extended_carplay (1920x720, bibliothèque patchée)
check_sha256 \
    /usr/share/ovip/CarPlayHMILib/libCarPlayHMILib.so.1.0.0 \
    e1457407cbdb8200f987b898ac314498b74711547e57c95024409b6186393024 \
    "extended_carplay (libCarPlayHMILib patchée)"

# 2. Bibliothèques et binaires du firmware cible (offsets des hooks)
check_sha256 \
    /usr/lib/cinemo/libNmeCarPlay.so \
    35d2cef724429e68bb7bc296d06d718cbb8ef5ae6d89039ea1ade21f34f65dd7 \
    "libNmeCarPlay.so (AirPlay/CarPlay 320.17.2)"
check_sha256 \
    /usr/lib/libiap.so \
    333193f1fa1546dc524bebdb438c00e7abc5d73a444283244c28907fc2bfcf2a \
    "libiap.so (iAP2)"
check_sha256 \
    /usr/lib/ovip/Nav/libNavigationAppLogicLib.so.1.0.0 \
    656c54691cf840ab43aa67b01378dd50108bc83565bac09a068d4d6c5c1f31fb \
    "libNavigationAppLogicLib (CClusterDisplay/NavigationApp)"
check_sha256 \
    /usr/bin/ExportController \
    75a393a89d79b8c7112a13d4cc3482d9088f8da23da95fe579569e75ce2106eb \
    "ExportController (mediahook)"
check_sha256 \
    /usr/bin/ExportProtocol \
    d7b2c6d41fc83c00e70f3d17c2f858ab9b9f4c7cd00ab00710a1ad51f568a42f \
    "ExportProtocol (mediahook)"
check_sha256 \
    /usr/lib/ovip/Media/libMediaAppLogic.so.1.0.0 \
    6a6a19095602a1960e8f9acdda37f3da408d01acd531e0a87a879a40483019d2 \
    "libMediaAppLogic.so (mediahook)"

# 3. Périphériques matériels VPU et /dev/fb2
for dev in /dev/mxc_vpu /dev/fb2; do
    if [ ! -e "$dev" ]; then
        echo "[ERREUR] Périphérique manquant : $dev"
        exit 1
    fi
    echo "[OK] $dev présent"
done

if [ -r /sys/class/graphics/fb2/virtual_size ]; then
    echo "[INFO] /dev/fb2 virtual_size = $(cat /sys/class/graphics/fb2/virtual_size), bpp = $(cat /sys/class/graphics/fb2/bits_per_pixel 2>/dev/null || echo '?')"
fi

# 4. Bibliothèques runtime requises
for lib in \
    /usr/lib/libvpu.so.4 \
    /usr/lib/libWindowManagerLib.so \
    /usr/lib/libEGL.so.1 \
    /usr/lib/libGLESv2.so.2 \
    /usr/lib/libdbus-1.so.3 \
    /usr/lib/ovip/AppFwk/Domains/libAfwNavExport.so.1.0.0 \
    /usr/lib/ovip/AppFwk/Domains/libExportClient.so.1.0.0
do
    if [ ! -e "$lib" ]; then
        echo "[ERREUR] Bibliothèque manquante : $lib"
        exit 1
    fi
    echo "[OK] $lib"
done

# 5. Unités systemd qui recevront les drop-ins LD_PRELOAD
for svc in \
    mms.service \
    mms-device-monitor.service \
    oip-pi-dipo.service \
    navapp.service \
    ovip-core-ssw-export-controller.service \
    ovip-core-ssw-export-protocol.service \
    ovip-sys-media-app.service
do
    if [ -e "/etc/systemd/system/$svc" ] || [ -e "/lib/systemd/system/$svc" ] || [ -e "/usr/lib/systemd/system/$svc" ]; then
        echo "[OK] unité $svc présente"
    else
        echo "[ERREUR] unité systemd introuvable : $svc"
        exit 1
    fi
done

# 6. Configuration WindowManagerService (whitelist NAV/RVC/WMDM)
if [ ! -f /etc/windowmanager.conf ]; then
    echo "[ERREUR] /etc/windowmanager.conf absent"
    exit 1
fi
for client in NAV RVC WMDM; do
    if grep -q "^$client " /etc/windowmanager.conf; then
        echo "[OK] windowmanager.conf contient $client : $(grep "^$client " /etc/windowmanager.conf)"
    else
        echo "[ERREUR] client $client absent de /etc/windowmanager.conf"
        exit 1
    fi
done

# 6b. Configuration tactile Wayland (/etc/wayland/compositor.conf + handwriting0)
WL_CONF=/etc/wayland/compositor.conf
WL_STOCK_LINE='input[1] = /dev/input/localgestures0'
WL_PATCH_LINE='input[1] = /dev/input/handwriting0'
if [ ! -f "$WL_CONF" ]; then
    echo "[ERREUR] $WL_CONF absent"
    exit 1
fi
if [ ! -e /dev/input/handwriting0 ]; then
    echo "[ERREUR] /dev/input/handwriting0 introuvable (driver lvds_ts chargé ?)"
    exit 1
fi
wl_stock=$(awk -v pat="$WL_STOCK_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_CONF" 2>/dev/null || echo 0)
wl_patch=$(awk -v pat="$WL_PATCH_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_CONF" 2>/dev/null || echo 0)
if [ "$wl_stock" = "1" ] && [ "$wl_patch" = "0" ]; then
    echo "[OK] $WL_CONF prêt (stock : input[1] -> localgestures0)"
elif [ "$wl_patch" = "1" ] && [ "$wl_stock" = "0" ]; then
    echo "[OK] $WL_CONF déjà patché (input[1] -> handwriting0)"
else
    echo "[ERREUR] État inattendu de $WL_CONF (stock=$wl_stock, patché=$wl_patch)"
    exit 1
fi

# 7. Archive d'installation (.prod chiffrée prioritaire, fallback .tar.gz / src/)
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
MOD_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
PROD_ARCHIVE="${BICP_ARCHIVE:-$MOD_DIR/better_icockpit_cp_payload.tar.gz.prod}"
CLEAR_ARCHIVE="$MOD_DIR/better_icockpit_cp_payload.tar.gz"
KEY_FILE="${BICP_KEY_FILE:-/proc/version}"

if [ -f "$PROD_ARCHIVE" ]; then
    for tool in openssl sha256sum dd tar gzip awk tr; do
        if ! command -v "$tool" >/dev/null 2>&1 && ! which "$tool" >/dev/null 2>&1; then
            echo "[ERREUR] Outil manquant pour le déchiffrement : $tool"
            exit 1
        fi
    done
    if [ -n "${BICP_KEY_HEX:-}" ]; then
        KEY="$BICP_KEY_HEX"
    else
        if [ ! -r "$KEY_FILE" ]; then
            echo "[ERREUR] Source de clé illisible : $KEY_FILE"
            exit 1
        fi
        KEY_DATA=$(tr -d '\r\n' < "$KEY_FILE" 2>/dev/null || true)
        if [ -z "$KEY_DATA" ]; then
            echo "[ERREUR] Source de clé vide : $KEY_FILE"
            exit 1
        fi
        KEY=$(printf '%s' "$KEY_DATA" | sha256sum | awk '{print $1}')
    fi
    HEADER=$(dd if="$PROD_ARCHIVE" bs=40 count=1 2>/dev/null | tr -d '\r\n')
    case "$HEADER" in
        BICP01:*) IV=${HEADER#BICP01:} ;;
        *)
            echo "[ERREUR] En-tête invalide dans $PROD_ARCHIVE"
            exit 1 ;;
    esac
    if ! dd if="$PROD_ARCHIVE" bs=40 skip=1 2>/dev/null \
         | openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" >/dev/null 2>&1 \
       || ! dd if="$PROD_ARCHIVE" bs=40 skip=1 2>/dev/null \
         | openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" 2>/dev/null \
         | gzip -t 2>/dev/null; then
        echo "[ERREUR] Impossible de déchiffrer $PROD_ARCHIVE (firmware /proc/version incompatible ou archive corrompue)"
        exit 1
    fi
    echo "[OK] Archive chiffrée (.prod) valide et déchiffrable sur ce firmware"
elif [ -f "$CLEAR_ARCHIVE" ]; then
    if ! tar tzf "$CLEAR_ARCHIVE" >/dev/null 2>&1; then
        echo "[ERREUR] Archive en clair corrompue : $CLEAR_ARCHIVE"
        exit 1
    fi
    echo "[INFO] Archive .prod absente — fallback sur archive en clair (.tar.gz) OK"
elif [ -f "$MOD_DIR/src/better_icockpit_cpd" ]; then
    echo "[INFO] Aucune archive trouvée — fallback sur fichiers en clair dans src/"
else
    echo "[ERREUR] Aucune archive (.prod / .tar.gz) ni binaire dans src/ trouvé sous $MOD_DIR"
    exit 1
fi

echo "=== Preflight OK ==="
