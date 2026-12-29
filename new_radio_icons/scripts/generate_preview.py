#!/usr/bin/env python3
"""
Génère new_radio_icons/preview.html pour comparer visuellement les codes PI d'origine
mis à jour et afficher les nouveaux codes SId DAB+ ajoutés avant transfert SFTP.

Generates the browser preview for one country:
    python3 generate_preview.py                # France -> preview.html
    python3 generate_preview.py --country DE   # Germany -> preview_DEU.html
"""
import html
import json

from countries import country_from_args, stock_rows

TEXT = {
    "FR": {
        "lang": "fr",
        "old": "Ancien",
        "new": "Nouveau",
        "new_dab": "Nouveau DAB+ ({muxes} mux)",
        "title": "Prévisualisation — Logos Radio {iso3} ({total} codes PI/SId)",
        "h1": "Logos Radio France ({iso3}) — {total} codes PI/SId ({stock} mis à jour + {extra} nouveaux DAB+)",
        "intro": (
            "Fond sombre IVI (<code>#0B111E</code>). Ouvrez la section <code>Installation</code> "
            "du <code>README.md</code> pour le transfert sur NAC Wave 4."
        ),
        "h2_stock": "1. Codes PI existants mis à jour ({n})",
        "h2_extra": "2. Nouveaux codes SId DAB+ ajoutés ({n})",
    },
    "DE": {
        "lang": "de",
        "old": "Firmware",
        "new": "New",
        "new_dab": "New DAB+ ({muxes} ensembles)",
        "title": "Preview — Radio logos {iso3} ({total} PI/SId codes)",
        "h1": "Radio logos Germany ({iso3}) — {total} PI/SId codes ({stock} from the firmware list + {extra} new DAB+)",
        "intro": (
            "Dark IVI background (<code>#0B111E</code>). Firmware list codes are marked "
            "<b>kept</b> (firmware logo unchanged), <b>updated</b> (new logo) or <b>added</b> "
            "(listed in the firmware but had no logo file). See <code>STATIONS_DEU.md</code> for the full list."
        ),
        "h2_stock": "1. Codes from the firmware list ({n})",
        "h2_extra": "2. New DAB+ service IDs ({n})",
        "kept": "kept",
        "updated": "updated",
        "added": "added",
        "none": "no logo",
    },
    "TR": {
        "lang": "tr",
        "old": "Firmware",
        "new": "New",
        "new_dab": "New",
        "title": "Preview — Radio logos {iso3} ({total} PI/SId codes)",
        "h1": "Radio logos Türkiye ({iso3}) — {total} PI/SId codes ({stock} from the firmware list + {extra} new)",
        "intro": (
            "Dark IVI background (<code>#0B111E</code>). Firmware list codes are marked "
            "<b>kept</b> (firmware logo unchanged) or <b>updated</b> (new logo). The new codes are FM PI "
            "codes (most also used as DAB+ service IDs in Istanbul). See <code>STATIONS_TUR.md</code>."
        ),
        "h2_stock": "1. Codes from the firmware list ({n})",
        "h2_extra": "2. New codes ({n})",
        "kept": "kept",
        "updated": "updated",
        "added": "added",
        "none": "no logo",
    },
}


def main() -> None:
    country = country_from_args(__doc__)
    t = TEXT[country.cc]
    iso3 = country.iso3
    rows = stock_rows(country)
    fw_rel = f"../extracted_firmware/app-resources/radio-app-data-resource/media/datastore/radio/stationLogos/{iso3}"

    cards = []
    for pi, name in rows:
        stock_png = country.stock_dir / f"{pi}.png"
        new_png = country.out_dir / f"{pi}.png"
        new_rel = f"stationLogos/{iso3}/{pi}.png"
        status = ""
        if country.cc != "FR":
            if not stock_png.exists():
                status = "added"
            elif new_png.exists() and new_png.read_bytes() == stock_png.read_bytes():
                status = "kept"
            else:
                status = "updated"
        if stock_png.exists() or country.cc == "FR":
            old_box = f'<div class="box"><div class="lbl">{t["old"]}</div><img src="{fw_rel}/{pi}.png" alt="old {pi}"></div>'
        else:
            old_box = f'<div class="box"><div class="lbl">{t["old"]}</div><div class="none">{t["none"]}</div></div>'
        new_lbl = t["new"] + (f' — {t[status]}' if status else "")
        new_cls = "box new" + (f" {status}" if status else "")
        cards.append(
            f"""
            <div class="card">
              <div class="hdr"><span class="pi">{html.escape(pi)}</span><span class="name">{html.escape(name)}</span></div>
              <div class="pair">
                {old_box}
                <div class="{new_cls}"><div class="lbl">{new_lbl}</div><img src="{new_rel}" alt="new {pi}"></div>
              </div>
            </div>
            """
        )

    extra_cards = []
    extra = json.loads(country.manifest.read_text(encoding="utf-8")) if country.manifest.exists() else {}
    stock_codes = {pi for pi, _ in rows}
    for sid, info in sorted(extra.items()):
        if sid in stock_codes:
            continue  # shown with the firmware list above
        new_rel = f"stationLogos/{iso3}/{sid}.png"
        lbl = t["new_dab"].format(muxes=info.get("muxes", 1))
        extra_cards.append(
            f"""
            <div class="card">
              <div class="hdr"><span class="pi dab">{html.escape(sid)}</span><span class="name">{html.escape(info['name'])}</span></div>
              <div class="pair">
                <div class="box new"><div class="lbl">{lbl}</div><img src="{new_rel}" alt="new {sid}"></div>
              </div>
            </div>
            """
        )

    total = len(rows) + len(extra_cards)
    extra_css = ""
    if country.cc != "FR":
        extra_css = """
  .box.kept {{ border-color: #475569; }}
  .box.added {{ border-color: #10B981; }}
  .none {{ height: 96px; line-height: 96px; color: #64748B; font-size: 12px; }}""".replace("{{", "{").replace("}}", "}")
    doc = f"""<!DOCTYPE html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<title>{t['title'].format(iso3=iso3, total=total)}</title>
<style>
  body {{ background: #090D16; color: #E2E8F0; font-family: system-ui, -apple-system, sans-serif; margin: 24px; }}
  h1 {{ font-size: 20px; margin-bottom: 6px; }}
  h2 {{ font-size: 16px; margin-top: 28px; margin-bottom: 12px; color: #00D2FF; }}
  p {{ color: #94A3B8; margin-top: 0; margin-bottom: 20px; font-size: 14px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }}
  .card {{ background: #131C2E; border: 1px solid #22314F; border-radius: 12px; padding: 12px; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; font-size: 13px; gap: 8px; }}
  .pi {{ background: #00D2FF; color: #07101C; font-weight: 700; padding: 2px 7px; border-radius: 5px; flex-shrink: 0; }}
  .pi.dab {{ background: #10B981; }}
  .name {{ color: #CBD5E1; font-family: monospace; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
  .pair {{ display: flex; gap: 10px; }}
  .box {{ flex: 1; background: #0B111E; border: 1px solid #24324D; border-radius: 10px; padding: 8px; text-align: center; }}
  .box.new {{ border-color: #00D2FF; }}
  .lbl {{ font-size: 11px; color: #94A3B8; margin-bottom: 6px; }}
  img {{ width: 96px; height: 96px; object-fit: contain; display: block; margin: 0 auto; }}{extra_css}
</style>
</head>
<body>
  <h1>{t['h1'].format(iso3=iso3, total=total, stock=len(rows), extra=len(extra_cards))}</h1>
  <p>{t['intro']}</p>
  <h2>{t['h2_stock'].format(n=len(rows))}</h2>
  <div class="grid">{''.join(cards)}</div>
  <h2>{t['h2_extra'].format(n=len(extra_cards))}</h2>
  <div class="grid">{''.join(extra_cards)}</div>
</body>
</html>
"""
    country.preview_html.write_text(doc, encoding="utf-8")
    print(f"Generated {country.preview_html} ({total} stations)")


if __name__ == "__main__":
    main()
