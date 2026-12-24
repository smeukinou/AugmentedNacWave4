#!/bin/sh
# 03_diag_snapshot.sh — Récupère en un seul fichier les traces d'un essai voiture.
# À exécuter sur le NAC après un essai (avant reboot si possible).
set -eu

OUT="/tmp/better_icockpit_diag_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUT"

cp -f /tmp/better_icockpit_cp.log "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_cp.log.1 "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_hook.log "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_hook.log.1 "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_navhook.log "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_navhook.log.1 "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_mediahook.log "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_mediahook.log.1 "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_*.bplist "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_profile "$OUT/" 2>/dev/null || true
cp -f /tmp/better_icockpit_view "$OUT/" 2>/dev/null || true
cp -f /etc/better_icockpit_cp.conf "$OUT/" 2>/dev/null || true
cat /proc/version > "$OUT/proc_version.txt" 2>/dev/null || true
ls -l /dev/fb2 /tmp/better_icockpit* /etc/better_icockpit_cp.conf > "$OUT/files.txt" 2>&1 || true
ls -l /tmp/better_icockpit_*.sock >> "$OUT/files.txt" 2>&1 || true
ls -la /tmp/mms/ipod_* /tmp/picture.tga >> "$OUT/files.txt" 2>&1 || true
ps w 2>/dev/null | grep -E 'ipod-player|conn_Digital|better_icockpit|NavigationApp|GenKit|mms|ExportController|ExportProtocol|MediaApp' > "$OUT/ps.txt" 2>&1 || true

TAR="/tmp/$(basename "$OUT").tar.gz"
tar czf "$TAR" -C /tmp "$(basename "$OUT")"
echo "[OK] diagnostic: $TAR"
echo "     logs: $OUT/better_icockpit_{cp,hook,navhook,mediahook}.log"
echo "     plists: updateViewArea, /info, SETUP req/resp"
