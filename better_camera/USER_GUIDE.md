# Guide Utilisateur — Better Camera (`/etc/better_camera.conf`)

Ce guide explique en détail **chaque paramètre** de `/etc/better_camera.conf`, les **concepts de traitement d'image** associés (`bicubic`, `easu`, `sharp`, `rcas`, `contrast`, `vibrance`, `black`, `deinterlace`, `split`), l'impact selon votre équipement (**VisioPark 1** vs **VisioPark 2**), ainsi que des **exemples visuels**.

---

## 1. Configuration par défaut (`/etc/better_camera.conf`)

```ini
# Better Camera (VisioPark HD 819x624) - NAC Wave4
# Apres modification, redemarrez : systemctl restart ovip-parking-aid.service
hires=1
hires_zoom=0
scale=1.6
shader=sharp
rcas=70
rcas_taps=3
contrast=90
vibrance=85
black=12
denoise=0
range=limited
split=0
deinterlace=low
keep_360=1
light_360=1
fullscreen=2
double_click_camera=1
double_click_ms=600
trace=0
```

---

## 2. Matrice d'impact des paramètres (VP1 vs VP2)

| Paramètre | Plage | Défaut | VisioPark 1 (`libVP1`) | VisioPark 2 (`libVP2`) | Rôle |
|---|---|---|---|---|---|
| **`shader`** | `stock` \| `sharp` \| `bicubic` (`fast`) \| `easu` | `sharp` | **Actif** (passe `s4_lut`) | **Actif** (shader `libVP2`) | Filtre principal d'échantillonnage et de reconstruction des contours (`sharp` tient **30 FPS** constants avec `fullscreen=2`; `stock` tient **30 FPS** en `fullscreen=1`). |
| **`rcas`** | `0` .. `100` | `70` | **Actif** (passe `fade_factor`) | **Actif** (shader `libVP2`) | Intensité du filtre d'accentuation rapide sur le canal vert (netteté sans dérive colorimétrique). |
| **`rcas_taps`** | `2` ou `3` | `3` | **Actif** (passe `fade_factor`) | **Actif** (en mode `shader=stock` + `rcas>0`) | Nombre d'échantillons du filtre `rcas` : `3` = symétrique (défaut, 30 FPS) ; `2` = mode ultra-rapide à 2 lectures. |
| **`contrast`** | `-50` .. `100` | `90` | **Actif** | **Actif** | Courbe en S douce de contraste (redonne du relief au signal analogique). |
| **`vibrance`** | `-50` .. `100` | `85` | **Actif** | **Actif** | Saturation intelligente (ravive les teintes ternes sans sur-saturer les couleurs vives). |
| **`black`** | `0` .. `30` | `12` | **Actif** | **Actif** | Décalage du point noir pour supprimer le voile laiteux du signal CVBS. |
| **`denoise`** | `0` .. `100` | `0` | **Actif** (passe `s4_lut` / VP2) | **Actif** | Débruitage spatial adaptatif conservant les contours (filtre bilatéral 4 voisins, luminance). `0` = désactivé. |
| **`range`** | `off` \| `limited` | `limited` | **Actif** | **Actif** | Étend la plage vidéo limitée BT.601 (`16..235` → `0..255`) avant la colorimétrie. |
| **`split`** | `0` ou `1` | `0` | **Actif** | **Actif** | Mode comparaison en direct : barre jaune (`x = 780 px` en plein écran, `450 px` en `1280×720`), gauche = brut sans traitement Better Camera, droite = tous les réglages actifs. |
| **`deinterlace`** | `stock` \| `off` \| `medium` \| `low` \| `high` | `low` | **Actif** (`initIPU`) | **Actif** (`initIPU`) | Contrôle le désentrelacement matériel IPU i.MX6 (`/dev/mxc_ipu`). Par défaut le firmware initialise à `low` (`2`). |
| **`hires`** | `0` ou `1` | `1` | **Actif** (`512×390` → `819×624`) | *Sans effet* | Agrandit les FBO intermédiaires sur VP1 pour supprimer le double flou bilinéaire. |
| **`hires_zoom`** | `0` ou `1` | `0` | **Actif** (vue zoomée `512×288` uniquement) | *Sans effet* | `0` : garde le FBO natif de la vue zoomée (comme `hires=0` pour cette vue) pour éviter la surcharge GPU ; `1` : force l'agrandissement `819×624` (remplissage complet, mais plus coûteux). |
| **`scale`** | `1.0` .. `3.0` | `1.6` | **Actif** (`×1.6` = écran 10" WHD) | *Sans effet* | Facteur d'échelle des FBO `hires` sur VP1. |
| **`keep_360`** | `0` ou `1` | `1` | **Actif** (`eng_VPSM_Step`) | **Impossible depuis le NAC** | Empêche la disparition par timeout de la vue 360° à l'arrêt. Sur VP2, ce timeout est géré par le **boîtier externe VisioPark 2**. |
| **`light_360`** | `0` ou `1` | `1` | *Sans effet* | **Actif** (`libVP2`) | `1` = désactive les filtres multi-lectures (`rcas`, `sharp`, `bicubic`, `easu`, `denoise`) sur le panneau 360° (déjà net) tout en conservant la colorimétrie, libérant ~18 % de charge GPU pour tenir les **30 FPS**. |
| **`fullscreen`** | `0`, `1` ou `2` | `2` | **Actif** (`1920×720` WHD) | **Actif** (`1920×720` WHD) | `0` = fenêtre stock `1280×720` ; `1` = plein écran GPU natif `1920×720` ; `2` = plein écran rapide (**30 FPS** même avec `shader=sharp`) : rendu GPU `1280×720` sans bandes noires étiré matériellement en `1920×720` par l'affichage. |
| **`double_click_camera`** | `0` ou `1` | `1` | *Sans effet* (pas de caméra avant) | **Actif** (`ovip-sys-veh-drive-app`) | Active le raccourci **double-clic sur la touche piano Voiture** pour ouvrir directement la vue caméra avant (`DRIVE_0158`). L'appui simple ouvre toujours le menu Voiture. Rechargé à chaud sans redémarrer. |
| **`double_click_ms`** | `150` .. `2000` | `600` | *Sans effet* | **Actif** (`ovip-sys-veh-drive-app`) | Fenêtre temporelle (en millisecondes) entre deux appuis sur la touche piano Voiture pour déclencher la caméra avant. Rechargé à chaud. |
| **`trace`** | `0` ou `1` | `0` | **Actif** | **Actif** | Active le journal `/tmp/better_camera.log` (et les logs détaillés `/tmp/better_camera_drive.log`) ; `0` pour désactiver en usage quotidien. |

---

## 3. Explication détaillée de chaque concept

### A. Netteté & reconstruction (`shader` et `rcas`)
- **`shader=stock`** (`0`, **1 tap** `rcas=0` / **5 taps** `rcas>0`) : filtrage bilinéaire d'origine du GPU. Le plus rapide, image douce sans accentuation. Attention : `rcas`, `contrast`, `vibrance`, `black`, `denoise` et `range` restent actifs s'ils sont non nuls ; pour un rendu 100 % stock, mettez-les tous à zéro / `off`.
- **`shader=sharp`** (`1`, **5 taps** — *Unsharp Mask borné sur la luminance*) : compare chaque pixel à ses 4 voisins (haut, bas, gauche, droite) pour renforcer les micro-détails (bitume, trottoirs, plaques), tout en **bornant** le résultat entre le minimum et le maximum locaux (*clamped unsharp*) afin d'éviter les halos blancs ou noirs artificiels. Rapide, mais conserve les marches d'escalier du bilinéaire sur les diagonales.
- **`shader=bicubic` / `fast`** (`3`, **5 taps** fusionnés avec `rcas`/`denoise`) : interpolation **Catmull-Rom 5-taps** exploitant le filtrage `GL_LINEAR` matériel du GPU Vivante. Donne des courbes et des lignes de direction lisses, mais sur VisioPark 2 plein écran (`1920×720`) il peut réduire la cadence à ~15 FPS au lieu de 30 FPS.
- **`shader=easu`** (`2`, **13 taps** `rcas=0` / **17 taps** `rcas>0` — *Edge-Adaptive Spatial Upsampling*) : analyse un voisinage de **12 texels** pour détecter localement la direction des bords et appliquer un renforcement directionnel. Sur Vivante GC2000 avec texture `GL_VIV_UYVY`, ce grand nombre de lectures non alignées peut saturer la bande passante mémoire et provoquer des saccades/artefacts sur les lignes de direction mobiles.
- **`rcas` & `rcas_taps` (Accentuation rapide)** : renforce la netteté des micro-détails tout en atténuant l'effet dans les noirs et les blancs pour éviter les halos.
  - **`rcas_taps=3`** (défaut) : échantillonnage symétrique de part et d'autre du pixel.
  - **`rcas_taps=2`** : variante ultra-rapide à 2 lectures au total (utile si vous cherchez le maximum de marge FPS en `fullscreen=1`).
- **`light_360` (Allègement du panneau 360°, défaut `1`)** : sur VisioPark 2, le panneau 360° (`333×624`) est déjà net en sortie du boîtier externe. Activer `light_360=1` évite d'y appliquer le sharpen/reconstruction coûteux tout en conservant exactement la même colorimétrie (`contrast`, `vibrance`, `black`, `range`), ce qui permet d'atteindre **30 FPS constants** en `fullscreen=1` (`shader=stock` + `rcas=70`) comme en `fullscreen=2` (`shader=sharp` + `rcas=70`).
- **`fullscreen` (`0`, `1` ou `2`, défaut `2`)** :
  - **`0`** : affichage d'origine `1280×720` avec les bandeaux latéraux de climatisation Z5.
  - **`1`** : plein écran natif `1920×720` rendu directement par le GPU (`1536×624` + `333×624`). Recommandé avec `shader=stock` + `rcas=70` + `light_360=1` (**30 FPS**).
  - **`2`** (défaut) : plein écran rapide. Le GPU rend en `1280×720` sans aucune bande noire (`1024×624` + `222×624`) et le contrôleur d'affichage étire matériellement l'image en `1920×720`. Cela réduit de 38 % la charge GPU et permet d'activer **`shader=sharp` + `rcas=70`** à **30 FPS constants** (et `shader=bicubic` à ~26 FPS au lieu de 15 FPS).

### B. Colorimétrie & dynamique (`contrast`, `vibrance`, `black`)
Le signal analogique CVBS des caméras PSA a naturellement un rendu un peu **plat, terne et laiteux** (les noirs tirent vers le gris foncé). Ces trois paramètres corrigent ce défaut directement dans le shader GPU, sans coût CPU :

- **`black` (Point noir, `0..30`, défaut `12`)** :
  Soustrait un léger seuil dans les ombres puis ré-étale la plage jusqu'au blanc (`(c - bp) / (1 - bp)` avec `bp = black × 0.004`).
  - `black=4` : enlève un léger voile (`1,6 %`).
  - `black=12` : noirs profonds et propres de jour (`4,8 %`), image nettement plus « moderne ».
  - *Conseil de nuit* : si les zones très sombres paraissent trop bouchées la nuit dans un parking non éclairé, baissez `black` vers `4` ou `6`.
- **`contrast` (Courbe en S douce, `-50..100`, défaut `90`)** :
  Mélange l'image avec une courbe en S (`smoothstep` : `3x² - 2x³`). Contrairement à un contraste linéaire brutal qui écrête les blancs et les noirs, une courbe en S accentue surtout les **tons moyens** (bitume, carrosseries, marquages) en douceur.
  - `0` : désactivé
  - `20..35` : naturel / modéré
  - `50` : dynamique et très lisible
  - `90` : très contrasté et percutant (défaut)
- **`vibrance` (Saturation intelligente, `-50..100`, défaut `85`)** :
  Contrairement à une saturation classique qui pousse toutes les couleurs uniformément (au risque de rendre les feux stop rouges ou les lignes jaunes fluo), la **vibrance** calcule la saturation déjà présente sur chaque pixel et **amplifie surtout les couleurs ternes/délavées** tout en protégeant les couleurs déjà vives.

### B-bis. Débruitage & plage vidéo (`denoise`, `range`)
- **`denoise` (`0..100`)** : filtre bilatéral 4 voisins appliqué sur la luminance. Il moyenne les pixels proches en luminance (zones uniformes) mais préserve les contours contrastés. Utile sur le bruit analogique CVBS, notamment la nuit (`20..40`), sans trop coûter de bande passante GPU.
- **`range=limited`** : étend la plage BT.601 limitée (`Y 16..235`) vers la plage complète (`0..255`) avant `black`/`contrast`/`vibrance`. À essayer si l'image d'origine paraît délavée avec des noirs gris ; laisser `off` si le décodeur/GPU étend déjà la plage.

### C. Désentrelacement matériel IPU (`deinterlace`) & Comparaison (`split`)
- **`deinterlace=stock|off|medium|low|high`** (défaut `low`, accepte aussi `0|1|2|3`) : contrôle le mode du désentrelaceur matériel de l'i.MX6 (`/dev/mxc_ipu`) dans `CCaptureVFLBase::initIPU()`. Dans le firmware d'origine, la valeur par défaut est `2` (`low`).
  - `stock` : conserve le réglage d'origine (et l'affiche dans `/tmp/better_camera.log` : `ipu_init: deinterlace stock=<val> (0=off 1=medium 2=low 3=high)`).
  - `low` (`2`, `LOW_MOTION`) : désentrelacement adaptatif 3 trames — meilleure finesse verticale sur les détails fixes (lignes, trottoirs, plaques).
  - `medium` (`1`, `MEDIUM_MOTION`) : compromis mouvement / détails fixes.
  - `high` (`3`, `HIGH_MOTION`) : intra-trame rapide — zéro effet de peigne en mouvement rapide, mais moins de résolution verticale.
  - `off` (`0`) : désactivé (trames brutes, effet de peigne en mouvement).
  - *Logs* : au démarrage (`better_camera loaded ... deint=<val>`) puis à l'init IPU (`ipu_init: deinterlace <orig> -> <val>` si forcé, ou `ipu_init: deinterlace stock=<orig>`).
- **`split=1`** : affiche une **barre verticale jaune** (`x = 450 px`).
  - **À gauche** : image brute sans traitement Better Camera (sans `sharp`/`easu`/`bicubic`, sans `denoise`, sans `rcas`, sans `contrast`/`vibrance`/`black`/`range`). Sur VP1, la passe de géométrie `s4_lut` est également court-circuitée à gauche.
  - **À droite** : image avec tous vos réglages actifs.
  - Attention : avec `shader=stock` mais un `rcas`/`contrast`/`vibrance`/`black` non nul, la droite reste traitée par la colorimétrie : remettez ces valeurs à `0` pour une comparaison strictement sans traitement.
  - Idéal pour ajuster vos réglages en direct sur l'écran de la voiture, puis remettre `split=0`.

---

## 4. Exemples visuels générés

Toutes les planches ci-dessous sont calculées avec les **formules exactes** des shaders GLSL embarqués dans `libbetter_camera.so` :

- **Impact de `contrast` / `vibrance` / `black` et du mode `split=1` (VisioPark 2 `720×480` → `819×624`)** :
  - Grille 6 profils : [examples/vp2_grading_comparison.png](examples/vp2_grading_comparison.png)
  - Aperçu 1:1 du mode `split=1` : [examples/vp2_split_preview.png](examples/vp2_split_preview.png)
- **Comparaison des shaders `stock` / `sharp` / `easu` / `rcas`** :
  - VisioPark 2 (`720×480` → `819×624`) : [examples/vp2_comparison_grid.png](examples/vp2_comparison_grid.png)
  - VisioPark 1 (`640×480` → FBO `512×390` vs `hires=1` `819×624`) : [examples/vp1_comparison_grid.png](examples/vp1_comparison_grid.png)
  - Images individuelles VP2 (`819×624` 1:1) : [stock](examples/vp2_01_stock.png) | [sharp rcas=0](examples/vp2_02_sharp_rcas0.png) | [easu rcas=80](examples/vp2_03_easu_rcas80.png) | [sharp rcas=90](examples/vp2_04_sharp_rcas90.png)

---

## 5. Profils recommandés & réglage à chaud (sans reboot)

### Profil Défaut / Sharp 30 FPS (plein écran rapide, net et contrasté — défaut actuel)
```ini
hires=1
hires_zoom=0
scale=1.6
shader=sharp
rcas=70
rcas_taps=3
contrast=90
vibrance=85
black=12
denoise=0
range=limited
split=0
deinterlace=low
keep_360=1
light_360=1
fullscreen=2
double_click_camera=1
double_click_ms=600
trace=0
```

### Profil Natif 1920×720 à 30 FPS (`fullscreen=1`)
```ini
hires=1
hires_zoom=0
scale=1.6
shader=stock
rcas=70
rcas_taps=3
contrast=90
vibrance=85
black=12
denoise=0
range=limited
split=0
deinterlace=low
keep_360=1
light_360=1
fullscreen=1
double_click_camera=1
double_click_ms=600
trace=0
```

### Profil Nuit / Doux (préserve au maximum les ombres)
```ini
hires=1
hires_zoom=0
scale=1.6
shader=bicubic
rcas=60
contrast=25
vibrance=30
black=4
denoise=25
range=off
split=0
deinterlace=stock
keep_360=1
trace=0
```

### Profil Comparaison avant/après en direct (`split=1`)
Ajoutez simplement `split=1` et redémarrez `ovip-parking-aid.service`.

### Appliquer une modification sur le NAC (en SSH, sans reboot)
```sh
mount -o remount,rw /
cat > /etc/better_camera.conf <<'EOF'
hires=1
hires_zoom=0
scale=1.6
shader=stock
rcas=0
contrast=90
vibrance=85
black=12
denoise=0
range=limited
split=0
deinterlace=low
keep_360=1
fullscreen=1
double_click_camera=1
double_click_ms=600
trace=1
EOF
sync
mount -o remount,ro /
rm -f /tmp/better_camera.log
systemctl restart ovip-parking-aid.service
```

Activez ensuite la caméra et vérifiez les logs :
```sh
cat /tmp/better_camera.log
```
Sur VisioPark 2, vous devez voir `viv_map: tex 1 720x480 fmt=0x8fc3` et `vp2 program ... replaced (shader=0 rcas=0 denoise=0 grade=1 split=0)` (ou `shader=3` si vous testez `bicubic`). En cas d'échec de compilation d'un shader, le log contient `glCompileShader FAILED` ou `glLinkProgram FAILED` avec le message du driver et se replie automatiquement sur le shader d'origine.
