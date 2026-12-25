#!/usr/bin/env python3
"""
Writes new_radio_icons/STATIONS_DEU.md: which German logos the firmware already has,
which this module updates or adds, and which DAB+ services are left without a logo.

Run after fetch_logos_de.py and build_logos.py --country DE.
"""
import difflib
import json

from countries import COUNTRIES, REPO_ROOT, stock_rows
from fetch_logos_de import BRAND_SOURCES, REPORT, STOCK_SOURCES, core, parse_wohnort

COUNTRY = COUNTRIES["DE"]
OUT_MD = COUNTRY.manifest.parent / "STATIONS_DEU.md"

# Firmware codes whose kept logo belongs to a different station than the one now on DAB+ with that code.
# (Firmware names are abbreviated, so renames cannot be told apart from conflicts automatically.)
STOCK_CONFLICTS = {"DE1F": "RSA Radio (Allgäu) in the firmware; STAR FM Franken on DAB+ in Franken"}


INSTALL = """## Installation

Same procedure as for France (see `README.md`), with the `DEU` folder. Preview first: `preview_DEU.html`.

On your computer:

```sh
ssh root@192.168.4.2 "mkdir -p /tmp/new_radio_icons"
scp -r new_radio_icons/stationLogos/DEU root@192.168.4.2:/tmp/new_radio_icons/
```

On the NAC (SSH terminal):

```sh
# 1. Check that all files arrived (expected result: {files})
ls -1 /tmp/new_radio_icons/DEU | wc -l

# 2. Check free space: the German set needs about 100 MB more than the stock logos
df -h /mnt/mmc_ovip

# 3. Persistently back up the original logos (first installation only)
if [ ! -d /Data/mnt-wt/radio_logos_backup/DEU ]; then
    mkdir -p /Data/mnt-wt/radio_logos_backup/DEU
    cp -a /mnt/mmc_ovip/media/datastore/radio/stationLogos/DEU/* /Data/mnt-wt/radio_logos_backup/DEU/
fi

# 4. Install
mount -o remount,rw /mnt/mmc_ovip
cp -f /tmp/new_radio_icons/DEU/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/DEU/
chmod 0644 /mnt/mmc_ovip/media/datastore/radio/stationLogos/DEU/*
sync
mount -o remount,ro /mnt/mmc_ovip
rm -rf /tmp/new_radio_icons
reboot
```

Rollback (also removes the added logos, so the folder is exactly as shipped):

```sh
mount -o remount,rw /mnt/mmc_ovip
rm -f /mnt/mmc_ovip/media/datastore/radio/stationLogos/DEU/*
cp -a /Data/mnt-wt/radio_logos_backup/DEU/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/DEU/
sync
mount -o remount,ro /mnt/mmc_ovip
reboot
```
"""


def describe(spec: tuple[str, str]) -> str:
    kind, value = spec
    return {
        "radiode": f"radio.de `{value}`",
        "wiki": f"Wikipedia: {value}",
        "stock": f"firmware logo of `{value}`",
        "url": value,
    }[kind]


def source_of(info: dict) -> str:
    src, key = info["source"], info["raw_key"]
    if src in ("reuse_prefix", "reuse_name"):
        if key.startswith("STOCK_"):
            return f"firmware logo of `{key[6:]}`"
        if key in BRAND_SOURCES:
            return f"network logo ({describe(BRAND_SOURCES[key])})"
        if key in STOCK_SOURCES:
            return f"same as firmware code ({describe(STOCK_SOURCES[key])})"
        return f"same logo as `{key.removeprefix('DAB_')}`"
    if src.startswith("override_") or src == "radiode":
        return describe(tuple(info["matched"].split(":", 1))) if src.startswith("override_") else f"radio.de: {info['matched']}"
    if src == "radiobrowser":
        return "Radio Browser favicon"
    return src


def different(a: str, b: str) -> bool:
    """True if two labels name different stations, not variants of one name."""
    a, b = core(a).replace(" ", ""), core(b).replace(" ", "")
    return difflib.SequenceMatcher(None, a, b).ratio() < 0.5 and not (a in b or b in a)


def cell(s: str) -> str:
    return s.replace("|", "\\|")


def main() -> None:
    rows = stock_rows(COUNTRY)
    services = parse_wohnort()
    dab_label = {sid: labels.most_common(1)[0][0] for sid, labels in services.items()}
    extra = json.loads(COUNTRY.manifest.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {"extra": {"missing": {}}}
    missing = report["extra"]["missing"]

    kept, updated, added = [], [], []
    for pi, key in rows:
        stock_png = COUNTRY.stock_dir / f"{pi}.png"
        out_png = COUNTRY.out_dir / f"{pi}.png"
        name = (key.split("_", 2)[2] if key.count("_") >= 2 else key).replace("_", " ")
        line = [pi, name, dab_label.get(pi, "—")]
        if not stock_png.exists():
            added.append(line + [describe(STOCK_SOURCES[key]) if key in STOCK_SOURCES else "—"])
        elif out_png.read_bytes() == stock_png.read_bytes():
            kept.append(line)
        else:
            updated.append(line + [describe(STOCK_SOURCES[key])])

    conflicts = []
    for sid, info in extra.items():
        others = [o for o in info.get("other_names", []) if different(info["name"], o)]
        if others:
            conflicts.append((sid, info["name"], ", ".join(others)))
    # Kept firmware logos whose code is broadcast today under another station's name
    stock_conflicts = [(pi, n, d) for pi, n, d in kept if pi in STOCK_CONFLICTS]

    md = []
    md.append("# German radio logos (DEU) — station list\n")
    md.append(
        "Generated by `scripts/list_stations_de.py`. Station codes are the RDS PI code (FM) or the "
        "DAB+ service ID; the NAC looks up `stationLogos/DEU/<code>.png|.tga`.\n"
    )
    md.append("| | Codes |\n|---|---:|")
    md.append(f"| Already in the firmware, logo **kept** | {len(kept)} |")
    md.append(f"| Already in the firmware, logo **updated** | {len(updated)} |")
    md.append(f"| Listed in the firmware without a logo file, logo **added** | {len(added)} |")
    md.append(f"| **New** DAB+ service IDs added | {len(extra)} |")
    md.append(f"| **Total** logo pairs in `stationLogos/DEU` | {len(rows) + len(extra)} |")
    md.append(f"| DAB+ services found but left without logo | {len(missing)} |\n")
    md.append(INSTALL.format(files=2 * (len(rows) + len(extra))))

    md.append(f"## 1. Already in the firmware — logo kept ({len(kept)})\n")
    md.append("The firmware logo is current; the file is copied unchanged.\n")
    md.append("| Code | Firmware name | Name on DAB+ today |\n|---|---|---|")
    md += [f"| `{pi}` | {cell(n)} | {cell(d)} |" for pi, n, d in kept]

    md.append(f"\n## 2. Already in the firmware — logo updated ({len(updated)})\n")
    md.append("The firmware logo is outdated (rebrand or renamed station) and is replaced.\n")
    md.append("| Code | Firmware name | Name on DAB+ today | New logo from |\n|---|---|---|---|")
    md += [f"| `{pi}` | {cell(n)} | {cell(d)} | {cell(s)} |" for pi, n, d, s in updated]

    md.append(f"\n## 3. Listed in the firmware without a logo file — added ({len(added)})\n")
    md.append("| Code | Firmware name | Name on DAB+ today | Logo from |\n|---|---|---|---|")
    md += [f"| `{pi}` | {cell(n)} | {cell(d)} | {cell(s)} |" for pi, n, d, s in added]

    md.append(f"\n## 4. New DAB+ service IDs — added ({len(extra)})\n")
    md.append(
        "Service IDs broadcast on German DAB+ ensembles (wohnort.org) that the firmware has no logo for. "
        "*Ensembles* = number of DAB+ ensembles carrying the service.\n"
    )
    md.append("| Code | Station (DAB+ label) | Ensembles | Logo from |\n|---|---|---:|---|")
    md += [
        f"| `{sid}` | {cell(info['name'])} | {info['muxes']} | {cell(source_of(info))} |"
        for sid, info in sorted(extra.items())
    ]

    md.append(f"\n## 5. DAB+ services left without a logo ({len(missing)})\n")
    md.append(
        "No reliable logo found, or skipped on purpose because the only image found was a photo, "
        "a sub-channel or another station. They keep the NAC's default display.\n"
    )
    md.append("| Code | DAB+ label | Reason |\n|---|---|---|")
    for sid, info in sorted(missing.items()):
        reason = "skipped: no reliable logo" if info.get("skipped") else "no logo found"
        md.append(f"| `{sid}` | {cell(info['name'])} | {reason} |")

    md.append("\n## Shared codes\n")
    md.append(
        "One code can carry different stations in different regions. Only one logo per code is possible; "
        "the station on the most ensembles wins.\n"
    )
    md.append("| Code | Logo shows | Also used by |\n|---|---|---|")
    md += [f"| `{pi}` | {cell(n)} (firmware) | {cell(d)} (DAB+) |" for pi, n, d in stock_conflicts]
    md += [f"| `{sid}` | {cell(n)} | {cell(o)} |" for sid, n, o in conflicts]

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_MD.relative_to(REPO_ROOT)}: kept {len(kept)}, updated {len(updated)}, added {len(added)}, "
          f"new {len(extra)}, without logo {len(missing)}")


if __name__ == "__main__":
    main()
