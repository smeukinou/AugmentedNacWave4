#!/usr/bin/env python3
"""
Convertit les logos bruts téléchargés (new_radio_icons/sources_raw/) en paires
conformes au firmware NAC Wave 4 (256x256 PNG RGBA + 256x256 TGA 24-bit BGR)
pour les 94 codes PI français listés dans PI_Code_List.csv.
"""
import csv
import json
import shutil
import struct
from pathlib import Path
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = REPO_ROOT / "new_radio_icons" / "PI_Code_List.csv"
OUT_ROOT = REPO_ROOT / "new_radio_icons"
RAW_DIR = OUT_ROOT / "sources_raw"
FRA_DIR = OUT_ROOT / "stationLogos" / "FRA"
EXTRA_MANIFEST = OUT_ROOT / "extra_dab_sids.json"

SIZE = 256
INNER_SIZE = 228  # 14px margin around logo inside 256x256 tile
DARK_BG = (11, 17, 30)  # #0B111E (better_radio IVI tile background)
_GRAPHITE_TILE: Image.Image | None = None

# Aliases in PI_Code_List.csv that share the same station logo
LOGO_ALIASES = {
    "FR_F2F8_NRJ": "FR_F220_NRJ",
    "FR_F2F9_CHERIEFM": "FR_F224_CHERIEFM",
    "FR_F2FA_NOSTALGI": "FR_F218_NOSTALGI",
    "FR_FC67_STAR": "FR_F440_STAR",
}


def find_raw_file(logo_key: str) -> Path | None:
    key = LOGO_ALIASES.get(logo_key, logo_key)
    matches = sorted(RAW_DIR.glob(f"{key}.*"))
    return matches[0] if matches else None


def has_transparency(im: Image.Image) -> bool:
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        alpha = im.convert("RGBA").getchannel("A")
        extrema = alpha.getextrema()
        return extrema[0] < 250
    return False


def has_dark_zones(rgba: Image.Image) -> bool:
    """Return True if >10% of visible pixels have low luminance (< 65)."""
    visible = 0
    dark = 0
    for r, g, b, a in rgba.getdata():
        if a > 32:
            visible += 1
            if (0.299 * r + 0.587 * g + 0.114 * b) < 65:
                dark += 1
    return visible > 0 and (dark / visible) > 0.10


def get_graphite_tile() -> Image.Image:
    """Return cached 256x256 dark-glass graphite tile for low-contrast transparent logos."""
    global _GRAPHITE_TILE
    if _GRAPHITE_TILE is not None:
        return _GRAPHITE_TILE

    pad = 6
    w = SIZE - 2 * pad
    strip = Image.new("RGBA", (1, w))
    for y in range(w):
        t = y / max(1, w - 1)
        r = round(75 + (51 - 75) * t)
        g = round(85 + (65 - 85) * t)
        b = round(99 + (85 - 99) * t)
        strip.putpixel((0, y), (r, g, b, 255))
    grad = strip.resize((w, w), Image.Resampling.NEAREST)

    rad = max(12, w // 8)
    mask = Image.new("L", (w, w), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, w - 1), radius=rad, fill=255)
    grad.putalpha(mask)

    border = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        (0, 0, w - 1, w - 1),
        radius=rad,
        outline=(148, 163, 184, 90),
        width=2,
    )
    tile = Image.alpha_composite(grad, border)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(tile, (pad, pad), tile)
    _GRAPHITE_TILE = canvas
    return _GRAPHITE_TILE


def render_256_rgba(src_path: Path) -> Image.Image:
    im = Image.open(src_path)
    transparent = has_transparency(im)
    rgba = im.convert("RGBA")

    # Fit proportionally inside INNER_SIZE x INNER_SIZE
    scale = min(INNER_SIZE / rgba.width, INNER_SIZE / rgba.height)
    new_w = max(1, round(rgba.width * scale))
    new_h = max(1, round(rgba.height * scale))
    resized = rgba.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Round corners on opaque square/rectangular icons for a clean IVI look
    if not transparent:
        mask = Image.new("L", (new_w, new_h), 0)
        draw = ImageDraw.Draw(mask)
        radius = max(12, min(new_w, new_h) // 8)
        draw.rounded_rectangle((0, 0, new_w - 1, new_h - 1), radius=radius, fill=255)
        resized.putalpha(mask)

    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    offset_x = (SIZE - new_w) // 2
    offset_y = (SIZE - new_h) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)

    if transparent and has_dark_zones(resized):
        return Image.alpha_composite(get_graphite_tile(), canvas)
    return canvas


def write_nac_tga(rgba: Image.Image, out_path: Path) -> None:
    """Write 256x256 24-bit uncompressed bottom-left TGA (196,652 bytes)."""
    bg = Image.new("RGB", (SIZE, SIZE), DARK_BG)
    bg.paste(rgba, (0, 0), rgba)
    rgb = bg.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    # Convert RGB -> BGR
    r, g, b = rgb.split()
    bgr_bytes = Image.merge("RGB", (b, g, r)).tobytes()

    header = struct.pack(
        "<BBBHHBHHHHBB",
        0,      # id_length
        0,      # color_map_type
        2,      # image_type: uncompressed true-color
        0, 0, 0,  # color map spec
        0, 0,   # x_origin, y_origin
        SIZE, SIZE,
        24,     # bits per pixel
        0x00,   # bottom-left origin descriptor
    )
    footer = struct.pack("<II", 0, 0) + b"TRUEVISION-XFILE.\x00"
    out_path.write_bytes(header + bgr_bytes + footer)


def main() -> None:
    if FRA_DIR.exists():
        shutil.rmtree(FRA_DIR)
    FRA_DIR.mkdir(parents=True, exist_ok=True)

    pi_rows: list[tuple[str, str]] = []
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[1] == "FR":
                pi_rows.append((row[2].upper(), row[3]))

    rendered_cache: dict[str, Image.Image] = {}
    built = 0
    missing = []

    for pi, logo_key in pi_rows:
        canonical = LOGO_ALIASES.get(logo_key, logo_key)
        if canonical not in rendered_cache:
            raw_path = find_raw_file(canonical)
            if raw_path is None:
                missing.append((pi, logo_key))
                continue
            rendered_cache[canonical] = render_256_rgba(raw_path)

        rgba = rendered_cache[canonical]
        png_out = FRA_DIR / f"{pi}.png"
        tga_out = FRA_DIR / f"{pi}.tga"
        rgba.save(png_out, format="PNG", optimize=True)
        write_nac_tga(rgba, tga_out)
        built += 1

    extra_built = 0
    if EXTRA_MANIFEST.exists():
        extra = json.loads(EXTRA_MANIFEST.read_text(encoding="utf-8"))
        for sid, info in sorted(extra.items()):
            canonical = LOGO_ALIASES.get(info["raw_key"], info["raw_key"])
            if canonical not in rendered_cache:
                raw_path = find_raw_file(canonical)
                if raw_path is None:
                    missing.append((sid, canonical))
                    continue
                rendered_cache[canonical] = render_256_rgba(raw_path)
            rgba = rendered_cache[canonical]
            rgba.save(FRA_DIR / f"{sid}.png", format="PNG", optimize=True)
            write_nac_tga(rgba, FRA_DIR / f"{sid}.tga")
            extra_built += 1

    print(f"Built {built}/{len(pi_rows)} original PI + {extra_built} new DAB+ SId pairs ({built + extra_built} total) in {FRA_DIR}")
    if missing:
        print("Missing:", missing)


if __name__ == "__main__":
    main()
