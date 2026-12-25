#!/usr/bin/env python3
"""
Vérifie l'intégrité des paires PNG/TGA générées dans new_radio_icons/stationLogos/<PAYS>/.

Checks the generated PNG/TGA pairs of one country:
    python3 verify_logos.py                # France (FRA), default
    python3 verify_logos.py --country DE   # Germany (DEU)

Logos kept unchanged from the firmware are accepted in their original formats
(palette PNG, 8-bit colour-mapped TGA), since the NAC ships them that way.
"""
import json
import struct
import sys
from PIL import Image

from countries import country_from_args, stock_rows

TGA_SIZE_24BIT = 196652


def main() -> int:
    country = country_from_args(__doc__)
    out_dir = country.out_dir

    expected_pis = [pi for pi, _ in stock_rows(country)]
    if country.manifest.exists():
        extra = json.loads(country.manifest.read_text(encoding="utf-8"))
        for sid in sorted(extra.keys()):
            if sid.upper() not in expected_pis:
                expected_pis.append(sid.upper())

    errors = []
    kept_stock = 0
    for pi in expected_pis:
        png_path = out_dir / f"{pi}.png"
        tga_path = out_dir / f"{pi}.tga"
        if not png_path.exists():
            errors.append(f"Missing PNG: {png_path.name}")
            continue
        if not tga_path.exists():
            errors.append(f"Missing TGA: {tga_path.name}")
            continue

        stock_png, stock_tga = country.stock_dir / f"{pi}.png", country.stock_dir / f"{pi}.tga"
        if (
            stock_png.exists()
            and stock_tga.exists()
            and png_path.read_bytes() == stock_png.read_bytes()
            and tga_path.read_bytes() == stock_tga.read_bytes()
        ):
            kept_stock += 1
            continue

        with Image.open(png_path) as im:
            if im.size != (256, 256) or im.mode != "RGBA":
                errors.append(f"Invalid PNG {pi}.png: size={im.size}, mode={im.mode}")

        raw_tga = tga_path.read_bytes()
        if len(raw_tga) != TGA_SIZE_24BIT:
            errors.append(f"Invalid TGA size {pi}.tga: {len(raw_tga)} bytes (expected {TGA_SIZE_24BIT})")
        else:
            img_type = raw_tga[2]
            w, h, bpp, desc = struct.unpack("<HHBB", raw_tga[12:18])
            if (img_type, w, h, bpp, desc) != (2, 256, 256, 24, 0):
                errors.append(f"Invalid TGA header {pi}.tga: {(img_type, w, h, bpp, desc)}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1

    all_files = list(out_dir.iterdir())
    kept = f", {kept_stock} kept from firmware" if kept_stock else ""
    print(f"OK: {len(expected_pis)}/{len(expected_pis)} pairs verified ({len(all_files)} files total{kept}, 0 errors).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
