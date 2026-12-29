#!/usr/bin/env python3
"""
Fetches Turkish (TUR) radio logos for NAC Wave 4.

Which codes: Turkish FM stations send RDS PI codes 3xxx (3 = Türkiye). The code list
comes from the FM-DX transmitter database (maps.fmdx.org, the one the FM-DX webserver
uses), which gives every Turkish FM transmitter with its PI code and station name.
SOURCES below holds a hand-checked logo source for each code one station clearly owns:
  - codes on 10 or more transmitters where one station has at least 80 % of them,
  - well-known national and Istanbul stations on fewer transmitters,
  - firmware-list codes now used by another station (3211, 3233, 322C, 323C, 91FF),
  - Best FM's own DAB+ service ID in Istanbul (3498, from wohnort.org). The other
    Istanbul DAB+ services use their FM PI code as service ID.
Firmware-list codes that are not in SOURCES keep the firmware's own logo.

Writes new_radio_icons/sources_raw_TUR/, new_radio_icons/extra_codes_TUR.json and
new_radio_icons/STATIONS_TUR.md. Then: build_logos.py --country TR, verify_logos.py
--country TR, generate_preview.py --country TR.

Usage:
    python3 fetch_logos_tr.py            # uses the cached transmitter list in scratch/ when present
    python3 fetch_logos_tr.py --refresh  # downloads the transmitter list again
"""
import argparse
import collections
import json
import shutil
import urllib.parse

from countries import COUNTRIES, MODULE_ROOT, REPO_ROOT, stock_rows
from fetch_common import API_HEADERS, download_image, http_get, radiode_logo, radiode_station, wiki_image

COUNTRY = COUNTRIES["TR"]
RAW_DIR = COUNTRY.raw_dir
MANIFEST = COUNTRY.manifest
STATIONS_MD = MODULE_ROOT / "STATIONS_TUR.md"
FMDX_JSON = REPO_ROOT / "scratch" / "fmdx_tur.json"
# The API returns the whole database whatever the position; this one is the middle of Türkiye.
FMDX_URL = "https://maps.fmdx.org/api/?qth=39.0,35.0"

# code -> (station, source). Sources: ("radiode", radio.de station id), ("wiki", "<lang>:<article>")
# (the logo in the article's infobox), ("url", image URL), ("stock", firmware code whose logo
# is reused), ("same", another code of this list whose logo is reused).
SOURCES: dict[str, tuple[str, tuple[str, str]]] = {
    # --- Firmware list: new logo for the same station
    "3201": ("TRT FM", ("wiki", "tr:TRT FM")),
    "3202": ("TRT Radyo 1", ("wiki", "tr:TRT Radyo 1")),
    "3207": ("TRT Türkü", ("wiki", "tr:TRT Türkü")),
    "3217": ("Akra FM", ("radiode", "akra-fm")),
    "3219": ("Alem FM", ("radiode", "radyolandalemfm")),
    "3231": ("Semerkand Radyo", ("radiode", "semerkand")),
    "3234": ("Radyo 7", ("radiode", "radyo7")),
    "3481": ("Radyo Seymen", ("radiode", "radyoseymen")),
    "321D": ("Best FM", ("radiode", "bestfm")),
    "321E": ("Show Radyo", ("radiode", "showradyo")),
    # --- Firmware list: the code now belongs to another station
    "3211": ("A Spor Radyo", ("radiode", "a-spor-radyo")),       # firmware: Radyo Mehtap
    "3233": ("Erkam Radyo", ("url", "https://www.erkamradyo.com/images/mobil.png")),  # firmware: Moral FM
    "323C": ("Vav Radyo", ("url", "https://i.tmgrup.com.tr/vavradyo/site/v2/c/i/apple-touch-icon-new-120x120.png")),  # firmware: Radyo Cihan (closed 2016)
    "322C": ("Vav Radyo", ("same", "323C")),                      # firmware: Burç FM
    "91FF": ("Diyanet Radyo", ("same", "3220")),                  # firmware: Diyanet Kur'an Radyo
    # --- TRT
    "3203": ("TRT Radyo 3", ("wiki", "tr:TRT Radyo 3")),
    "3208": ("TRT Nağme", ("wiki", "tr:TRT Nağme")),
    "3209": ("TRT Radyo Haber", ("wiki", "tr:TRT Radyo Haber")),
    # --- Public and religious
    "32CC": ("Türkiye Polis Radyosu", ("wiki", "tr:Polis Radyosu")),
    "3220": ("Diyanet Radyo", ("radiode", "diyanet-radyo-resmi")),
    "92FF": ("Diyanet Radyo", ("same", "3220")),
    "32FB": ("Diyanet Risalet Radyo", ("radiode", "diyanet-risalet-radyo")),
    "32BE": ("Diyanet Kur'an Radyo", ("stock", "91FF")),          # the firmware's Kur'an Radyo logo
    # --- News and sport
    "322D": ("A Haber Radyo", ("wiki", "tr:A Haber")),
    "346E": ("Habertürk Radyo", ("wiki", "tr:Habertürk Radyo")),
    "340C": ("CNN Türk Radyo", ("wiki", "tr:CNN Türk Radyo")),
    "3492": ("Bloomberg HT Radyo", ("radiode", "bloomberg-ht-radyo")),
    "322F": ("Radyo Spor", ("radiode", "radyo-spor")),
    "3470": ("Lig Radyo", ("radiode", "ligradyo")),
    "349D": ("Radyo Gol", ("radiode", "radyo-gol")),
    "31BD": ("Radyo Trafik İstanbul", ("wiki", "tr:Radyo Trafik")),  # radio.de's Istanbul entry shows the Ankara logo
    # --- Music, national networks
    "34FA": ("Kafa Radyo", ("radiode", "kafaradyo")),
    "3294": ("Radyo Turkuvaz", ("radiode", "radyoturkuvaz")),
    "321B": ("Radyo 45'lik", ("radiode", "radyo45lik")),
    "3212": ("Joy Türk", ("radiode", "joyturk")),
    "345C": ("Joy FM", ("radiode", "joyfm")),
    "3230": ("Kral FM", ("radiode", "kralfm")),
    "3214": ("Kral Pop", ("radiode", "kralpop")),
    "322A": ("Radyo D", ("radiode", "radyod104")),
    "3227": ("Power Türk", ("radiode", "powerturk")),
    "3474": ("Radyo Fenomen", ("radiode", "fenomen")),
    "3213": ("Fenomen Türk", ("radiode", "fenomenturk")),
    "3222": ("Slow Türk", ("radiode", "slowturk")),
    "3460": ("Virgin Radio Türkiye", ("wiki", "tr:Virgin Radio (Türkiye)")),
    "345A": ("Pal FM", ("radiode", "palfm")),
    # --- Istanbul
    "3484": ("Radyo Eksen", ("radiode", "radioeksen")),
    "3443": ("Star Artı", ("radiode", "star-arti-988-fm")),
    "3540": ("Radyo Voyage", ("radiode", "radiovoyage")),
    "3449": ("Radyo 2000", ("radiode", "radyo2000")),
    "340E": ("Baba Radyo", ("radiode", "babaradyo")),
    "348D": ("Radyo Alaturka", ("radiode", "radyoalaturka")),
    "3415": ("Karadeniz FM", ("radiode", "karadenizfm")),
    "3596": ("İstanbul FM", ("stock", "347B")),                   # the firmware's İstanbul FM logo
    "3498": ("Best FM (DAB+ Istanbul)", ("same", "321D")),
    # --- Regional
    "3493": ("Küpe FM", ("radiode", "kupe-fm")),
    "3468": ("Radyo Mastika", ("radiode", "radyo-mastika-1030-fm")),
}

# Transparent logos with dark text next to bright colours: put them on a white tile
# (the automatic choice would take the dark one, and the dark text would vanish).
WHITE_TILE = {"3201", "3202", "3203", "3207", "3208", "3209", "322D", "31BD"}

# Codes on 10+ transmitters (or well known) left without a new logo, and why.
SKIPPED: dict[str, str] = {
    "3200": "shared by many stations (Erkam, Vav, TRT, Diyanet, local stations): firmware's generic TRT logo kept",
    "3210": "TRT Radyo Kurdî: only a small favicon found",
    "325F": "Kalp FM: not on radio.de, only a small favicon found",
    "3229": "Metro FM: not on radio.de, only a small favicon found",
    "346C": "Lalegül FM: no logo source found",
    "348A": "Meteorolojinin Sesi Radyosu: no logo source found",
    "3235": "Pal Nostalji: radio.de has no logo, only a small favicon found",
    "3888": "Ribat FM (Konya): no logo source found",
    "3226": "Number 1 Türk: no logo source found",
    "321C": "Number 1 FM: no logo source found",
    "3575": "24 Radyo: no logo source found",
    "346D": "Radyo Trio: no logo source found",
    "3205": "TRT World Radio: code shared with other TRT services",
    "3712": "shared by several local stations",
    "3CBB": "Radyo Mars: the station's logo URL does not answer",
    "3228": "Radyo Sputnik: only the brand's triangle icon found, without the name",
}


def load_fmdx(refresh: bool) -> dict:
    """{"update": date, "codes": {PI: {station: transmitters}}} for the Turkish transmitters."""
    if refresh or not FMDX_JSON.exists():
        data = json.loads(http_get(FMDX_URL, {**API_HEADERS, "Accept": "application/json"}, timeout=180))
        codes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
        for loc in data.get("locations", {}).values():
            if loc.get("itu") != "TUR":
                continue
            for st in loc.get("stations", []):
                if st.get("pi"):
                    codes[st["pi"].upper()][st["station"].strip()] += 1
        FMDX_JSON.parent.mkdir(parents=True, exist_ok=True)
        FMDX_JSON.write_text(
            json.dumps({"update": data.get("update"), "codes": {k: dict(v) for k, v in sorted(codes.items())}},
                       ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return json.loads(FMDX_JSON.read_text(encoding="utf-8"))


def resolve(spec: tuple[str, str]) -> str | None:
    kind, value = spec
    if kind == "radiode":
        p = radiode_station(value)
        return radiode_logo(p) if p else None
    if kind == "wiki":
        lang, title = value.split(":", 1)
        return wiki_image(title, lang)
    if kind == "url":
        return value
    raise ValueError(spec)


def save_raw(code: str, spec: tuple[str, str]) -> dict | None:
    key = f"TR_{code}"
    for old in RAW_DIR.glob(f"{key}.*"):
        old.unlink()
    if spec[0] == "stock":
        shutil.copyfile(COUNTRY.stock_dir / f"{spec[1]}.png", RAW_DIR / f"{key}.png")
        return {"url": f"firmware {COUNTRY.iso3}/{spec[1]}.png", "size": [256, 256]}
    url = resolve(spec)
    got = download_image(url) if url else None
    if not got:
        return None
    raw, ext, w, h = got
    (RAW_DIR / f"{key}{ext}").write_bytes(raw)
    return {"url": url, "size": [w, h]}


def describe(spec: tuple[str, str]) -> str:
    kind, value = spec
    if kind == "radiode":
        return f"radio.de `{value}`"
    if kind == "wiki":
        lang, title = value.split(":", 1)
        return f"Wikipedia ({lang}): {title}"
    if kind == "url":
        return f"web: {urllib.parse.urlparse(value).netloc}"
    if kind == "stock":
        return f"firmware logo of `{value}`"
    return f"same logo as `{value}`"


def on_air(fmdx: dict, code: str) -> tuple[int, str]:
    stations = fmdx["codes"].get(code, {})
    if not stations:
        return 0, "not in the transmitter list"
    top = sorted(stations.items(), key=lambda kv: -kv[1])
    return sum(stations.values()), ", ".join(f"{name} ({n})" for name, n in top[:2])


def write_stations_md(fmdx: dict, manifest: dict, failed: dict[str, str]) -> None:
    rows = stock_rows(COUNTRY)
    stock_codes = [pi for pi, _ in rows]
    new_codes = [c for c in manifest if c not in stock_codes]
    md = [
        "# Turkish radio logos (TUR) — station list\n\n",
        "Generated by `scripts/fetch_logos_tr.py`. Station codes are the RDS PI code (FM) or the DAB+ service ID; "
        "the NAC looks up `stationLogos/TUR/<code>.png|.tga`. Transmitter counts: FM-DX transmitter database "
        f"(maps.fmdx.org), state of {fmdx.get('update')}.\n\n",
        "| | Codes |\n|---|---:|\n",
        f"| Firmware list, logo **kept** | {sum(1 for pi in stock_codes if pi not in manifest)} |\n",
        f"| Firmware list, logo **updated** (same or other station) | {sum(1 for pi in stock_codes if pi in manifest)} |\n",
        f"| **New** codes | {len(new_codes)} |\n",
        f"| **Total** logo pairs in `stationLogos/TUR` | {len(stock_codes) + len(new_codes)} |\n\n",
        "## Installation\n\n",
        "Same scripts as for France (see `README.md`, section Installation), with `TUR`. Preview first: `preview_TUR.html`.\n\n",
        "```sh\nsh new_radio_icons/scripts/deploy_logos.sh --reboot TUR\n```\n\n",
        "Rollback:\n\n```sh\nsh new_radio_icons/scripts/deploy_logos.sh --rollback --reboot TUR\n```\n\n",
        f"## 1. Firmware list ({len(stock_codes)})\n\n",
        "| Code | Firmware logo key | Logo | On air (transmitters) |\n|---|---|---|---|\n",
    ]
    for pi, key in rows:
        n, who = on_air(fmdx, pi)
        if pi in manifest:
            logo = f"**updated**: {manifest[pi]['name']} — {describe(tuple(manifest[pi]['spec']))}"
        else:
            logo = "kept" + (f" ({SKIPPED[pi]})" if pi in SKIPPED else "")
        md.append(f"| `{pi}` | {key} | {logo} | {who} |\n")
    md += [f"\n## 2. New codes ({len(new_codes)})\n\n", "| Code | Station | Transmitters | Logo source |\n|---|---|---:|---|\n"]
    for code in sorted(new_codes, key=lambda c: (-on_air(fmdx, c)[0], c)):
        e = manifest[code]
        md.append(f"| `{code}` | {e['name']} | {on_air(fmdx, code)[0]} | {describe(tuple(e['spec']))} |\n")
    left = {c: r for c, r in SKIPPED.items() if c not in stock_codes}
    left.update(failed)
    md += [f"\n## 3. Left without a logo ({len(left)})\n\n", "| Code | Transmitters | Why |\n|---|---:|---|\n"]
    for code, why in sorted(left.items(), key=lambda kv: (-on_air(fmdx, kv[0])[0], kv[0])):
        md.append(f"| `{code}` | {on_air(fmdx, code)[0]} | {why} |\n")
    STATIONS_MD.write_text("".join(md), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="download the FM-DX transmitter list again")
    args = parser.parse_args()

    fmdx = load_fmdx(args.refresh)
    if RAW_DIR.exists():
        shutil.rmtree(RAW_DIR)
    RAW_DIR.mkdir(parents=True)

    manifest: dict[str, dict] = {}
    failed: dict[str, str] = {}
    # Own sources first, then the codes that reuse another code's logo.
    for code, (name, spec) in sorted(SOURCES.items(), key=lambda kv: kv[1][1][0] == "same"):
        n = on_air(fmdx, code)[0]
        if spec[0] == "same":
            if spec[1] not in manifest:
                failed[code] = f"{name}: the logo of {spec[1]} could not be fetched"
                continue
            manifest[code] = {"name": name, "transmitters": n, "raw_key": manifest[spec[1]]["raw_key"], "spec": list(spec)}
            print(f"OK    {code} {name:28s} same as {spec[1]}")
            continue
        info = save_raw(code, spec)
        if not info:
            failed[code] = f"{name}: {describe(spec)} gave no usable image"
            print(f"MISS  {code} {name:28s} {spec[0]}:{spec[1]}")
            continue
        manifest[code] = {"name": name, "transmitters": n, "raw_key": f"TR_{code}", "spec": list(spec), **info}
        if code in WHITE_TILE:
            manifest[code]["background"] = "white"
        print(f"OK    {code} {name:28s} {info['size'][0]}x{info['size'][1]}  {spec[0]}:{spec[1]}")

    manifest = dict(sorted(manifest.items()))
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_stations_md(fmdx, manifest, failed)
    print(f"\n{len(manifest)}/{len(SOURCES)} codes with a logo in {MANIFEST.name}; {len(failed)} failed; wrote {STATIONS_MD.name}")


if __name__ == "__main__":
    main()
