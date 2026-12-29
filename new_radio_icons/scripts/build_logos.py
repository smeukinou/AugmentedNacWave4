#!/usr/bin/env python3
"""
Convertit les logos bruts téléchargés (sources_raw*/) en paires conformes au
firmware NAC Wave 4 (256x256 PNG RGBA + 256x256 TGA 24-bit BGR) pour les codes
PI d'un pays listés dans PI_Code_List.csv, plus les codes du manifeste extra.

Converts downloaded raw logos into NAC Wave 4 PNG/TGA pairs for one country:
    python3 build_logos.py                # France (FRA), default
    python3 build_logos.py --country DE   # Germany (DEU)
"""
import hashlib
import json
import shutil
import struct
from pathlib import Path
from PIL import Image, ImageDraw

from countries import Country, country_from_args, stock_rows

SIZE = 256
INNER_SIZE = 228  # 14px margin around logo inside 256x256 tile
TILE_PADDING = 18  # logo padding inside the white tile used for dark logos
DARK_BG = (11, 17, 30)  # #0B111E (better_radio IVI tile background)


def find_raw_file(country: Country, logo_key: str) -> Path | None:
    key = country.aliases.get(logo_key, logo_key)
    matches = sorted(country.raw_dir.glob(f"{key}.*"))
    return matches[0] if matches else None


def has_transparency(im: Image.Image) -> bool:
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        alpha = im.convert("RGBA").getchannel("A")
        extrema = alpha.getextrema()
        return extrema[0] < 250
    return False


def is_mostly_dark(rgba: Image.Image) -> bool:
    """True if most visible pixels would have poor contrast on the dark radio screen."""
    small = rgba.copy()
    small.thumbnail((128, 128))
    visible = dark = 0
    px = small.tobytes()  # RGBA, 4 bytes per pixel
    for i in range(0, len(px), 4):
        r, g, b, a = px[i], px[i + 1], px[i + 2], px[i + 3]
        if a < 128:
            continue
        visible += 1
        if 0.2126 * r + 0.7152 * g + 0.0722 * b < 80:
            dark += 1
    return visible > 0 and dark / visible > 0.35


def fit(im: Image.Image, box: int) -> Image.Image:
    scale = min(box / im.width, box / im.height)
    return im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.Resampling.LANCZOS)


def rounded_mask(w: int, h: int) -> Image.Image:
    mask = Image.new("L", (w, h), 0)
    radius = max(12, min(w, h) // 8)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    return mask


def border_colour(rgb: Image.Image) -> tuple[int, int, int]:
    """Most common colour on the outer edge of an opaque image (its background)."""
    w, h = rgb.size
    edge = [rgb.getpixel((x, y)) for x in range(w) for y in (0, h - 1)]
    edge += [rgb.getpixel((x, y)) for y in range(h) for x in (0, w - 1)]
    # Quantise a little so JPEG noise does not split the background colour.
    buckets: dict[tuple[int, int, int], list[tuple[int, int, int]]] = {}
    for px in edge:
        buckets.setdefault((px[0] // 8, px[1] // 8, px[2] // 8), []).append(px)
    # The exact colour seen most often inside the most common bucket.
    best = max(buckets.values(), key=len)
    return max(set(best), key=best.count)


def render_full_tile(im: Image.Image, transparent: bool, rgba: Image.Image, background: str | None = None) -> Image.Image:
    """Opaque 256x256 tile filled edge to edge, square corners (firmware look)."""
    if not transparent:
        rgb = rgba.convert("RGB")
        if rgb.width != rgb.height:
            # Pad a rectangular logo to a square with its own background colour.
            side = max(rgb.size)
            square = Image.new("RGB", (side, side), border_colour(rgb))
            square.paste(rgb, ((side - rgb.width) // 2, (side - rgb.height) // 2))
            rgb = square
        return rgb.resize((SIZE, SIZE), Image.Resampling.LANCZOS).convert("RGBA")
    # Transparent logo: crop to its visible part and put it on a full opaque tile,
    # white behind dark logos, the radio screen's dark blue behind light ones.
    bbox = rgba.getchannel("A").getbbox()
    logo = rgba.crop(bbox) if bbox else rgba
    # Manifest "background": "white" | "dark" overrides the choice (for dark text next to
    # bright colours, which the dark-pixel share alone gets wrong).
    white = background == "white" or (background is None and is_mostly_dark(logo))
    bg = (255, 255, 255, 255) if white else DARK_BG + (255,)
    logo = fit(logo, SIZE - 2 * TILE_PADDING)
    canvas = Image.new("RGBA", (SIZE, SIZE), bg)
    canvas.alpha_composite(logo, ((SIZE - logo.width) // 2, (SIZE - logo.height) // 2))
    return canvas


def render_256_rgba(
    src_path: Path, light_tile_for_dark: bool = False, full_tile: bool = False, background: str | None = None
) -> Image.Image:
    im = Image.open(src_path)
    transparent = has_transparency(im)
    rgba = im.convert("RGBA")

    if full_tile:
        return render_full_tile(im, transparent, rgba, background)

    if transparent and light_tile_for_dark and is_mostly_dark(rgba):
        # Dark logo on transparent background: place it on a white rounded tile.
        bbox = rgba.getchannel("A").getbbox()
        logo = fit(rgba.crop(bbox) if bbox else rgba, INNER_SIZE - 2 * TILE_PADDING)
        resized = Image.new("RGBA", (INNER_SIZE, INNER_SIZE), (255, 255, 255, 255))
        resized.alpha_composite(logo, ((INNER_SIZE - logo.width) // 2, (INNER_SIZE - logo.height) // 2))
        resized.putalpha(rounded_mask(INNER_SIZE, INNER_SIZE))
    else:
        # Fit proportionally inside INNER_SIZE x INNER_SIZE
        resized = fit(rgba, INNER_SIZE)
        # Round corners on opaque square/rectangular icons for a clean IVI look
        if not transparent:
            resized.putalpha(rounded_mask(resized.width, resized.height))

    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    offset_x = (SIZE - resized.width) // 2
    offset_y = (SIZE - resized.height) // 2
    canvas.paste(resized, (offset_x, offset_y), resized)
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


def write_checksums(out_dir: Path) -> Path:
    """stationLogos/<ISO3>.sha256 next to the folder, in sha256sum format; install_logos.sh checks it."""
    lines = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in sorted(out_dir.iterdir())
        if p.is_file()
    ]
    sums = out_dir.parent / f"{out_dir.name}.sha256"
    sums.write_text("".join(lines), encoding="ascii")
    return sums


def main() -> None:
    country = country_from_args(__doc__)
    out_dir = country.out_dir
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    pi_rows = stock_rows(country)
    rendered_cache: dict[tuple[str, str | None], Image.Image] = {}
    built = 0
    kept_stock = []
    missing = []

    def render(logo_key: str, background: str | None = None) -> Image.Image | None:
        canonical = country.aliases.get(logo_key, logo_key)
        cache_key = (canonical, background)
        if cache_key not in rendered_cache:
            raw_path = find_raw_file(country, canonical)
            if raw_path is None:
                return None
            rendered_cache[cache_key] = render_256_rgba(
                raw_path, country.light_tile_for_dark, country.full_tile, background
            )
        return rendered_cache[cache_key]

    extra = json.loads(country.manifest.read_text(encoding="utf-8")) if country.manifest.exists() else {}

    for pi, logo_key in pi_rows:
        if pi in extra:
            continue  # built from the manifest below
        rgba = render(logo_key)
        if rgba is None:
            stock_png, stock_tga = country.stock_dir / f"{pi}.png", country.stock_dir / f"{pi}.tga"
            if country.keep_stock_fallback and stock_png.exists() and stock_tga.exists():
                shutil.copyfile(stock_png, out_dir / f"{pi}.png")
                shutil.copyfile(stock_tga, out_dir / f"{pi}.tga")
                kept_stock.append(pi)
            else:
                missing.append((pi, logo_key))
            continue
        rgba.save(out_dir / f"{pi}.png", format="PNG", optimize=True)
        write_nac_tga(rgba, out_dir / f"{pi}.tga")
        built += 1

    extra_built = 0
    for sid, info in sorted(extra.items()):
        rgba = render(info["raw_key"], info.get("background"))
        if rgba is None:
            missing.append((sid, info["raw_key"]))
            continue
        rgba.save(out_dir / f"{sid}.png", format="PNG", optimize=True)
        write_nac_tga(rgba, out_dir / f"{sid}.tga")
        extra_built += 1

    stock_total = built + len(kept_stock)
    overridden = sum(1 for pi, _ in pi_rows if pi in extra)
    from_list = f" ({overridden} of them firmware-list codes)" if overridden else ""
    print(
        f"Built {stock_total}/{len(pi_rows) - overridden} original PI ({built} new logos, {len(kept_stock)} kept from firmware)"
        f" + {extra_built} manifest pairs{from_list} ({stock_total + extra_built} total) in {out_dir}"
    )
    print(f"Checksums: {write_checksums(out_dir)}")
    if missing:
        print("Missing:", missing)


if __name__ == "__main__":
    main()
