#!/bin/sh
# 02_apply_better_icockpit_cp.sh — Déploie better_icockpit_cpd, hooks, conf et systemd
# Aucun fichier binaire du firmware n'est patché : seuls des fichiers propres au
# module et /etc/windowmanager.conf sont ajoutés/modifiés.
set -eu

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
MOD_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
PROD_ARCHIVE="${BICP_ARCHIVE:-$MOD_DIR/better_icockpit_cp_payload.tar.gz.prod}"
CLEAR_ARCHIVE="$MOD_DIR/better_icockpit_cp_payload.tar.gz"
KEY_FILE="${BICP_KEY_FILE:-/proc/version}"

TMP_DIR=""
MOUNTED_RW=0

cleanup() {
    if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
        rm -rf "$TMP_DIR"
    fi
    if [ "$MOUNTED_RW" -eq 1 ]; then
        sync
        mount -o remount,ro / 2>/dev/null || true
    fi
}
trap cleanup EXIT

extract_prod_archive() {
    archive="$1"
    for tool in openssl sha256sum dd tar gzip awk tr mktemp; do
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
    HEADER=$(dd if="$archive" bs=40 count=1 2>/dev/null | tr -d '\r\n')
    case "$HEADER" in
        BICP01:*) IV=${HEADER#BICP01:} ;;
        *)
            echo "[ERREUR] En-tête d'archive chiffrée invalide : $archive"
            exit 1 ;;
    esac
    TMP_DIR=$(mktemp -d /tmp/better_icockpit_install.XXXXXX)
    if ! dd if="$archive" bs=40 skip=1 2>/dev/null \
         | openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" > "$TMP_DIR/payload.tar.gz" 2>/dev/null; then
        echo "[ERREUR] Échec du déchiffrement de $archive (firmware /proc/version incompatible ou archive corrompue)"
        exit 1
    fi
    if ! gzip -t "$TMP_DIR/payload.tar.gz" 2>/dev/null \
       || ! tar xzf "$TMP_DIR/payload.tar.gz" -C "$TMP_DIR" 2>/dev/null; then
        echo "[ERREUR] Archive déchiffrée invalide ou corrompue : $archive"
        exit 1
    fi
    rm -f "$TMP_DIR/payload.tar.gz"
    echo "[OK] Archive chiffrée (.prod) déchiffrée"
}

if [ -n "${BICP_ARCHIVE:-}" ]; then
    if [ ! -f "$BICP_ARCHIVE" ]; then
        echo "[ERREUR] Archive introuvable : $BICP_ARCHIVE"
        exit 1
    fi
    FIRST_HDR=$(dd if="$BICP_ARCHIVE" bs=7 count=1 2>/dev/null || true)
    if [ "$FIRST_HDR" = "BICP01:" ]; then
        extract_prod_archive "$BICP_ARCHIVE"
    else
        TMP_DIR=$(mktemp -d /tmp/better_icockpit_install.XXXXXX)
        tar xzf "$BICP_ARCHIVE" -C "$TMP_DIR"
        echo "[INFO] Archive en clair extraite : $BICP_ARCHIVE"
    fi
    SRC_ROOT="$TMP_DIR"
elif [ -f "$PROD_ARCHIVE" ]; then
    extract_prod_archive "$PROD_ARCHIVE"
    SRC_ROOT="$TMP_DIR"
elif [ -f "$CLEAR_ARCHIVE" ]; then
    TMP_DIR=$(mktemp -d /tmp/better_icockpit_install.XXXXXX)
    tar xzf "$CLEAR_ARCHIVE" -C "$TMP_DIR"
    echo "[INFO] Archive .prod absente — fallback sur archive en clair (.tar.gz)"
    SRC_ROOT="$TMP_DIR"
else
    echo "[INFO] Aucune archive trouvée — fallback sur fichiers en clair dans src/"
    SRC_ROOT=""
fi

if [ -n "$SRC_ROOT" ]; then
    BIN_SRC="$SRC_ROOT/better_icockpit_cpd"
    HOOK_SRC="$SRC_ROOT/libbetter_icockpit_hook.so"
    NAVHOOK_SRC="$SRC_ROOT/libbetter_icockpit_navhook.so"
    MEDIAHOOK_SRC="$SRC_ROOT/libbetter_icockpit_mediahook.so"
    CONF_SRC="$SRC_ROOT/better_icockpit_cp.conf"
else
    BIN_SRC="$MOD_DIR/src/better_icockpit_cpd"
    HOOK_SRC="$MOD_DIR/src/libbetter_icockpit_hook.so"
    NAVHOOK_SRC="$MOD_DIR/src/libbetter_icockpit_navhook.so"
    MEDIAHOOK_SRC="$MOD_DIR/src/libbetter_icockpit_mediahook.so"
    CONF_SRC="$MOD_DIR/better_icockpit_cp.conf"
fi

for f in "$BIN_SRC" "$HOOK_SRC" "$NAVHOOK_SRC" "$MEDIAHOOK_SRC" "$CONF_SRC"; do
    if [ ! -f "$f" ]; then
        echo "[ERREUR] Fichier introuvable : $f"
        exit 1
    fi
done

EXPECTED_SHA="7d329966f00c2369b8c65b57dda2038424a44a6841c121f23a906fbfd150c296"
ACTUAL_SHA=$(sha256sum "$BIN_SRC" | awk '{print $1}')
if [ "$ACTUAL_SHA" != "$EXPECTED_SHA" ]; then
    echo "[ERREUR] SHA-256 inattendu pour $BIN_SRC ($ACTUAL_SHA != $EXPECTED_SHA)"
    exit 1
fi

EXPECTED_HOOK_SHA="76335775a8297e09d2ee020e14ceb9c266129ac10de8d49e6ed201aa785c0dad"
ACTUAL_HOOK_SHA=$(sha256sum "$HOOK_SRC" | awk '{print $1}')
if [ "$ACTUAL_HOOK_SHA" != "$EXPECTED_HOOK_SHA" ]; then
    echo "[ERREUR] SHA-256 inattendu pour $HOOK_SRC ($ACTUAL_HOOK_SHA != $EXPECTED_HOOK_SHA)"
    exit 1
fi

EXPECTED_NAVHOOK_SHA="485d859a84dc007412599511bd433fb8fa6d53f0df067a616233737c0bb28d68"
ACTUAL_NAVHOOK_SHA=$(sha256sum "$NAVHOOK_SRC" | awk '{print $1}')
if [ "$ACTUAL_NAVHOOK_SHA" != "$EXPECTED_NAVHOOK_SHA" ]; then
    echo "[ERREUR] SHA-256 inattendu pour $NAVHOOK_SRC ($ACTUAL_NAVHOOK_SHA != $EXPECTED_NAVHOOK_SHA)"
    exit 1
fi

EXPECTED_MEDIAHOOK_SHA="10f52043d7d6e1bd081940e15b3c9038f86533f38911733653f08a26e7c4bb55"
ACTUAL_MEDIAHOOK_SHA=$(sha256sum "$MEDIAHOOK_SRC" | awk '{print $1}')
if [ "$ACTUAL_MEDIAHOOK_SHA" != "$EXPECTED_MEDIAHOOK_SHA" ]; then
    echo "[ERREUR] SHA-256 inattendu pour $MEDIAHOOK_SRC ($ACTUAL_MEDIAHOOK_SHA != $EXPECTED_MEDIAHOOK_SHA)"
    exit 1
fi

mount -o remount,rw /
MOUNTED_RW=1

cp -f "$BIN_SRC" /usr/bin/better_icockpit_cpd
chmod 0755 /usr/bin/better_icockpit_cpd
cp -f "$HOOK_SRC" /usr/lib/libbetter_icockpit_hook.so
chmod 0755 /usr/lib/libbetter_icockpit_hook.so
cp -f "$NAVHOOK_SRC" /usr/lib/libbetter_icockpit_navhook.so
chmod 0755 /usr/lib/libbetter_icockpit_navhook.so
cp -f "$MEDIAHOOK_SRC" /usr/lib/libbetter_icockpit_mediahook.so
chmod 0755 /usr/lib/libbetter_icockpit_mediahook.so
# Nettoyage de l'ancien hook genkit (remplacé par signal 774 SensorFramework)
rm -f /usr/lib/libbetter_icockpit_genkit_hook.so /etc/systemd/system/genkit.service.d/better-icockpit.conf

mkdir -p /etc/systemd/system/mms.service.d \
         /etc/systemd/system/mms-device-monitor.service.d \
         /etc/systemd/system/oip-pi-dipo.service.d \
         /etc/systemd/system/navapp.service.d \
         /etc/systemd/system/ovip-core-ssw-export-controller.service.d \
         /etc/systemd/system/ovip-core-ssw-export-protocol.service.d \
         /etc/systemd/system/ovip-sys-media-app.service.d
cat << 'EOF' > /etc/systemd/system/mms.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_hook.so
EOF
cat << 'EOF' > /etc/systemd/system/mms-device-monitor.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_hook.so
EOF
cat << 'EOF' > /etc/systemd/system/oip-pi-dipo.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_hook.so
EOF
cat << 'EOF' > /etc/systemd/system/navapp.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_navhook.so
EOF
cat << 'EOF' > /etc/systemd/system/ovip-core-ssw-export-controller.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_mediahook.so
EOF
cat << 'EOF' > /etc/systemd/system/ovip-core-ssw-export-protocol.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_mediahook.so
EOF
cat << 'EOF' > /etc/systemd/system/ovip-sys-media-app.service.d/better-icockpit.conf
[Service]
Environment=LD_PRELOAD=/usr/lib/libbetter_icockpit_mediahook.so
EOF

if [ ! -f /etc/better_icockpit_cp.conf ]; then
    cp -f "$CONF_SRC" /etc/better_icockpit_cp.conf
    chmod 0644 /etc/better_icockpit_cp.conf
else
    # Nettoyage des anciennes clés inutilisées ou codées en dur (profil / WM / fb2).
    sed -i '/^log_file=/d; /^main_width=/d; /^main_height=/d; /^main_phys_width_mm=/d; /^main_phys_height_mm=/d; /^main_max_fps=/d; /^view_area_x=/d; /^view_area_y=/d; /^view_area_w=/d; /^view_area_h=/d; /^safe_top=/d; /^safe_bottom=/d; /^safe_left=/d; /^safe_right=/d; /^vpu_device=/d; /^vpu_main_reorder=/d; /^vpu_cluster_reorder=/d; /^carplay_ctrl_port=/d; /^carplay_main_port=/d; /^carplay_cluster_port=/d; /^iap2_rtsp_port=/d; /^carplay_show_eta=/d; /^carplay_show_speed_limit=/d; /^carplay_show_compass=/d; /^carplay_maneuver_layout=/d; /^carplay_maps_presentation=/d; /^carplay_cluster_url_options=/d; /^wm_client_name=/d; /^wm_priority=/d; /^auto_fb2=/d; /^fb2_device=/d; /^cluster_width=/d; /^cluster_height=/d; /^cluster_phys_width_mm=/d; /^cluster_phys_height_mm=/d' /etc/better_icockpit_cp.conf
    sed -i 's|^carplay_cluster_url=maps:/car/instrumentcluster\(/map\)\?$|carplay_cluster_url=maps:/car/instrumentcluster/map?showETA=no\&showSpeedLimit=user\&showCompass=user|; s|^carplay_cluster_url=maps:/car/instrumentcluster?showETA=no&showSpeedLimit=yes&showCompass=user&maneuverLayout=rightAligned$|carplay_cluster_url=maps:/car/instrumentcluster/map?showETA=no\&showSpeedLimit=user\&showCompass=user|; s|^carplay_cluster_url=maps:/car/instrumentcluster?showETA=no&showSpeedLimit=user&showCompass=user&maneuverLayout=rightAligned$|carplay_cluster_url=maps:/car/instrumentcluster/map?showETA=no\&showSpeedLimit=user\&showCompass=user|' /etc/better_icockpit_cp.conf
    grep -q '^cluster_max_fps=' /etc/better_icockpit_cp.conf || echo 'cluster_max_fps=30' >> /etc/better_icockpit_cp.conf
    grep -q '^cluster_hide_when_inactive=' /etc/better_icockpit_cp.conf || echo 'cluster_hide_when_inactive=1' >> /etc/better_icockpit_cp.conf
    grep -q '^carplay_cluster_url=' /etc/better_icockpit_cp.conf || echo 'carplay_cluster_url=maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=user&showCompass=user' >> /etc/better_icockpit_cp.conf
    grep -q '^carplay_cluster_url_notbt=' /etc/better_icockpit_cp.conf || echo 'carplay_cluster_url_notbt=maps:/car/instrumentcluster?showETA=no&showSpeedLimit=user&showCompass=user&maneuverLayout=rightAligned' >> /etc/better_icockpit_cp.conf
    grep -q '^carplay_personal_cluster_url=' /etc/better_icockpit_cp.conf || echo 'carplay_personal_cluster_url=maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=no&showCompass=no' >> /etc/better_icockpit_cp.conf
    grep -q '^cluster_profile=' /etc/better_icockpit_cp.conf || echo 'cluster_profile=auto' >> /etc/better_icockpit_cp.conf
    sed -i 's|^log_max_kb=1024$|log_max_kb=512|' /etc/better_icockpit_cp.conf
    grep -q '^log_max_kb=' /etc/better_icockpit_cp.conf || echo 'log_max_kb=512' >> /etc/better_icockpit_cp.conf
    grep -q '^tbt_eta_enabled=' /etc/better_icockpit_cp.conf || echo 'tbt_eta_enabled=1' >> /etc/better_icockpit_cp.conf
    grep -q '^carplay_hifi_touch=' /etc/better_icockpit_cp.conf || echo 'carplay_hifi_touch=1' >> /etc/better_icockpit_cp.conf
fi

# WindowManagerService n'autorise que la whitelist codée en dur {NAV, RVC, WMDM}.
# On réutilise le slot libre WMDM avec priorité 2 (RVC=1 > WMDM=2 > NAV=3).
# Le rollback régénère exactement le /etc/windowmanager.conf d'origine du firmware.
if [ ! -f /etc/windowmanager.conf ]; then
    echo "[ERREUR] /etc/windowmanager.conf absent"
    exit 1
fi
sed -i '/^CPCL /d' /etc/windowmanager.conf
sed -i 's|^NAV \(/tmp/[^ ]* /tmp/[^ ]*\) [0-9][0-9]* |NAV \1 3 |' /etc/windowmanager.conf
sed -i 's|^WMDM \(/tmp/[^ ]* /tmp/[^ ]*\) [0-9][0-9]* |WMDM \1 2 |' /etc/windowmanager.conf
echo "[OK] /etc/windowmanager.conf configuré (RVC=1, WMDM=2, NAV=3)"

# Tactile haute réactivité (responsive-nac) : redirige input[1] de localgestures0
# vers handwriting0 dans /etc/wayland/compositor.conf (sans backup ; le rollback
# régénère exactement le fichier d'origine du firmware 44.07.33.32_NAC-r0).
WL_CONF=/etc/wayland/compositor.conf
WL_STOCK_LINE='input[1] = /dev/input/localgestures0'
WL_PATCH_LINE='input[1] = /dev/input/handwriting0'
if [ ! -f "$WL_CONF" ]; then
    echo "[ERREUR] $WL_CONF absent"
    exit 1
fi
if [ ! -e /dev/input/handwriting0 ]; then
    echo "[ERREUR] /dev/input/handwriting0 introuvable"
    exit 1
fi
wl_stock=$(awk -v pat="$WL_STOCK_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_CONF" 2>/dev/null || echo 0)
wl_patch=$(awk -v pat="$WL_PATCH_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_CONF" 2>/dev/null || echo 0)
if [ "$wl_patch" = "1" ] && [ "$wl_stock" = "0" ]; then
    echo "[OK] $WL_CONF déjà configuré (input[1] -> /dev/input/handwriting0)"
elif [ "$wl_stock" = "1" ] && [ "$wl_patch" = "0" ]; then
    WL_TMP="${WL_CONF}.bicp.$$"
    awk -v old="$WL_STOCK_LINE" -v new="$WL_PATCH_LINE" '
        $0 == old { print new; next }
        { print }
    ' "$WL_CONF" > "$WL_TMP"
    if [ "$(awk -v pat="$WL_PATCH_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_TMP")" != "1" ] \
       || [ "$(awk -v pat="$WL_STOCK_LINE" 'BEGIN { n = 0 } $0 == pat { n++ } END { print n }' "$WL_TMP")" != "0" ]; then
        rm -f "$WL_TMP"
        echo "[ERREUR] Génération invalide de $WL_TMP"
        exit 1
    fi
    cat "$WL_TMP" > "$WL_CONF"
    rm -f "$WL_TMP"
    echo "[OK] $WL_CONF configuré (input[1] -> /dev/input/handwriting0)"
else
    echo "[ERREUR] État inattendu de $WL_CONF (stock=$wl_stock, patché=$wl_patch)"
    exit 1
fi

cat << 'EOF' > /etc/systemd/system/better-icockpit-cp.service
[Unit]
Description=Better i-Cockpit CarPlay Daemon (VPU #2 + GLES2 FB2 + D-Bus P2P TBT)
ConditionPathExists=!/run/prohibit_service_start
After=ovip-core-ssw-window-manager.service ovip-core-ssw-sensorframework.service ovip-core-ssw-export-controller.service
Requires=ovip-core-ssw-window-manager.service

[Service]
Type=simple
ExecStart=/usr/bin/better_icockpit_cpd /etc/better_icockpit_cp.conf
Restart=on-failure
RestartSec=3

[Install]
WantedBy=unfocussed.target
EOF

systemctl daemon-reload
systemctl enable better-icockpit-cp.service

echo "=== better_icockpit_cp installé ==="
echo "Reboot requis pour charger les hooks (navapp/mms/oip-pi-dipo/ExportController/ExportProtocol/MediaApp), /etc/windowmanager.conf et /etc/wayland/compositor.conf."
echo "Puis voir SSH_COMMANDS.md pour les tests et le diagnostic."
