#!/usr/bin/env python3
"""
Génère new_radio_icons/preview.html pour comparer visuellement les 94 codes PI mis à jour
et afficher les 66 nouveaux codes SId DAB+ ajoutés avant transfert SFTP.
"""
import csv
import html
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = REPO_ROOT / "new_radio_icons/PI_Code_List.csv"
EXTRA_MANIFEST = REPO_ROOT / "new_radio_icons/extra_dab_sids.json"
OUT_HTML = REPO_ROOT / "new_radio_icons/preview.html"


def main() -> None:
    rows = []
    with CSV_PATH.open(encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) >= 4 and row[1] == "FR":
                rows.append((row[2].upper(), row[3]))

    old_fra_dir = REPO_ROOT / "extracted_firmware/app-resources/radio-app-data-resource/media/datastore/radio/stationLogos/FRA"
    has_old_logos = old_fra_dir.exists()

    cards = []
    for pi, name in rows:
        old_rel = f"../extracted_firmware/app-resources/radio-app-data-resource/media/datastore/radio/stationLogos/FRA/{pi}.png"
        new_rel = f"stationLogos/FRA/{pi}.png"
        old_box = f'<div class="box"><div class="lbl">Ancien</div><img src="{old_rel}" alt="old {pi}"></div>' if has_old_logos else ""
        cards.append(
            f"""
            <div class="card">
              <div class="hdr"><span class="pi">{html.escape(pi)}</span><span class="name">{html.escape(name)}</span></div>
              <div class="pair">
                {old_box}
                <div class="box new"><div class="lbl">Nouveau</div><img src="{new_rel}" alt="new {pi}"></div>
              </div>
            </div>
            """
        )

    extra_cards = []
    extra = json.loads(EXTRA_MANIFEST.read_text(encoding="utf-8")) if EXTRA_MANIFEST.exists() else {}
    for sid, info in sorted(extra.items()):
        new_rel = f"stationLogos/FRA/{sid}.png"
        extra_cards.append(
            f"""
            <div class="card">
              <div class="hdr"><span class="pi dab">{html.escape(sid)}</span><span class="name">{html.escape(info['name'])}</span></div>
              <div class="pair">
                <div class="box new"><div class="lbl">Nouveau DAB+ ({info.get('muxes', 1)} mux)</div><img src="{new_rel}" alt="new {sid}"></div>
              </div>
            </div>
            """
        )

    total = len(rows) + len(extra_cards)
    doc = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Prévisualisation — Logos Radio FRA ({total} codes PI/SId)</title>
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
  img {{ width: 96px; height: 96px; object-fit: contain; display: block; margin: 0 auto; }}
</style>
</head>
<body>
  <h1>Logos Radio France (FRA) — {total} codes PI/SId ({len(rows)} mis à jour + {len(extra_cards)} nouveaux DAB+)</h1>
  <p>Fond sombre IVI (<code>#0B111E</code>). Ouvrez la section <code>Installation</code> du <code>README.md</code> pour le transfert sur NAC Wave 4.</p>
  <h2>1. Codes PI existants mis à jour ({len(rows)})</h2>
  <div class="grid">{''.join(cards)}</div>
  <h2>2. Nouveaux codes SId DAB+ ajoutés ({len(extra_cards)})</h2>
  <div class="grid">{''.join(extra_cards)}</div>
</body>
</html>
"""
    OUT_HTML.write_text(doc, encoding="utf-8")
    print(f"Generated {OUT_HTML} ({total} stations)")


if __name__ == "__main__":
    main()
