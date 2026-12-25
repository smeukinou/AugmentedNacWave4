#!/usr/bin/env python3
"""
Fetches German (DEU) radio logos for NAC Wave 4.

1. Firmware list (PI_Code_List.csv, CC=DE): downloads a current logo for the stock
   codes whose firmware logo is outdated or missing (STOCK_SOURCES). Every other
   stock code keeps the firmware's own files (see build_logos.py keep_stock_fallback).
2. New DAB+ service IDs: parses the wohnort.org DAB pages of Germany and its 16 states,
   keeps German service IDs (D***, 1***) that are not in the firmware list, and finds a
   logo for each one:
     - regional variants of a network reuse the network's logo (REUSE_PREFIXES),
     - otherwise the radio.de station search (same company as radio.fr), with
       with hand-checked sources in LABEL_OVERRIDES for labels the search gets wrong,
     - otherwise the Radio Browser favicon.
   Writes new_radio_icons/extra_dab_sids_DEU.json and new_radio_icons/sources_raw_DEU/.

Usage:
    python3 fetch_logos_de.py            # uses cached downloads in scratch/ when present
    python3 fetch_logos_de.py --refresh  # re-downloads wohnort.org pages and Radio Browser list
"""
import argparse
import collections
import concurrent.futures
import difflib
import html
import io
import json
import re
import shutil
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

from countries import COUNTRIES, REPO_ROOT, stock_rows

COUNTRY = COUNTRIES["DE"]
RAW_DIR = COUNTRY.raw_dir
MANIFEST = COUNTRY.manifest
SCRATCH = REPO_ROOT / "scratch"
WOHNORT_DIR = SCRATCH / "wohnort_de"
RB_JSON = SCRATCH / "rb_de.json"
REPORT = SCRATCH / "fetch_report_DEU.json"

WOHNORT_PAGES = [
    "germany", "bw", "bayern", "berlin", "bremen", "hh", "hessen", "mv", "ns",
    "nrw", "rp", "saar", "sachsen", "sa", "sh", "thueringen",
]

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}
API_HEADERS = {"User-Agent": "NAC-Radio-Logos/1.0 (https://github.com/smeukinou/AugmentedNacWave4)"}
RADIODE_API = "https://prod.radio-api.net/stations"

# Service labels that are not radio programmes (tests, data, warning channels).
EXCLUDE_NAME = re.compile(r"\btest\b|^irt\b|krekel|warnkanal|^asa\b|dokdeb", re.IGNORECASE)

# ---------------------------------------------------------------------------
# 1. Firmware list: stock codes that get a new logo.
#    logo key (4th CSV column) -> ("radiode", station id) | ("wiki", de.wikipedia title)
#    Chosen after comparing each firmware logo with the station's current logo.
# ---------------------------------------------------------------------------
STOCK_SOURCES: dict[str, tuple[str, str]] = {
    # Bayerischer Rundfunk: 2024 BR redesign, B5 aktuell renamed BR24
    "DE_D311_BAYERN_1": ("radiode", "bayern1"),
    "DE_D312_BAYERN_2": ("radiode", "bayern2"),
    "DE_D313_BAYERN_3": ("radiode", "bayern3"),
    "DE_D314_BR_KLASS": ("radiode", "brklassik"),
    "DE_D315_B5_AKT": ("radiode", "br24"),
    "DE_D318_ANTENNE": ("wiki", "Antenne Bayern"),
    # Hessischer Rundfunk: new wordmarks; YOU FM became "DASDING vom hr"
    "DE_D361_HR1": ("radiode", "hr1"),
    "DE_D362_HR2": ("radiode", "hr2kultur"),
    "DE_D363_HR3": ("radiode", "hr3"),
    "DE_D364_HR4": ("radiode", "hr4"),
    "DE_D366_YOU_FM": ("radiode", "youfm"),
    "DE_D367_HR_INFO": ("radiode", "hrinfo"),
    "DE_D369_PLANET": ("radiode", "planet"),
    # Norddeutscher Rundfunk: current logos
    "DE_D371_NDR_1_MV": ("radiode", "ndr1neubrandenburg"),
    "DE_D381_NDR1_NDS": ("radiode", "ndr1oldenburg"),
    "DE_D382_NDR_2": ("radiode", "ndr2"),
    "DE_D383_NDR_KULT": ("radiode", "ndrkultur"),
    "DE_D384_NDR_INFO": ("radiode", "ndrinfoniedersachsen"),
    "DE_D385_N_JOY": ("radiode", "n-joy"),
    # Südwestrundfunk: SWR2 renamed SWR Kultur; new DASDING logo
    "DE_D3A2_SWR2": ("radiode", "swr2"),
    "DE_D3A5_DASDING": ("radiode", "dasding"),
    # Mitteldeutscher Rundfunk: MDR JUMP redesign; "MDR 1 Radio ..." renamed MDR SACHSEN / MDR THÜRINGEN
    "DE_D3C2_MDR_JUMP": ("radiode", "mdrjump"),
    "DE_D4C1_MDR_SACH": ("radiode", "mdrsachsendresden"),
    "DE_D5F1_MDR_THUE": ("radiode", "mdrthueringensuhl"),
    # Radio NORA (D3EA) is now RADIO BOB! Schleswig-Holstein: use the firmware's RADIO BOB! logo
    "DE_D3EA_NORA": ("stock", "D46A"),
    # Listed in the firmware without a logo file
    "DE_DB04_SWR4_FR": ("radiode", "swr4bw"),   # 13 SWR4 regional codes
    "RS_7BBC_BBCWorld": ("radiode", "bbcworldservice"),  # D02E
}

# ---------------------------------------------------------------------------
# 2. New DAB+ service IDs
# ---------------------------------------------------------------------------
# Network logos shared by regional variants that are not in the firmware list.
BRAND_SOURCES: dict[str, tuple[str, str]] = {
    "BRAND_NDR1_WELLE_NORD": ("radiode", "ndr1wellenordkiel"),
    "BRAND_MDR_SACHSEN_ANHALT": ("radiode", "mdrsachsenanhaltmagdeburg"),
    "BRAND_MDR_SCHLAGERWELT": ("radiode", "mdrschlagerweltsachsen"),
    "BRAND_HITRADIO_RTL": ("radiode", "hitradiortlsachsen"),
    "BRAND_OSTSEEWELLE": ("radiode", "ostseewelleost"),
    "BRAND_RADIO_GALAXY": ("wiki", "Radio Galaxy"),
    "BRAND_ANTENNE_BRANDENBURG": ("radiode", "antennebrandenburg"),
    "BRAND_RADIOEINS": ("radiode", "rbbradioeins"),
    "BRAND_CHARIVARI_REGENSBURG": ("radiode", "charivariregensburg"),
    "BRAND_OLDIE_ANTENNE": ("radiode", "oldieantenne"),
    "BRAND_THE_WOLF": ("radiode", "thewolfnational"),
    "BRAND_SACHSEN_EINS": ("radiode", "sachseneinsleipzig"),
    "BRAND_ANTENNE_SACHSEN": ("radiode", "antennesachsenlivestream"),
    "BRAND_HITRADIO_RT1": ("radiode", "hitradiort1"),
}

# Regional variants of a network share its logo: normalised-label prefix -> raw logo key.
# Keys: DE_* = updated firmware logo, STOCK_<PI> = copy of a kept firmware logo,
# BRAND_* = BRAND_SOURCES.
REUSE_PREFIXES: list[tuple[str, str]] = [
    ("bayern 1", "DE_D311_BAYERN_1"),
    ("ndr 1 mv", "DE_D371_NDR_1_MV"),
    ("ndr 1 nds", "DE_D381_NDR1_NDS"),
    ("ndr1 nds", "DE_D381_NDR1_NDS"),
    ("ndr 1 sh", "BRAND_NDR1_WELLE_NORD"),
    ("ndr 2", "DE_D382_NDR_2"),
    ("ndr info", "DE_D384_NDR_INFO"),
    ("wdr 2", "STOCK_D392"),
    ("wdr 4", "STOCK_D394"),
    ("hr1", "DE_D361_HR1"),
    ("hr3", "DE_D363_HR3"),
    ("hr4", "DE_D364_HR4"),
    ("ffh", "STOCK_D368"),
    ("dasding", "DE_D3A5_DASDING"),
    ("mdr sachsen", "DE_D4C1_MDR_SACH"),
    ("mdrsachsen", "DE_D4C1_MDR_SACH"),
    ("mdr thur", "DE_D5F1_MDR_THUE"),
    ("mdr s anhalt", "BRAND_MDR_SACHSEN_ANHALT"),
    ("mdr schlagerw", "BRAND_MDR_SCHLAGERWELT"),
    ("swr4", "DE_DB04_SWR4_FR"),
    ("radio saw", "STOCK_D3D9"),
    ("landeswelle", "STOCK_D3F9"),
    ("antennethu", "STOCK_D3F8"),
    ("radio 21", "STOCK_D38A"),
    ("bigfm", "STOCK_D3A9"),
    ("br24", "DE_D315_B5_AKT"),
    ("br24live", "DE_D315_B5_AKT"),
    ("hitradio rtl", "BRAND_HITRADIO_RTL"),
    ("ostseewelle", "BRAND_OSTSEEWELLE"),
    ("galaxy", "BRAND_RADIO_GALAXY"),
    ("radio galaxy", "BRAND_RADIO_GALAXY"),
    ("galaxyingolstadt", "BRAND_RADIO_GALAXY"),
    ("ab galaxy", "BRAND_RADIO_GALAXY"),
    # rbb regional windows: Potsdam, Cottbus, Frankfurt (Oder), Prenzlau, Perleberg
    ("antenne p", "BRAND_ANTENNE_BRANDENBURG"),
    ("antenne cb", "BRAND_ANTENNE_BRANDENBURG"),
    ("antenne ffo", "BRAND_ANTENNE_BRANDENBURG"),
    ("antenne pzl", "BRAND_ANTENNE_BRANDENBURG"),
    ("antenne pbg", "BRAND_ANTENNE_BRANDENBURG"),
    ("radio1", "BRAND_RADIOEINS"),
    # Radio Charivari Regensburg relays: Cham, Regensburg, Neumarkt, Schwandorf, Kelheim
    ("charivari cha", "BRAND_CHARIVARI_REGENSBURG"),
    ("charivari r", "BRAND_CHARIVARI_REGENSBURG"),
    ("charivari nm", "BRAND_CHARIVARI_REGENSBURG"),
    ("charivari sad", "BRAND_CHARIVARI_REGENSBURG"),
    ("charivari keh", "BRAND_CHARIVARI_REGENSBURG"),
    ("oldie antenne", "BRAND_OLDIE_ANTENNE"),
    ("8090er oldie", "BRAND_OLDIE_ANTENNE"),
    ("the wolf", "BRAND_THE_WOLF"),
    ("sachsen eins", "BRAND_SACHSEN_EINS"),
    ("ant sachsen", "BRAND_ANTENNE_SACHSEN"),
    ("rt1 augsburg", "BRAND_HITRADIO_RT1"),
    ("rt1 nd sob", "BRAND_HITRADIO_RT1"),
    ("rt1 nordschwaben", "BRAND_HITRADIO_RT1"),
    ("rt1 memmingen", "BRAND_HITRADIO_RT1"),
    ("radio bob", "STOCK_D46A"),
]

# Normalised DAB label -> logo source, for labels the search gets wrong
# (sub-channel, photo instead of logo, other station with a similar name).
# None = no logo on purpose: showing a wrong logo would be worse than none.
LABEL_OVERRIDES: dict[str, tuple[str, str] | None] = {
    "98 8 kiss fm": ("radiode", "kissfmberlin"),
    "kiss fm": ("radiode", "kissfmberlin"),
    "jam fm": ("wiki", "Jam FM"),
    "nostalgie": ("radiode", "nostalgiede"),
    "90s90s": ("wiki", "90s90s"),
    "die neue 107 7": ("radiode", "dieneue1077"),
    "radio lippe": ("wiki", "Radio Lippe"),
    "dresden": ("radiode", "radiodresden"),
    "gong nuernberg": ("radiode", "gong971"),
    "gong wuerzburg": ("radiode", "1069radiogong"),
    "radio teddy": ("wiki", "Radio Teddy"),
    "radio paloma": ("radiode", "radiopaloma"),
    "antenne kh": ("radiode", "antennebkn"),
    "radio bielefeld": ("wiki", "Radio Bielefeld"),
    "cityradio sb": ("radiode", "cityradiosaarbruecken"),
    "radio wuppertal": ("radiode", "radiowuppertal"),
    "antenne d": ("radiode", "antenneduesseldorf"),
    "bb radio": ("radiode", "bbradio"),
    "r sh": ("wiki", "R.SH"),
    "delta radio": ("wiki", "Delta Radio"),
    "radio bonn": ("wiki", "Radio Bonn/Rhein-Sieg"),
    "105 5 spreeradio": ("wiki", "105’5 Spreeradio"),
    "unser radio": ("radiode", "unserradio"),
    "welle nr": ("radiode", "welleniederrhein"),
    "news 89 4": ("radiode", "news894"),
    "freies radio nms": ("wiki", "Freies Radio Neumünster"),
    "fsk hamburg": ("radiode", "fsk"),
    "stadtradio goe": ("radiode", "stadtradiogoettingen"),  # search finds Stadtradio Sangerhausen
    "antenne nr": ("radiode", "antennenr"),                 # Antenne Niederrhein, not ANTENNE NRW
    "rad weser tv hb": ("radiode", "wesertv"),
    "rad weser tv bhv": ("radiode", "wesertv"),
    "vogtland": ("radiode", "vogtlandradio"),
    "radio wsw": ("radiode", "radiowsw"),
    "antenne1nckrburg": ("radiode", "radioneckarburg"),
    "antenne1": ("radiode", "antenne1"),
    "radio aktiv hm": ("radiode", "radioaktivde"),
    "radio k w": ("radiode", "radiokw"),
    "radio mk": ("wiki", "Radio MK"),
    "radio rur": ("radiode", "radiorur"),
    "radio rsg": ("radiode", "radiorsg"),
    "radio rst": ("radiode", "radiorst"),
    "radio hochstift": ("wiki", "Radio Hochstift"),
    "radio westfalica": ("wiki", "Radio Westfalica"),
    "radio waf": ("wiki", "Radio WAF"),
    "radio 90 1 mg": ("radiode", "radio901"),
    "brf 91 4": None,             # Berliner Rundfunk 91.4: radio.de image is a photo, no Wikipedia logo
    "sr unserding": ("radiode", "dasdingvomsr"),  # SR's youth station is now DASDING vom SR
    "kulmbach p burg": ("radiode", "radioplassenburg"),
    "radio isw": ("radiode", "radioisw"),
    "ant thu classics": ("radiode", "antennethueringenclassics"),
    "br schlager": ("wiki", "BR Schlager"),
    "mephisto 97 6": ("wiki", "Mephisto 97.6"),
    # No reliable logo found
    "star fm max rock": None,     # radio.de only has STAR FM sub-channels
    "power radio": None,
    "mega 80 s": None,
    "smart radio": None,
    "lubeck fm": None,            # not the same station as Radio Lübeck
    "freies radio z": None,
    "alex radio": None,
    "rock fm": None,
    "charivari wue": None,        # Radio Charivari Würzburg, not on radio.de
    "charivari ro": None,         # Radio Charivari Rosenheim, not on radio.de
    "energy": ("radiode", "energymuenchen"),  # national ENERGY: radio.de only has city versions; city bar cropped off (RAW_CROPS)
    "radiorusselsheim": None,     # radio.de image is a photo, not the logo
    "eins": None,                 # radio.de match is a street-sign photo
}


WIKI_LOCK = threading.Lock()  # Wikimedia rate-limits parallel clients: one request at a time


def http_get(url: str, headers: dict[str, str], timeout: int = 15) -> bytes:
    wiki = "wikimedia.org" in url or "wikipedia.org" in url
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers=headers)
            if wiki:
                with WIKI_LOCK:
                    time.sleep(0.3)
                    with urllib.request.urlopen(req, timeout=timeout) as r:
                        return r.read()
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 5:
                raise
            retry_after = e.headers.get("Retry-After", "")
            time.sleep(min(60, int(retry_after)) if retry_after.isdigit() else 2 ** (attempt + 1))
    raise RuntimeError("unreachable")


def norm(s: str) -> str:
    s = html.unescape(s).replace("\xa0", " ").replace("ß", "ss").lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def core(s: str) -> str:
    return " ".join(w for w in norm(s).split() if w not in {"radio", "dab", "das", "plus"})


# --------------------------------------------------------------------------- sources
def download_sources(refresh: bool) -> None:
    WOHNORT_DIR.mkdir(parents=True, exist_ok=True)
    for page in WOHNORT_PAGES:
        path = WOHNORT_DIR / f"{page}.html"
        if refresh or not path.exists():
            path.write_bytes(http_get(f"https://www.wohnort.org/dab/{page}.html?PageSpeed=off", BROWSER_HEADERS))
            time.sleep(0.5)
    if refresh or not RB_JSON.exists():
        url = "https://de1.api.radio-browser.info/json/stations/bycountrycodeexact/DE?hidebroken=true&limit=100000"
        RB_JSON.write_bytes(http_get(url, API_HEADERS, timeout=60))


def parse_wohnort() -> dict[str, collections.Counter]:
    """service id -> Counter(label -> number of ensembles carrying it)."""
    out: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for page in WOHNORT_PAGES:
        raw = (WOHNORT_DIR / f"{page}.html").read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
        for tr in re.findall(r"<tr>(.*?)(?=<tr>|</table>)", text, flags=re.S | re.I):
            if "kbit" not in tr:
                continue
            cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S | re.I)
            if len(cells) < 3:
                continue
            label = html.unescape(re.sub(r"<[^>]+>", "", cells[0])).replace("\xa0", " ").strip()
            sid = re.sub(r"<[^>]+>", "", cells[1]).strip().upper()
            if label and re.fullmatch(r"[0-9A-F]{4}", sid):
                out[sid][re.sub(r"\s+", " ", label)] += 1
    return out


def radiode_search(query: str) -> list[dict]:
    url = f"{RADIODE_API}/search?query={urllib.parse.quote(query)}&count=30"
    try:
        data = json.loads(http_get(url, BROWSER_HEADERS))
    except Exception:
        return []
    # laut.fm user webradios share names with real stations: never use them
    return [
        p for p in data.get("playables", [])
        if p.get("country") == "Germany" and not p.get("id", "").startswith("lautfm-")
    ]


def radiode_station(station_id: str) -> dict | None:
    try:
        data = json.loads(http_get(f"{RADIODE_API}/details?stationIds={station_id}", BROWSER_HEADERS))
    except Exception:
        return None
    return data[0] if data else None


def radiode_logo(p: dict) -> str | None:
    for k in ("logo630x630", "logo300x300"):
        if p.get(k):
            return p[k]
    return None


def name_match(query: str, cand: str) -> int:
    """0 = no match, higher = better."""
    q, c = norm(query), norm(cand)
    if not q or not c:
        return 0
    if q == c:
        return 5
    qc, cc = core(query), core(cand)
    if len(qc) >= 3 and qc == cc:
        return 4
    if q.replace(" ", "") == c.replace(" ", ""):
        return 4
    if len(q) >= 5 and c.startswith(q + " "):
        return 3
    if len(qc) >= 4 and cc.startswith(qc + " "):
        return 3
    if len(c) >= 5 and q.startswith(c + " "):
        return 2
    if difflib.SequenceMatcher(None, q.replace(" ", ""), c.replace(" ", "")).ratio() >= 0.88:
        return 1
    return 0


def best_radiode(label: str) -> dict | None:
    best = None
    for p in radiode_search(label):
        score = name_match(label, p["name"])
        if score and (best is None or score > best[0]):
            best = (score, p)
    return best[1] if best else None


def best_radiode_trimmed(label: str) -> dict | None:
    """Search the label, then drop trailing words (DAB labels often end in a region tag)."""
    words = label.split()
    for n in range(len(words), 0, -1):
        query = " ".join(words[:n])
        if len(core(query)) < 4:
            break
        p = best_radiode(query)
        if p and radiode_logo(p) and (n == len(words) or name_match(query, p["name"]) >= 3):
            return p
    return None


class RadioBrowser:
    def __init__(self) -> None:
        stations = json.loads(RB_JSON.read_text(encoding="utf-8"))
        self.stations = [s for s in stations if s.get("favicon") and "ui-avatars.com" not in s["favicon"]]

    def favicon(self, label: str) -> str | None:
        best = None
        for s in self.stations:
            score = name_match(label, s["name"])
            if score >= 3 and (best is None or (score, s["clickcount"]) > best[0]):
                best = ((score, s["clickcount"]), s["favicon"])
        return best[1] if best else None


def download_image(url: str, min_px: int = 96) -> tuple[bytes, str, int, int] | None:
    try:
        hdrs = API_HEADERS if "wikimedia.org" in url or "wikipedia.org" in url else BROWSER_HEADERS
        raw = http_get(url, hdrs)
        im = Image.open(io.BytesIO(raw))
        im.load()
    except Exception:
        return None
    if min(im.width, im.height) < min_px:
        return None
    ext = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp", "GIF": ".gif", "ICO": ".ico"}.get(im.format or "", ".png")
    return raw, ext, im.width, im.height


def wiki_image(title: str) -> str | None:
    url = (
        "https://de.wikipedia.org/w/api.php?action=query&format=json&prop=pageimages"
        "&pithumbsize=640&pilicense=any&redirects=1&titles=" + urllib.parse.quote(title)
    )
    try:
        pages = json.loads(http_get(url, API_HEADERS))["query"]["pages"]
    except Exception:
        return None
    for p in pages.values():
        if p.get("thumbnail", {}).get("source"):
            return p["thumbnail"]["source"]
    return None


# Raw logos cut to a part of the downloaded image: raw key -> (left, top, right, bottom),
# in pixels of the downloaded image.
RAW_CROPS: dict[str, tuple[int, int, int, int]] = {
    # National ENERGY (5C): the ENERGY Muenchen logo above its "MUENCHEN / HIT MUSIC ONLY" bar.
    "DAB_1A45": (0, 0, 300, 214),
}


def save_raw(key: str, url: str) -> dict | None:
    info = _save_raw(key, url)
    if info and key in RAW_CROPS:
        path = next(RAW_DIR.glob(f"{key}.*"))
        im = Image.open(path)
        im.load()
        im = im.crop(RAW_CROPS[key])
        path.unlink()
        im.save(RAW_DIR / f"{key}.png")
        info = {**info, "crop": list(RAW_CROPS[key]), "size": list(im.size)}
    return info


def _save_raw(key: str, url: str) -> dict | None:
    if url.startswith("stock:"):
        pi = url[len("stock:"):]
        for old in RAW_DIR.glob(f"{key}.*"):
            old.unlink()
        shutil.copyfile(COUNTRY.stock_dir / f"{pi}.png", RAW_DIR / f"{key}.png")
        return {"url": f"firmware {COUNTRY.iso3}/{pi}.png", "size": [256, 256]}
    got = download_image(url)
    if not got:
        return None
    raw, ext, w, h = got
    for old in RAW_DIR.glob(f"{key}.*"):
        old.unlink()
    (RAW_DIR / f"{key}{ext}").write_bytes(raw)
    return {"url": url, "size": [w, h]}


def resolve_source(spec: tuple[str, str]) -> str | None:
    kind, value = spec
    if kind == "radiode":
        p = radiode_station(value)
        return radiode_logo(p) if p else None
    if kind == "wiki":
        return wiki_image(value)
    if kind == "url":
        return value
    if kind == "stock":
        return f"stock:{value}"
    raise ValueError(spec)


def stock_copy(pi: str) -> str:
    """Copy a firmware logo into RAW_DIR so regional variants can reuse it."""
    key = f"STOCK_{pi}"
    if not list(RAW_DIR.glob(f"{key}.*")):
        shutil.copyfile(COUNTRY.stock_dir / f"{pi}.png", RAW_DIR / f"{key}.png")
    return key


def raw_exists(key: str) -> bool:
    if key.startswith("STOCK_"):
        stock_copy(key[len("STOCK_"):])
        return True
    return bool(list(RAW_DIR.glob(f"{key}.*")))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="re-download wohnort.org pages and Radio Browser list")
    args = parser.parse_args()

    # Start from an empty raw folder so it only holds logos the manifest uses.
    if RAW_DIR.exists():
        shutil.rmtree(RAW_DIR)
    RAW_DIR.mkdir(parents=True)
    download_sources(args.refresh)
    report: dict[str, dict] = {"stock": {}, "extra": {}}

    # 1. Firmware list ---------------------------------------------------------
    rows = stock_rows(COUNTRY)
    stock_pis = {pi for pi, _ in rows}
    for key, spec in sorted({**STOCK_SOURCES, **BRAND_SOURCES}.items()):
        url = resolve_source(spec)
        info = save_raw(key, url) if url else None
        report["stock"][key] = {"spec": list(spec), **(info or {"status": "missing"})}
        print(f"{'OK  ' if info else 'MISS'} {key:28s} {spec[0]}:{spec[1]}")

    # 2. New DAB+ service IDs -------------------------------------------------
    services = parse_wohnort()
    targets: dict[str, tuple[str, int, list[str]]] = {}
    for sid, labels in sorted(services.items()):
        if sid[0] not in "D1" or sid in stock_pis:
            continue
        ranked = [lab for lab, _ in labels.most_common() if not EXCLUDE_NAME.search(lab)]
        if not ranked:
            continue
        targets[sid] = (ranked[0], sum(labels.values()), ranked)
    print(f"\nNew German DAB+ service IDs on wohnort.org: {len(targets)}")

    manifest: dict[str, dict] = {}
    by_label: dict[str, str] = {}  # normalised label -> raw key already fetched
    to_fetch: list[tuple[str, str, list[str]]] = []
    for sid, (label, muxes, labels) in targets.items():
        entry = {"name": label, "muxes": muxes}
        if len(labels) > 1 and len({core(x) for x in labels}) > 1:
            entry["other_names"] = labels[1:]
        n = norm(label)
        reuse = next((key for prefix, key in REUSE_PREFIXES if n == prefix or n.startswith(prefix + " ")), None)
        if reuse and raw_exists(reuse):
            manifest[sid] = {**entry, "raw_key": reuse, "source": "reuse_prefix"}
            continue
        manifest[sid] = entry
        to_fetch.append((sid, label, labels))

    rb = RadioBrowser()

    def find(item: tuple[str, str, list[str]]) -> tuple[str, str | None, str | None, str | None]:
        sid, label, labels = item
        n = norm(label)
        if n in LABEL_OVERRIDES:
            spec = LABEL_OVERRIDES[n]
            if spec is None:
                return sid, "skipped", None, None
            return sid, f"override_{spec[0]}", resolve_source(spec), f"{spec[0]}:{spec[1]}"
        for lab in labels[:2]:
            p = best_radiode_trimmed(lab)
            if p:
                return sid, "radiode", radiode_logo(p), p["name"]
        for lab in labels[:2]:
            fav = rb.favicon(lab)
            if fav:
                return sid, "radiobrowser", fav, lab
        return sid, None, None, None

    # Fetch once per distinct label; other service IDs with the same label reuse it.
    first_of_label: dict[str, tuple[str, str, list[str]]] = {}
    for item in to_fetch:
        first_of_label.setdefault(norm(item[1]), item)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        found = list(pool.map(find, first_of_label.values()))

    for sid, source, url, matched in found:
        info = save_raw(f"DAB_{sid}", url) if url else None
        label = manifest[sid]["name"]
        if info:
            by_label[norm(label)] = f"DAB_{sid}"
            manifest[sid].update(raw_key=f"DAB_{sid}", source=source, matched=matched, **info)
            print(f"OK    {sid} {label:24s} -> {matched} ({source})")
        elif source == "skipped":
            manifest[sid]["skipped"] = True
            print(f"SKIP  {sid} {label}")
        else:
            print(f"MISS  {sid} {label}")
    skipped_labels = {norm(manifest[sid]["name"]) for sid, source, _, _ in found if source == "skipped"}
    for sid, label, _ in to_fetch:
        if "raw_key" not in manifest[sid] and norm(label) in by_label:
            manifest[sid].update(raw_key=by_label[norm(label)], source="reuse_name")
        elif norm(label) in skipped_labels:
            manifest[sid]["skipped"] = True

    missing = {sid: e for sid, e in manifest.items() if "raw_key" not in e}
    manifest = {sid: e for sid, e in sorted(manifest.items()) if "raw_key" in e}
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["extra"] = {"added": len(manifest), "missing": missing}
    REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    skipped = sum(1 for e in missing.values() if e.get("skipped"))
    print(
        f"\nAdded {len(manifest)}/{len(targets)} new German service IDs to {MANIFEST.name}; "
        f"{len(missing)} without logo ({skipped} skipped on purpose)."
    )


if __name__ == "__main__":
    main()
