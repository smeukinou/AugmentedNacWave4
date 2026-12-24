#!/bin/sh
# 99_rollback.sh — Désinstalle better_icockpit_cp et régénère la configuration
# d'origine du firmware (aucun patch binaire n'a été appliqué par ce module).
set -eu

systemctl stop better-icockpit-cp.service 2>/dev/null || true
systemctl disable better-icockpit-cp.service 2>/dev/null || true

cleanup() {
    sync
    mount -o remount,ro / 2>/dev/null || true
}
trap cleanup EXIT

mount -o remount,rw /

rm -f /etc/systemd/system/better-icockpit-cp.service
rm -f /etc/systemd/system/mms.service.d/better-icockpit.conf
rm -f /etc/systemd/system/mms-device-monitor.service.d/better-icockpit.conf
rm -f /etc/systemd/system/oip-pi-dipo.service.d/better-icockpit.conf
rm -f /etc/systemd/system/navapp.service.d/better-icockpit.conf
rm -f /etc/systemd/system/genkit.service.d/better-icockpit.conf
rm -f /etc/systemd/system/ovip-core-ssw-export-controller.service.d/better-icockpit.conf
rm -f /etc/systemd/system/ovip-core-ssw-export-protocol.service.d/better-icockpit.conf
rm -f /etc/systemd/system/ovip-sys-media-app.service.d/better-icockpit.conf
for d in \
    /etc/systemd/system/mms.service.d \
    /etc/systemd/system/mms-device-monitor.service.d \
    /etc/systemd/system/oip-pi-dipo.service.d \
    /etc/systemd/system/navapp.service.d \
    /etc/systemd/system/genkit.service.d \
    /etc/systemd/system/ovip-core-ssw-export-controller.service.d \
    /etc/systemd/system/ovip-core-ssw-export-protocol.service.d \
    /etc/systemd/system/ovip-sys-media-app.service.d
do
    rmdir "$d" 2>/dev/null || true
done
rm -f /usr/bin/better_icockpit_cpd
rm -f /usr/lib/libbetter_icockpit_hook.so
rm -f /usr/lib/libbetter_icockpit_navhook.so
rm -f /usr/lib/libbetter_icockpit_mediahook.so
rm -f /usr/lib/libbetter_icockpit_genkit_hook.so
rm -f /etc/better_icockpit_cp.conf
rm -f /tmp/better_icockpit_nomap
rm -f /tmp/better_icockpit_cp.log /tmp/better_icockpit_cp.log.1 /tmp/better_icockpit_cp.sock
rm -f /tmp/better_icockpit_hook.log /tmp/better_icockpit_hook.log.1
rm -f /tmp/better_icockpit_genkit.log /tmp/better_icockpit_genkit.log.1 /tmp/better_icockpit_genkit_mode
rm -f /tmp/better_icockpit_navhook.log /tmp/better_icockpit_navhook.log.1
rm -f /tmp/better_icockpit_mediahook.log /tmp/better_icockpit_mediahook.log.1
rm -f /tmp/better_icockpit_info.bplist /tmp/better_icockpit_setup_req.bplist
rm -f /tmp/better_icockpit_setup_resp.bplist /tmp/better_icockpit_setup_cluster_resp.bplist
rm -f /tmp/better_icockpit_update_view.bplist /tmp/better_icockpit_show_ui.bplist /tmp/better_icockpit_hide_ui.bplist /tmp/better_icockpit_stop_ui.bplist
rm -f /tmp/better_icockpit_profile /tmp/better_icockpit_view /tmp/better_icockpit_mode
rm -f /tmp/better_icockpit_dump_h264 /tmp/better_icockpit_cluster.h264
rm -f /tmp/better_icockpit_mode.sock /tmp/better_icockpit_view.sock /tmp/better_icockpit_navctrl.sock /tmp/better_icockpit_tbt_nav.sock /tmp/better_icockpit_tbt_wake.sock
# Ancien dossier de sauvegarde (plus utilisé par l'installation ni le rollback)
rm -rf /Data/mnt-wt/better_icockpit_cp_backup

# Régénère le /etc/windowmanager.conf d'origine du firmware 44.07.33.32_NAC-r0
# (SHA-256 068e3f6768c6b44e18777cc6bf94ce8b4acf7cd1dfa0e72ad23c0264d242422d).
cat << 'EOF' > /etc/windowmanager.conf
# /* ************************************************************************
# * Copyright (c) Continental AG and subsidiaries 2013
# * All rights reserved
# *
# * The reproduction, transmission or use of this document or its contents is
# * not permitted without express written authority.
# * Offenders will be liable for damages. All rights, including rights created
# * by patent grant or registration of a utility model or design, are reserved.
# * ************************************************************************/

NAV /tmp/wm_client_nav_sv_out /tmp/wm_client_nav_sv_in 2 200 190
RVC /tmp/wm_client_rvc_sv_out /tmp/wm_client_rvc_sv_in 1 200 190
WMDM /tmp/wm_client_demo_sv_out /tmp/wm_client_demo_sv_in 3 200 190
WindowManagerService 200 180
EOF

WM_SHA=$(sha256sum /etc/windowmanager.conf | awk '{print $1}')
if [ "$WM_SHA" = "068e3f6768c6b44e18777cc6bf94ce8b4acf7cd1dfa0e72ad23c0264d242422d" ]; then
    echo "[OK] /etc/windowmanager.conf d'origine régénéré"
else
    echo "[WARN] SHA-256 /etc/windowmanager.conf inattendu : $WM_SHA"
fi

# Régénère le /etc/wayland/compositor.conf d'origine du firmware 44.07.33.32_NAC-r0
# (SHA-256 aa5e6e8c6e1b15c97c0e9d973ef0cebebf27fa603a735d67a657a5425c1d0690).
cat << 'EOF' > /etc/wayland/compositor.conf
#############################################
# Project         OIP
# (c) copyright   2015
# Company         XS Embedded GmbH
#                 All rights reserved.
# Secrecy Level   STRICTLY CONFIDENTIAL
#############################################
# @file           compositor-vg.conf
# @ingroup        Wayland
# @author         CBruder
# @brief          Wayland Compositor Settings
#############################################

fb = /dev/fb0
#background = /usr/share/wayland/wallpaper.png

#keymap to use
xkbmap=/usr/share/wayland/evdev-pc105-de.xkm
#xkbmap=/usr/share/wayland/evdev-pc105-us.xkm

# input pointer icon + hotspot
#touchpoint = /usr/share/wayland/blackpie.png, 3,15
pointer = /usr/share/wayland/blackpie.png, 3,15

# touchscreen input device
# tsdev = /dev/input/event0

# input devices
# MRNEVSgp#37955
input[1] = /dev/input/localgestures0
input[2] = /dev/input/handwriting0
ignore-evdev = /dev/input/globalgestures0, /dev/input/keys0

# display size in mm
output-0-geometry = 160, 90

# changing focus by mouse events 
# 0: mouse event on surface sets focus
# 1: focus is never changed upon mouse events
disable-click-focus = 0

# initially hide new surfaces (which registered with id)
#initial-visibility = hide

# alpha threshold for picking
picking-alpha = 1

# plugins to load
# MRNEVSgp#37955: udev plugin removed
plugin = ivi, viv-output, xkb, screenshooter, notify

# ivi-shell
ivi-shell-gid=10579

# fully opaque surfaces (external ones not managed by UIFwk), see chapter 6 from xswayland-imx6-userguide.pdf
opaque-surface-pattern = WelcomeSurface:NavigationAppHMILibMap-1:LMM_PLAT_ID_ANDROIDAUTO:CARPLAY_LOW_NOTIFICATION_ZONE:CARPLAY_MAIN_ZONE:LMM_PLAT_ID_MIRRORLINK:LMM_PLAT_ID_CarLifeProjection:v4lcapture:CinemoVideo:/Browser/IWebPageWindow*:NaviMiddleware

EOF

WL_SHA=$(sha256sum /etc/wayland/compositor.conf | awk '{print $1}')
if [ "$WL_SHA" = "aa5e6e8c6e1b15c97c0e9d973ef0cebebf27fa603a735d67a657a5425c1d0690" ]; then
    echo "[OK] /etc/wayland/compositor.conf d'origine régénéré"
else
    echo "[WARN] SHA-256 /etc/wayland/compositor.conf inattendu : $WL_SHA"
fi

systemctl daemon-reload

echo "=== Rollback better_icockpit_cp terminé — exécutez 'reboot' ==="
