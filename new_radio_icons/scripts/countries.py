#!/usr/bin/env python3
"""
Per-country settings shared by build_logos.py, verify_logos.py and generate_preview.py.

Each country maps to one folder of the NAC logo store
(/mnt/mmc_ovip/media/datastore/radio/stationLogos/<iso3>/) and to the rows of
PI_Code_List.csv whose CC column matches `cc`.
"""
import argparse
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MODULE_ROOT = REPO_ROOT / "new_radio_icons"
FIRMWARE_LOGOS = (
    REPO_ROOT / "extracted_firmware/app-resources/radio-app-data-resource/media/datastore/radio/stationLogos"
)
CSV_PATH = FIRMWARE_LOGOS / "PI_Code_List.csv"


@dataclass(frozen=True)
class Country:
    cc: str                      # CC column of PI_Code_List.csv
    iso3: str                    # logo folder name on the NAC
    raw_dir: Path                # downloaded source logos, named <logo key>.<ext>
    manifest: Path               # extra DAB+/FM codes not in PI_Code_List.csv
    aliases: dict[str, str] = field(default_factory=dict)  # logo key -> logo key sharing the same image
    # Put transparent logos whose visible pixels are mostly dark on a white tile,
    # so they stay readable on the dark radio screen.
    light_tile_for_dark: bool = False
    # When no downloaded logo exists for a stock code, keep the firmware's own files.
    keep_stock_fallback: bool = False
    # Fill the whole 256x256 tile edge to edge with square corners, like the firmware's
    # own logos, instead of a rounded logo with a 14 px margin (the FRA look).
    full_tile: bool = False

    @property
    def out_dir(self) -> Path:
        return MODULE_ROOT / "stationLogos" / self.iso3

    @property
    def stock_dir(self) -> Path:
        return FIRMWARE_LOGOS / self.iso3

    @property
    def preview_html(self) -> Path:
        return MODULE_ROOT / ("preview.html" if self.cc == "FR" else f"preview_{self.iso3}.html")


COUNTRIES = {
    "FR": Country(
        cc="FR",
        iso3="FRA",
        raw_dir=MODULE_ROOT / "sources_raw",
        manifest=MODULE_ROOT / "extra_dab_sids.json",
        aliases={
            "FR_F2F8_NRJ": "FR_F220_NRJ",
            "FR_F2F9_CHERIEFM": "FR_F224_CHERIEFM",
            "FR_F2FA_NOSTALGI": "FR_F218_NOSTALGI",
            "FR_FC67_STAR": "FR_F440_STAR",
        },
    ),
    "DE": Country(
        cc="DE",
        iso3="DEU",
        raw_dir=MODULE_ROOT / "sources_raw_DEU",
        manifest=MODULE_ROOT / "extra_dab_sids_DEU.json",
        light_tile_for_dark=True,
        keep_stock_fallback=True,
        full_tile=True,
    ),
    "TR": Country(
        cc="TR",
        iso3="TUR",
        raw_dir=MODULE_ROOT / "sources_raw_TUR",
        # Every Turkish code is listed here by code, firmware codes too: the firmware
        # gives 3200/3202 and 322E/4141 the same logo key, but they need different logos.
        manifest=MODULE_ROOT / "extra_codes_TUR.json",
        light_tile_for_dark=True,
        keep_stock_fallback=True,
        full_tile=True,
    ),
}


def country_from_args(description: str) -> Country:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--country", default="FR", choices=sorted(COUNTRIES), help="country to process (default: FR)")
    return COUNTRIES[parser.parse_args().country]


def stock_rows(country: Country) -> list[tuple[str, str]]:
    """(PI/SId, logo key) rows of PI_Code_List.csv for this country."""
    import csv

    rows = []
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[1] == country.cc:
                rows.append((row[2].upper(), row[3]))
    return rows
