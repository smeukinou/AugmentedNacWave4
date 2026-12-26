#!/usr/bin/env python3
"""
Vérifie l'intégrité des 94 paires PNG/TGA générées dans new_radio_icons/stationLogos/FRA/.
"""
import csv
import json
import struct
import sys
from pathlib import Path
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = REPO_ROOT / "new_radio_icons/PI_Code_List.csv"
FRA_DIR = REPO_ROOT / "new_radio_icons/stationLogos/FRA"
EXTRA_MANIFEST = REPO_ROOT / "new_radio_icons/extra_dab_sids.json"


def main() -> int:
    expected_pis = []
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[1] == "FR":
                expected_pis.append(row[2].upper())

    if EXTRA_MANIFEST.exists():
        extra = json.loads(EXTRA_MANIFEST.read_text(encoding="utf-8"))
        for sid in sorted(extra.keys()):
            if sid.upper() not in expected_pis:
                expected_pis.append(sid.upper())

    errors = []
    for pi in expected_pis:
        png_path = FRA_DIR / f"{pi}.png"
        tga_path = FRA_DIR / f"{pi}.tga"
        if not png_path.exists():
            errors.append(f"Missing PNG: {png_path.name}")
            continue
        if not tga_path.exists():
            errors.append(f"Missing TGA: {tga_path.name}")
            continue

        with Image.open(png_path) as im:
            if im.size != (256, 256) or im.mode != "RGBA":
                errors.append(f"Invalid PNG {pi}.png: size={im.size}, mode={im.mode}")

        raw_tga = tga_path.read_bytes()
        if len(raw_tga) != 196652:
            errors.append(f"Invalid TGA size {pi}.tga: {len(raw_tga)} bytes (expected 196652)")
        else:
            img_type = raw_tga[2]
            w, h, bpp, desc = struct.unpack("<HHBB", raw_tga[12:18])
            if (img_type, w, h, bpp, desc) != (2, 256, 256, 24, 0):
                errors.append(f"Invalid TGA header {pi}.tga: {(img_type, w, h, bpp, desc)}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1

    all_files = list(FRA_DIR.iterdir())
    print(f"OK: {len(expected_pis)}/{len(expected_pis)} pairs verified ({len(all_files)} files total, 0 errors).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
