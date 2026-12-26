#!/usr/bin/env python3
"""
Extrait les SId français manquants depuis scratch/wohnort_fr.html (DAB+ France),
réutilise les logos existants pour les déclinaisons DAB+ de réseaux connus,
et récupère les logos officiels depuis Radio Browser, Wikipedia FR et les sites officiels.
"""
import concurrent.futures
import csv
import html
import io
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
import openpyxl
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = REPO_ROOT / "new_radio_icons/PI_Code_List.csv"
WOHNORT_HTML = REPO_ROOT / "scratch/wohnort_fr.html"
ARCOM_XLSX = REPO_ROOT / "scratch/arcom_rds.xlsx"
RB_JSON = REPO_ROOT / "scratch/rb_fr.json"
RAW_DIR = REPO_ROOT / "new_radio_icons/sources_raw"
EXTRA_MANIFEST = REPO_ROOT / "new_radio_icons/extra_dab_sids.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}
WIKI_HEADERS = {"User-Agent": "NAC-Radio-Logos/1.0 (https://github.com/local)"}

# SIds DAB+ qui partagent un logo déjà présent dans sources_raw/
REUSE_EXISTING = {
    "F20C": "FR_F851_RCF",
    "F20D": "FR_F212_RFM",
    "F20E": "FR_F219_VIRGIN",
    "F2E2": "FR_F219_VIRGIN",
    "F24E": "FR_F218_NOSTALGI",
    "F2F6": "FR_F215_RTL2",
    "F2F7": "FR_F217_FUN",
    "F305": "FR_F205_BLEU",
    "F5FE": "FR_F560_VIBRA",
    "F57B": "FR_F552_FORUM",
    "FEE3": "FR_F7AD_PHARE_FM",
    "F6FD": "FR_F692_100_100",
    "F6FF": "FR_F692_100_100",
    "F7F6": "FR_F748_CHAMP_FM",
    "F7F7": "FR_F73B_MAGNUM",
    "F64F": "FR_F6D7_MTAILLOU",
    "F6FE": "FR_F645_RTS",
    "F4F4": "FR_F22C_RADIO_FG",
    "F456": "FR_F865_SCOOP",
    "F4E0": "FR_F431_ALPES1",
    "F83E": "FR_F225_MFMRADIO",
    "FAF3": "FR_FB38_TENDANCE",
    "FAFD": "FR_F8AA_OXYGENE",
    "FBFC": "FR_FB89_SWEET_FM",
    "FCFD": "FR_FC34_F_PLUS",
    "FED9": "FR_FE35_EVASION",
    "FEEE": "FR_F222_107_7_FM",
    "FEFB": "FR_F851_RCF",
    "F738": "FR_F73B_MAGNUM",
    "F8FC": "DAB_F882",
    "F8FD": "DAB_F882",
    "FD5B": "DAB_FBFD",
    "FDB8": "DAB_FBFD",
}

# Déclinaisons régionales/locales de réseaux nationaux ou régionaux connus
REUSE_PREFIXES: list[tuple[str, str]] = [
    ("france bleu", "FR_F205_BLEU"),
    ("ici ", "FR_F205_BLEU"),
    ("france inter", "FR_F201_INTER"),
    ("france culture", "FR_F202_CULTURE"),
    ("france musique", "FR_F203_MUSIQUE"),
    ("france info", "FR_F206_INFO"),
    ("fip", "FR_F204_FIP"),
    ("le mouv", "FR_F208_LE_MOUV"),
    ("mouv'", "FR_F208_LE_MOUV"),
    ("nrj", "FR_F220_NRJ"),
    ("cherie", "FR_F224_CHERIEFM"),
    ("nostalgie", "FR_F218_NOSTALGI"),
    ("fun radio", "FR_F217_FUN"),
    ("rtl2", "FR_F215_RTL2"),
    ("rtl 2", "FR_F215_RTL2"),
    ("rfm", "FR_F212_RFM"),
    ("europe 2", "FR_F219_VIRGIN"),
    ("virgin radio", "DAB_F835"),
    ("europe 1", "FR_F213_EUROPE1"),
    ("skyrock", "FR_F214_SKYROCK"),
    ("rire et chansons", "FR_F226_RIRE"),
    ("rire & chansons", "FR_F226_RIRE"),
    ("m radio", "FR_F225_MFMRADIO"),
    ("mfm", "FR_F225_MFMRADIO"),
    ("radio classique", "FR_F221_CLASSIQ"),
    ("sud radio", "FR_F650_SUDRADIO"),
    ("rcf ", "FR_F851_RCF"),
    ("phare fm", "FR_F7AD_PHARE_FM"),
    ("radio fg", "FR_F22C_RADIO_FG"),
    ("100%", "FR_F692_100_100"),
    ("107.7", "FR_F222_107_7_FM"),
    ("autoroute info", "FR_F222_107_7_FM"),
    ("vinci autoroutes", "FR_F222_107_7_FM"),
    ("sanef 107", "FR_F222_107_7_FM"),
    ("radio trafic", "FR_F222_107_7_FM"),
    ("vibration", "FR_F560_VIBRA"),
    ("forum", "FR_F552_FORUM"),
    ("alouette", "FR_FA61_ALOUETTE"),
    ("hit west", "FR_FA31_HIT_WEST"),
    ("top music", "FR_F734_TOPMUSIC"),
    ("totem", "FR_F631_TOTEM"),
    ("evasion", "FR_FE35_EVASION"),
    ("tendance ouest", "FR_FB38_TENDANCE"),
    ("sweet fm", "FR_FB89_SWEET_FM"),
    ("oxygene", "FR_F8AA_OXYGENE"),
    ("champagne fm", "FR_F748_CHAMP_FM"),
    ("magnum", "FR_F73B_MAGNUM"),
    ("radio scoop", "FR_F865_SCOOP"),
    ("alpes 1", "FR_F431_ALPES1"),
    ("rts", "FR_F645_RTS"),
    ("frequence plus", "FR_FC34_F_PLUS"),
    ("radio star", "FR_F440_STAR"),
    ("radio espace", "DAB_F842"),
    ("radio isa", "DAB_F882"),
    ("forever", "DAB_FBFD"),
    ("radio orient", "FR_F22B_ORIENT"),
    ("jazz radio", "FR_F22F_JAZZ"),
    ("beur fm", "FR_F229_BEUR_FM"),
    ("radio nova", "FR_F22A_NOVA"),
    ("oui fm", "FR_F21D_OUIFM"),
    ("montagne fm", "FR_F845_MONTAGNE"),
    ("ods radio", "FR_F838_ODS"),
    ("radio mont-blanc", "DAB_F847"),
    ("radio mont blanc", "DAB_F847"),
    ("radio bonheur", "DAB_FEEB"),
    ("voltage", "DAB_FE45"),
    ("latina", "DAB_F21C"),
    ("chante france", "DAB_FE43"),
    ("generations", "DAB_FE50"),
    ("tropiques fm", "DAB_FE34"),
    ("france maghreb", "DAB_F22D"),
    ("africa radio", "DAB_FE93"),
    ("trace fm", "DAB_FEFA"),
    ("radio courtoisie", "DAB_F228"),
    ("radio maria", "DAB_F9F4"),
    ("radio pitchoun", "DAB_F8FE"),
    ("crooner", "DAB_FEE8"),
    ("airzen", "DAB_F2FE"),
]


def match_reuse_prefix(names: list[str]) -> str | None:
    # Ne tester que le nom principal (DAB) : les alias ARCOM/FM peuvent appartenir
    # à une autre station qui partage le même code et provoqueraient un mauvais logo.
    for n in names[:1]:
        low = unicodedata.normalize("NFKD", html.unescape(n).replace("\xa0", " ").lower())
        low = low.encode("ascii", "ignore").decode("ascii").strip()
        for prefix, raw_key in REUSE_PREFIXES:
            if low == prefix.strip() or low.startswith(prefix):
                if list(RAW_DIR.glob(f"{raw_key}.*")):
                    return raw_key
    return None

SITE_OVERRIDES = {
    "F22D": "https://mytuner.mobi/fr/radio/france-maghreb-2-329/",
    "FEEB": "https://www.radio.fr/s/radiobonheur",
    "FD34": "https://mytuner.mobi/fr/radio/bordeaux-wit-fm-396/",
    "F882": "http://www.radioisa.com/",
    "F932": "https://mytuner.mobi/fr/radio/dunkerque-radio-6-dunkerque-7nFw5r8P4n/",
    "FAF9": "http://www.bretagne5.fr/",
    "F8FE": "https://tvradiopitchoun.fr/",
    "F835": "https://www.virginradio.fr/",
    "F4F7": "https://www.lefigaro.fr/radio",
    "F880": "https://st8.hotradio.fr/",
    "F436": "https://www.maritima.fr/",
    "F8A4": "https://www.radio.fr/s/capsao",
    "FA88": "https://www.radio.fr/s/oceanefm",
    "FA59": "https://www.rmn.bzh/",
    "F732": "https://www.dkl.fr/",
    "FBFD": "https://www.radio.fr/s/foreverlaradio",
    "FA89": "http://www.lesonunique.com/",
    "FED0": "https://www.radio.fr/s/antinearadio",
    "F4F5": "https://www.radio.fr/s/sogoodradio",
    "FA44": "https://www.radio.fr/s/jetfm",
    "FC96": "https://www.radio.fr/s/pleincoeur",
    "FECF": "https://www.radio.fr/s/lesinrocks",
    "FEE2": "https://www.radio.fr/s/radiopaname",
    "FD44": "https://www.radio.fr/s/arl",
}

# Noms Wikipédia FR connus pour les nouvelles stations nationales/majeures
WIKI_OVERRIDES = {
    "F20F": "KTO Radio",
    "F21A": "Radio Néo",
    "F21B": "Ado FM",
    "F21C": "Latina (radio)",
    "F228": "Radio Courtoisie",
    "F22D": "France Maghreb 2",
    "F2FD": "BFM Radio",
    "F2FE": "AirZen Radio",
    "F9F5": "Melody (chaîne de télévision)",
    "FE43": "Chante France",
    "FE50": "Générations",
    "F8FE": "Radio Pitchoun",
    "FEE8": "Crooner Radio",
    "FE93": "Africa Radio",
    "FEEB": "Radio Bonheur",
    "FAB6": "Euradio",
    "F9F4": "Radio Maria",
    "FE10": "Radio France internationale",
    "FD34": "Wit FM",
    "F438": "Kiss FM (France)",
    "F447": "Mistral FM",
    "F4F7": "Figaro Radio",
    "FE34": "Tropiques FM",
    "F932": "Radio 6 (France)",
    "FA58": "RCA (radio)",
    "FA88": "Océane FM",
    "F887": "Tonic Radio",
    "F842": "Radio Espace",
    "F8A4": "CapSao",
    "F9EF": "Delta FM",
    "F436": "Maritima",
    "FE45": "Voltage (radio)",
    "FEF0": "Radio Monaco",
    "FEF1": "Radio J",
    "FE5E": "Radio libertaire",
    "F847": "Radio Mont-Blanc",
    "F883": "Lyon Première",
    "F743": "Direct FM",
    "F8B3": "Activ Radio",
    "FD5F": "Enjoy 33",
    "FEFA": "Trace FM",
    "FEFC": "Monte Carlo Doualiya",
    "FEF6": "Radio de la communauté juive",
}


def norm_name(s: str) -> str:
    s = html.unescape(s).replace("\xa0", " ").lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = s.replace(".", " ")
    s = re.sub(r"\bdab\+?\b|\bfm\b|\bradio\b|\blaradiodusud\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def scrape_radio_fr_logo(page_url: str) -> str | None:
    try:
        page_html = http_get(page_url, timeout=8).decode("utf-8", errors="ignore")
    except Exception:
        return None
    for m in re.findall(
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        page_html,
        flags=re.IGNORECASE,
    ):
        if "radio.fr/300/" in m and "station_avatar" not in m:
            return m
    return None


def scrape_site_images(page_url: str) -> list[str]:
    if "radio.fr/s/" in page_url:
        logo = scrape_radio_fr_logo(page_url)
        return [logo] if logo else []
    out: list[str] = []
    try:
        page_html = http_get(page_url, timeout=10).decode("utf-8", errors="ignore")
    except Exception:
        return out
    # Les Indes Radios S3 high-res transparent PNG logos (e.g. Lovely, France Maghreb 2, VFM)
    for m in re.findall(
        r'https://bocir-medias-prod\.s3\.fr-par\.scw\.cloud/radios/[^"\'\s<>]+/images/logo\.(?:png|jpg|jpeg|webp)',
        page_html,
        flags=re.IGNORECASE,
    ):
        out.append(m)
    for pat in [
        r'<link[^>]+rel=["\'][^"\']*apple-touch-icon[^"\']*["\'][^>]+href=["\']([^"\']+)["\']',
        r'<link[^>]+rel=["\'][^"\']*\bicon\b[^"\']*["\'][^>]+href=["\']([^"\']+\.(?:png|webp|jpg|jpeg)[^"\']*)["\']',
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
    ]:
        for m in re.findall(pat, page_html, flags=re.IGNORECASE):
            out.append(urllib.parse.urljoin(page_url, m))
    return out


def http_get(url: str, timeout: int = 10, headers: dict[str, str] | None = None) -> bytes:
    req = urllib.request.Request(url, headers=headers or HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def try_image(url: str) -> tuple[bytes, int, int] | None:
    if not url or "ui-avatars.com" in url:
        return None
    if "static.wixstatic.com/media/" in url and "/v1/fill/" in url:
        url = url.split("/v1/fill/")[0]
    try:
        hdrs = WIKI_HEADERS if "wikimedia.org" in url else HEADERS
        raw = http_get(url, timeout=10, headers=hdrs)
        im = Image.open(io.BytesIO(raw))
        im.load()
        if min(im.width, im.height) < 48:
            return None
        return raw, im.width, im.height
    except Exception:
        return None


def fetch_wiki_batch(titles_map: dict[str, str]) -> dict[str, str]:
    out = {}
    keys = list(titles_map.keys())
    for i in range(0, len(keys), 20):
        batch = keys[i : i + 20]
        titles = "|".join(titles_map[k] for k in batch)
        url = (
            "https://fr.wikipedia.org/w/api.php?action=query&format=json"
            "&prop=pageimages&pithumbsize=512&pilicense=any&redirects=1&titles="
            + urllib.parse.quote(titles)
        )
        try:
            data = json.loads(http_get(url, timeout=15, headers=WIKI_HEADERS).decode("utf-8"))
        except Exception:
            continue
        norm = {n["from"]: n["to"] for n in data.get("query", {}).get("normalized", [])}
        redir = {r_["from"]: r_["to"] for r_ in data.get("query", {}).get("redirects", [])}
        pages = {p.get("title", ""): p for p in data.get("query", {}).get("pages", {}).values()}
        for k in batch:
            t = titles_map[k]
            t = redir.get(norm.get(t, t), norm.get(t, t))
            thumb = pages.get(t, {}).get("thumbnail", {}).get("source")
            if thumb:
                out[k] = thumb
    return out


def main() -> None:
    h = WOHNORT_HTML.read_text(encoding="utf-8", errors="ignore")
    pattern = re.compile(
        r'<tr><td[^>]*><tt><font[^>]*>([^<]+)</font></tt></td><td[^>]*><tt><font[^>]*>([0-9A-Fa-f]{4})</font></tt></td>'
    )
    dab_entries = pattern.findall(h)

    existing_pis = set()
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[1] == "FR":
                existing_pis.add(row[2].upper())

    from collections import Counter
    sid_names = Counter()
    for name, sid in dab_entries:
        sid = sid.upper()
        if sid.startswith("F") and sid not in existing_pis:
            clean_name = html.unescape(name.replace("\xa0", " ").strip())
            sid_names[(sid, clean_name)] += 1

    by_sid: dict[str, tuple[str, int, list[str]]] = {}
    for (sid, name), cnt in sid_names.most_common():
        if sid not in by_sid:
            by_sid[sid] = (name, cnt, [name])

    # Fusionner avec la liste officielle ARCOM FM (Liste-des-codes-RDS-autorises)
    if ARCOM_XLSX.exists():
        wb = openpyxl.load_workbook(ARCOM_XLSX, read_only=True, data_only=True)
        ws = wb.active
        for row in list(ws.iter_rows(values_only=True))[1:]:
            if not row or not row[1]:
                continue
            svc = str(row[0] or "").strip()
            pi = str(row[1]).strip().upper()
            if re.fullmatch(r"F[0-9A-F]{3}", pi) and pi not in existing_pis:
                if pi not in by_sid:
                    by_sid[pi] = (svc, 1, [svc])
                elif svc and svc not in by_sid[pi][2]:
                    old_name, cnt, names = by_sid[pi]
                    # Garder le nom DAB principal en tête, puis l'alias ARCOM en secours
                    by_sid[pi] = (old_name, cnt, names + [svc])

    # Traiter TOUS les codes Fxxx manquants (DAB+ Wohnort + FM ARCOM)
    targets = {sid: info for sid, info in sorted(by_sid.items())}
    print(f"Targeted missing FR SId/PI codes (DAB+ + ARCOM FM): {len(targets)}")

    rb_stations = json.loads(RB_JSON.read_text(encoding="utf-8"))
    rb_index: list[tuple[str, str, str, dict]] = []
    for s in rb_stations:
        has_fav = bool(s.get("favicon") and "ui-avatars.com" not in s["favicon"])
        has_home = bool(s.get("homepage"))
        if has_fav or has_home:
            nc = norm_name(s["name"])
            rb_index.append((s["name"].lower().strip(), nc, nc.replace(" ", ""), s))

    wiki_urls = fetch_wiki_batch(WIKI_OVERRIDES)
    manifest: dict[str, dict] = {}
    to_fetch: list[tuple[str, str, int, list[str]]] = []

    for sid, (name, muxes, names) in targets.items():
        if sid in REUSE_EXISTING:
            manifest[sid] = {"name": name, "muxes": muxes, "raw_key": REUSE_EXISTING[sid], "source": "reuse_existing"}
            continue

        prefix_key = match_reuse_prefix(names)
        if prefix_key:
            manifest[sid] = {"name": name, "muxes": muxes, "raw_key": prefix_key, "source": "reuse_prefix"}
            continue

        raw_key = f"DAB_{sid}"
        existing_raw = list(RAW_DIR.glob(f"{raw_key}.*"))
        if existing_raw:
            manifest[sid] = {"name": name, "muxes": muxes, "raw_key": raw_key, "source": "cached"}
            continue

        to_fetch.append((sid, name, muxes, names))

    print(f"Pre-resolved (reuse/cached): {len(manifest)} | To fetch online: {len(to_fetch)}")

    def process_one(item: tuple[str, str, int, list[str]]) -> tuple[str, str, int, tuple[str, str, int, int] | None]:
        sid, name, muxes, names = item
        raw_key = f"DAB_{sid}"
        candidates: list[tuple[str, str]] = []
        if sid in wiki_urls:
            candidates.append(("wikipedia", wiki_urls[sid]))
        if sid in SITE_OVERRIDES:
            for u in scrape_site_images(SITE_OVERRIDES[sid]):
                candidates.append(("site_override", u))

        best_rb = None
        for cand_name in names:
            n_raw = cand_name.lower().strip()
            n_clean = norm_name(cand_name)
            n_compact = n_clean.replace(" ", "")
            for rb_low, rb_clean, rb_compact, s in rb_index:
                matched = (
                    rb_low == n_raw
                    or (n_clean and len(n_clean) >= 3 and (rb_clean == n_clean or rb_clean.startswith(n_clean + " ")))
                    or (n_compact and len(n_compact) >= 3 and rb_compact == n_compact)
                )
                if matched:
                    if best_rb is None or s["clickcount"] > best_rb["clickcount"]:
                        best_rb = s
        if best_rb:
            if best_rb.get("favicon") and "ui-avatars.com" not in best_rb["favicon"]:
                candidates.append(("radiobrowser", best_rb["favicon"]))
            if best_rb.get("homepage"):
                for u in scrape_site_images(best_rb["homepage"]):
                    candidates.append(("rb_homepage", u))

        # Fallback radio.fr/s/<slug> sur chacun des noms connus (Wohnort + ARCOM)
        seen_slugs: set[str] = set()
        for cand_name in names:
            n_compact = norm_name(cand_name).replace(" ", "")
            if len(n_compact) >= 3:
                for slug in (n_compact, f"radio{n_compact}"):
                    if slug not in seen_slugs:
                        seen_slugs.add(slug)
                        rf_logo = scrape_radio_fr_logo(f"https://www.radio.fr/s/{slug}")
                        if rf_logo:
                            candidates.append(("radio_fr", rf_logo))
                            break

        for src_name, url in candidates:
            res = try_image(url)
            if res:
                raw, w, h_px = res
                ext = Path(urllib.parse.urlparse(url).path).suffix.lower()
                if ext not in {".png", ".jpg", ".jpeg", ".webp", ".ico"}:
                    ext = ".png"
                (RAW_DIR / f"{raw_key}{ext}").write_bytes(raw)
                return sid, name, muxes, (src_name, url, w, h_px)
        return sid, name, muxes, None

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for sid, name, muxes, chosen in pool.map(process_one, to_fetch):
            if chosen:
                src_name, url, w, h_px = chosen
                manifest[sid] = {"name": name, "muxes": muxes, "raw_key": f"DAB_{sid}", "source": src_name, "size": [w, h_px]}
                print(f"OK    {sid} ({name:28s}) {w}x{h_px} ({src_name})")
            else:
                print(f"MISS  {sid} ({name})")

    ok_count = len(manifest)
    manifest = dict(sorted(manifest.items()))
    EXTRA_MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nAdded {ok_count}/{len(targets)} extra FR SId/PI codes to {EXTRA_MANIFEST}")


if __name__ == "__main__":
    main()
