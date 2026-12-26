# AugmentedNacWave4

> **English** · [Français](#français)

## English

### Executive summary

**AugmentedNacWave4** is a set of optional, reversible improvements for **PSA Continental NAC Wave 4** car infotainment systems. Each improvement solves one concrete annoyance in the car — camera image quality, CarPlay screen size, dual-screen CarPlay in the i-Cockpit cluster, CarPlay voice volume, traffic information, or radio station logos — without taking over the system or changing how the car normally behaves.

The project is built around three promises:

- **Stability:** every module checks compatibility before doing anything, keeps a backup of the original state, and can be removed completely to return the system to stock.
- **Performance:** changes are light and targeted. The camera enhancement keeps the picture fluid, CarPlay stays native, and audio/radio changes add no background processing or slowdown.
- **No side effects:** each module affects only the feature it is meant to improve. Your navigation, radio, phone, cameras, climate controls, and other driving functions keep working as usual.

> [!WARNING]
> **Before you start:**
> - **Rooted unit required:** your NAC Wave 4 must already be rooted with SSH/SFTP access.
> - **Firmware compatibility:** the camera, i-Cockpit dual-screen CarPlay, traffic, and CarPlay sound modules are verified for firmware **`44.07.33.32_NAC-r0`** only. Extended CarPlay is verified for **`44.07.33.32_NAC-r0`** and **`42.03.33.42_NAC-r0`**. Each module includes a compatibility check to run before installing.
> - **Always keep a backup:** every module includes a backup and rollback procedure so you can undo it at any time.
> - **Language:** all `README.md` files are bilingual, English first then French. The detailed technical architecture guides remain in French.

---

### What changes in the car

| Module | What you will notice in the car | Firmware | Learn more |
|---|---|---|---|
| [`better_camera/`](better_camera/README.md) | **Enhanced fullscreen parking camera** for VisioPark 1 and VisioPark 2: hides the two climate sidebars during camera and Park Assist views with no cropping, **sharp rendering at a locked 30 FPS** (`fullscreen=2`, `sharp`, `rcas=70`), stronger contrast and vibrance, reduced interlacing artifacts, 360° view kept on at standstill, and **double-click the Car piano key to open the front camera** (VisioPark 2). Menus stay untouched. | `44.07.33.32_NAC-r0` | [README](better_camera/README.md) · [User Guide](better_camera/USER_GUIDE.md) · [Installation & Configuration](better_camera/README.md#installation-and-configuration) · [Technical Architecture](better_camera/ARCHITECTURE.md) |
| [`better_icockpit_cp/`](better_icockpit_cp/README.md) | **Dual-screen CarPlay & native Turn-by-Turn in the i-Cockpit cluster**: projects a hardware-accelerated CarPlay navigation stream into the Cirocco instrument cluster (*Navigation*, *Personal*, *Popup*, and *Driving / Dials* views) alongside native maneuver arrows, street names, and ETA, plus High-Fidelity Touch on the central display. Requires [`extended_carplay`](extended_carplay/README.md). | `44.07.33.32_NAC-r0` | [README](better_icockpit_cp/README.md) · [Installation](better_icockpit_cp/README.md#installation) · [Configuration](better_icockpit_cp/README.md#configuration-etcbetter_icockpit_cpconf) |
| [`enable-tmc/`](enable-tmc/README.md) | **Traffic information (Pay-TMC) is available again** after each start, instead of being silently disabled. It appears wherever FM Pay-TMC traffic is broadcast and enabled. | `44.07.33.32_NAC-r0` | [README](enable-tmc/README.md) · [Installation](enable-tmc/README.md#installation) · [Technical Architecture](enable-tmc/ARCHITECTURE.md) |
| [`extended_carplay/`](extended_carplay/README.md) | **Apple CarPlay fills the whole 10" screen** instead of leaving two climate sidebars — more room for maps and apps. The physical *Phone* button opens the CarPlay home/dashboard instead of forcing the phone app. | `44.07.33.32_NAC-r0`, `42.03.33.42_NAC-r0` | [README](extended_carplay/README.md) · [Installation](extended_carplay/README.md#installation) · [Technical Architecture](extended_carplay/ARCHITECTURE.md) · [i-Cockpit Cluster Video](extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md) |
| [`fix_carplay_sound/`](fix_carplay_sound/README.md) | **Siri and CarPlay navigation guidance are clearly louder** at the same volume setting, while CarPlay music and the car's built-in voice volume stay unchanged. | `44.07.33.32_NAC-r0` | [README](fix_carplay_sound/README.md) · [Installation](fix_carplay_sound/README.md#installation) |
| [`new_radio_icons/`](new_radio_icons/README.md) | **587 French radio station logos** display correctly on the radio screen (with **Graphite Dark Glass** tiles for transparent dark logos on the NAC's dark background), covering the 94 stock stations plus many additional DAB+ and FM stations. | NAC Wave 4 | [README](new_radio_icons/README.md) · [Installation](new_radio_icons/README.md#installation) · [Preview](new_radio_icons/preview.html) |

---

### Screenshots gallery

Photos taken in a real NAC Wave 4:

| Preview | Related module |
|---|---|
| <a href="screenshots/better_camera2.png"><img src="screenshots/better_camera2.png" alt="Better Camera fullscreen view" width="320"></a> | [`better_camera`](better_camera/README.md) — fullscreen parking camera without climate sidebars, with 360° panel |
| <a href="screenshots/better-icockpit-cp-gmap2.jpg"><img src="screenshots/better-icockpit-cp-gmap2.jpg" alt="Better i-Cockpit CarPlay Navigation view" width="320"></a> | [`better_icockpit_cp`](better_icockpit_cp/README.md) — dual-screen CarPlay in *Navigation* view with native Turn-by-Turn maneuvers and ETA |
| <a href="screenshots/extended_carplay.jpeg"><img src="screenshots/extended_carplay.jpeg" alt="Extended CarPlay full screen" width="320"></a> | [`extended_carplay`](extended_carplay/README.md) — full-screen CarPlay |
| <a href="screenshots/new_radio_icons.jpeg"><img src="screenshots/new_radio_icons.jpeg" alt="New radio icons" width="320"></a> | [`new_radio_icons`](new_radio_icons/README.md) — French radio station logos |

Screenshot directory: [`screenshots/`](screenshots/)

---

### Latest changes

- **`better_camera`** (2026-12-26): **Park Assist fullscreen fix** — removes the black bars during active Park Assist maneuvers (`DRIVE_0166`, `DRIVE_0167`, `DRIVE_3644`, `DRIVE_3783`), hides the two climate sidebars in Park Assist mode, and keeps the 360° panel and all Park Assist guidance overlays properly aligned in `1920×720` (`fullscreen=2` & `fullscreen=1`).
- **`new_radio_icons`** (2026-12-26): **dark-zone readability & standalone build** — transparent logos with dark/black areas are now automatically placed on a rounded **Graphite Dark Glass** tile (`#4B5563` → `#334155`) for crisp readability on the NAC's dark background without a white background (opaque and already high-contrast logos stay unchanged), and `PI_Code_List.csv` is now bundled in `new_radio_icons/`.
- **`better_icockpit_cp`** (2026-12-24): first release — **dual-screen Apple CarPlay & native i-Cockpit Turn-by-Turn** (`44.07.33.32_NAC-r0`, Cirocco cluster). Runs a 100% hardware-accelerated dual VPU H.264 + zero-copy Vivante GLES2 pipeline up to 60 FPS, adapts dynamically to *Navigation*, *Personal*, *Popup*, and *Driving / Dials* views (auto-hiding in *Dials* when no maneuver is imminent), exports native Turn-by-Turn arrows, street names, and ETA to the cluster, and enables High-Fidelity Touch on the central screen.

- **`better_camera`** (2026-12-23): **massive speed improvement (up to +50% FPS — solid 30 FPS in fullscreen)** on VisioPark 2 (jumping from 15–20 FPS to a locked 30 FPS even with sharpening and full color grading enabled), new defaults (`fullscreen=2`, `shader=sharp`, `rcas=70`, `light_360=1`), and new tuning options (`fullscreen=2` fast fullscreen, `light_360`, and `rcas_taps=2|3`).
- **`better_camera`** (2026-12-22): **fullscreen on wide displays** (VisioPark 1 & 2, hiding the two climate sidebars during camera view with no cropping and an aligned 360° panel at 30 FPS), **double-click Car piano key → Front Camera** on VisioPark 2 (`double_click_camera=1`), fixed VisioPark 1 color artifacts on 360° and zoomed views, and updated defaults for fluid 30 FPS rendering with stronger contrast, vibrance, and limited-range expansion.
- **`better_camera`** (2026-12-19): VisioPark 1 now really applies `sharp`, `easu` and `bicubic`; luma-only sharpening/RCAS, optional edge-preserving denoise (`denoise=0..100`), limited-range expansion (`range=off|limited`), a more accurate split view, fixed `hires=1` sizing of the zoomed rear view, and new `hires_zoom=0|1` option.
- **`new_radio_icons`** (2026-12-18): **DAB+ corrections** — adds MTI (`F83A`) and Radio Mega (`F8A8`) for Valence/Montélimar, updates Virgin Radio and Tsugi Radio logos, and fixes several incorrect station logo mappings.
- **`better_camera`** (2026-12-16): new default **fast high-quality camera mode** — gives smoother curves and guide lines while using much less graphics power than the previous enhanced mode, so the camera stays fluid. Sharpening can also be turned off without wasting graphics work on VisioPark 2. The deinterlacing option is now fully documented and adjustable.
- **`extended_carplay`** (2026-12-19): **firmware `42.03.33.42_NAC-r0` support** — the scripts detect the firmware profile automatically and apply the matching offsets, in addition to the existing `44.07.33.32_NAC-r0` support.
- **`enable-tmc`** (2026-12-14): first release — **traffic information is permanently re-enabled** after startup.
- **`fix_carplay_sound`** (2026-12-14): first release — **Siri and CarPlay guidance voices are louder** without changing music or built-in voice volume.
- **`new_radio_icons`** (2026-12-14): first release — **587 French radio station logos** for stock and additional DAB+/FM stations.

---

### How to install safely

> [!TIP]
> **Easier installation (Beta):** to make installing modules on your NAC Wave 4 easier, you can try the companion project currently in beta testing: [**OpenMyNacWider**](https://github.com/smeukinou/OpenMyNacWider).

0. **Get the project:** download the ZIP from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`.
1. **Check compatibility:** follow the module's compatibility check before changing anything. It only reads information and tells you whether the module is suitable for your system.
2. **Back up:** save the original state using the module's backup step.
3. **Install:** copy the module folder to `/tmp` on the NAC with an SCP/SFTP client such as WinSCP, open a terminal, go to the module's `scripts` folder, run `chmod +x *`, then execute each step in order (`00_preflight_check.sh`, `01_backup.sh`, `02_apply_...sh`). Each module's README has the complete step-by-step procedure.
4. **Undo if needed:** every module includes a rollback procedure (`99_rollback.sh`). If anything feels wrong, restore the backup and the system returns to its original behaviour. Since `/tmp` is cleared on reboot, copy the module folder to `/tmp` again before rolling back; backups are stored persistently in `/Data/mnt-wt/`.

Modules are independent: you can install only the ones you want, in any order, and remove one without affecting the others.

---

### Technical documentation

For installers and advanced users, detailed technical references are available in French:

- Camera: [`better_camera/README.md`](better_camera/README.md) · [`better_camera/USER_GUIDE.md`](better_camera/USER_GUIDE.md) · [`better_camera/ARCHITECTURE.md`](better_camera/ARCHITECTURE.md)
- i-Cockpit dual-screen CarPlay: [`better_icockpit_cp/README.md`](better_icockpit_cp/README.md)
- Traffic: [`enable-tmc/README.md`](enable-tmc/README.md) · [`enable-tmc/ARCHITECTURE.md`](enable-tmc/ARCHITECTURE.md)
- CarPlay display: [`extended_carplay/README.md`](extended_carplay/README.md) · [`extended_carplay/ARCHITECTURE.md`](extended_carplay/ARCHITECTURE.md) · [`extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md`](extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md)
- CarPlay sound: [`fix_carplay_sound/README.md`](fix_carplay_sound/README.md)
- Radio logos: [`new_radio_icons/README.md`](new_radio_icons/README.md) · [`preview.html`](new_radio_icons/preview.html)

---

### Credits & Disclaimer

- Root access and tooling: [ludwig-v/open-my-nac](https://github.com/ludwig-v/open-my-nac)
- Provided as-is for educational and personal customization purposes. Modifying your vehicle's infotainment system carries inherent risk — always verify compatibility and keep backups.

---

## Français

### Résumé exécutif

**AugmentedNacWave4** regroupe des améliorations optionnelles et réversibles pour les systèmes multimédia **PSA Continental NAC Wave 4**. Chaque amélioration corrige une gêne concrète dans la voiture — qualité de l'image caméra, taille de l'écran CarPlay, CarPlay double écran dans le combiné i-Cockpit, volume des voix CarPlay, information trafic ou logos de radios — sans prendre le contrôle du système ni modifier le comportement habituel de la voiture.

Le projet repose sur trois engagements :

- **Stabilité :** chaque module vérifie la compatibilité avant toute action, conserve une sauvegarde de l'état d'origine et peut être entièrement retiré pour remettre le système en configuration d'origine.
- **Performance :** les modifications sont légères et ciblées. L'amélioration caméra garde une image fluide, CarPlay reste natif, et les changements audio/radio n'ajoutent aucun traitement en arrière-plan ni ralentissement.
- **Absence d'effets de bord :** chaque module ne touche que la fonction qu'il améliore. La navigation, la radio, le téléphone, les caméras, la climatisation et les autres fonctions de conduite continuent de fonctionner normalement.

> [!WARNING]
> **Avant de commencer :**
> - **Unité rootée requise :** votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP.
> - **Compatibilité firmware :** les modules caméra, CarPlay double écran i-Cockpit, trafic et son CarPlay sont vérifiés uniquement pour le firmware **`44.07.33.32_NAC-r0`**. Extended CarPlay est vérifié pour **`44.07.33.32_NAC-r0`** et **`42.03.33.42_NAC-r0`**. Chaque module inclut une vérification de compatibilité à lancer avant l'installation.
> - **Toujours conserver une sauvegarde :** chaque module inclut une procédure de sauvegarde et de rollback pour pouvoir tout annuler à tout moment.
> - **Langue :** tous les `README.md` sont bilingues, anglais puis français. Les guides techniques d'architecture détaillés restent en français.

---

### Ce qui change dans la voiture

| Module | Ce que vous verrez dans la voiture | Firmware | En savoir plus |
|---|---|---|---|
| [`better_camera/`](better_camera/README.md) | **Caméra de stationnement améliorée en plein écran** pour VisioPark 1 et VisioPark 2 : masque les deux bandeaux de climatisation pendant la caméra et Park Assist sans rognage, **rendu net et fluide à 30 FPS constants** (`fullscreen=2`, `sharp`, `rcas=70`), contraste et vibrance renforcés, moins d'artefacts d'entrelacement, vue 360° maintenue active à l'arrêt et **double-clic sur la touche piano Voiture pour ouvrir la caméra avant** (VisioPark 2). Les menus restent intacts. | `44.07.33.32_NAC-r0` | [README](better_camera/README.md) · [Guide utilisateur](better_camera/USER_GUIDE.md) · [Installation et configuration](better_camera/README.md#installation-et-configuration) · [Architecture technique](better_camera/ARCHITECTURE.md) |
| [`better_icockpit_cp/`](better_icockpit_cp/README.md) | **CarPlay double écran et Turn-by-Turn natif sur combiné i-Cockpit** : projette un flux CarPlay accéléré matériellement dans le combiné Cirocco (vues *Navigation*, *Personnel*, *Popup* et *Conduite / Cadrans*) avec flèches de manœuvre, noms de rues et ETA natifs, ainsi que le tactile haute précision sur l'écran central. Requiert [`extended_carplay`](extended_carplay/README.md). | `44.07.33.32_NAC-r0` | [README](better_icockpit_cp/README.md) · [Installation](better_icockpit_cp/README.md#installation-1) · [Configuration](better_icockpit_cp/README.md#configuration-etcbetter_icockpit_cpconf-1) |
| [`enable-tmc/`](enable-tmc/README.md) | **Les informations trafic (Pay-TMC) sont de nouveau disponibles** à chaque démarrage, au lieu d'être silencieusement désactivées. Elles s'affichent là où le Pay-TMC FM est diffusé et activé. | `44.07.33.32_NAC-r0` | [README](enable-tmc/README.md) · [Installation](enable-tmc/README.md#installation-1) · [Architecture technique](enable-tmc/ARCHITECTURE.md) |
| [`extended_carplay/`](extended_carplay/README.md) | **Apple CarPlay occupe tout l'écran 10"** au lieu de laisser deux bandeaux de climatisation — plus de place pour les cartes et les applications. Le bouton physique *Téléphone* ouvre la page principale / le tableau de bord CarPlay au lieu de forcer l'application téléphone. | `44.07.33.32_NAC-r0`, `42.03.33.42_NAC-r0` | [README](extended_carplay/README.md) · [Installation](extended_carplay/README.md#installation-1) · [Architecture technique](extended_carplay/ARCHITECTURE.md) · [Vidéo combiné i-Cockpit](extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md) |
| [`fix_carplay_sound/`](fix_carplay_sound/README.md) | **Siri et le guidage CarPlay sont nettement plus forts** au même réglage de volume, tandis que la musique CarPlay et la voix interne de la voiture restent inchangées. | `44.07.33.32_NAC-r0` | [README](fix_carplay_sound/README.md) · [Installation](fix_carplay_sound/README.md#installation-1) |
| [`new_radio_icons/`](new_radio_icons/README.md) | **587 logos de radios françaises** s'affichent correctement sur l'écran radio (avec tuile **Graphite Dark Glass** pour les logos transparents sombres sur le fond noir du NAC), couvrant les 94 stations d'origine et de nombreuses stations DAB+ et FM supplémentaires. | NAC Wave 4 | [README](new_radio_icons/README.md) · [Installation](new_radio_icons/README.md#installation-1) · [Aperçu](new_radio_icons/preview.html) |

---

### Galerie de captures d'écran

Photos prises dans un vrai NAC Wave 4 :

| Aperçu | Module concerné |
|---|---|
| <a href="screenshots/better_camera2.png"><img src="screenshots/better_camera2.png" alt="Better Camera plein écran" width="320"></a> | [`better_camera`](better_camera/README.md) — caméra de stationnement plein écran sans les bandeaux de climatisation, avec panneau 360° |
| <a href="screenshots/better-icockpit-cp-gmap2.jpg"><img src="screenshots/better-icockpit-cp-gmap2.jpg" alt="Better i-Cockpit CarPlay vue Navigation" width="320"></a> | [`better_icockpit_cp`](better_icockpit_cp/README.md) — CarPlay double écran en vue *Navigation* avec guidage Turn-by-Turn et ETA natifs |
| <a href="screenshots/extended_carplay.jpeg"><img src="screenshots/extended_carplay.jpeg" alt="Extended CarPlay plein écran" width="320"></a> | [`extended_carplay`](extended_carplay/README.md) — CarPlay plein écran |
| <a href="screenshots/new_radio_icons.jpeg"><img src="screenshots/new_radio_icons.jpeg" alt="Nouveaux logos radio" width="320"></a> | [`new_radio_icons`](new_radio_icons/README.md) — logos des radios françaises |

Dossier des captures : [`screenshots/`](screenshots/)

---

### Derniers changements

- **`better_camera`** (26/12/2026) : **fix pour la vue Park Assist en plein écran** — suppression des bandes noires pendant les manœuvres Park Assist (`DRIVE_0166`, `DRIVE_0167`, `DRIVE_3644`, `DRIVE_3783`), masquage des deux bandeaux latéraux de climatisation et alignement du panneau 360° ainsi que de toutes les indications Park Assist en `1920×720` (`fullscreen=2` et `fullscreen=1`).
- **`new_radio_icons`** (26/12/2026) : **lisibilité sur fond sombre et autonomie des scripts** — les logos transparents comportant des zones noires/sombres sont désormais placés automatiquement sur une tuile arrondie **Graphite Dark Glass** (`#4B5563` → `#334155`) pour rester bien lisibles sur le fond noir du NAC sans fond blanc (les logos opaques et ceux déjà contrastés restent inchangés), et `PI_Code_List.csv` est désormais inclus dans `new_radio_icons/`.
- **`better_icockpit_cp`** (24/12/2026) : première version — **CarPlay double écran et Turn-by-Turn natif sur combiné i-Cockpit** (`44.07.33.32_NAC-r0`, combiné Cirocco). Pipeline 100 % matériel double VPU H.264 + Vivante GLES2 zero-copy jusqu'à 60 FPS, adaptation dynamique aux vues *Navigation*, *Personnel*, *Popup* et *Conduite / Cadrans* (masquage automatique en vue *Cadrans* hors manœuvre imminente), export natif des flèches Turn-by-Turn, noms de rues et ETA vers le combiné, et tactile haute précision sur l'écran central.

- **`better_camera`** (23/12/2026) : **amélioration massive de la vitesse (jusqu'à +50 % de FPS — 30 FPS constants en plein écran)** sur VisioPark 2 (passage de 15–20 FPS à 30 FPS constants même avec la netteté et la colorimétrie complète activées), nouveaux réglages par défaut (`fullscreen=2`, `shader=sharp`, `rcas=70`, `light_360=1`), et nouvelles options (`fullscreen=2` plein écran rapide, `light_360` et `rcas_taps=2|3`).
- **`better_camera`** (22/12/2026) : **plein écran sur dalle large** (VisioPark 1 et 2, masquage des deux bandeaux de climatisation pendant la caméra sans rognage avec panneau 360° aligné à 30 FPS), **double-clic sur la touche piano Voiture → Caméra avant** sur VisioPark 2 (`double_click_camera=1`), correction des défauts de couleurs VisioPark 1 sur les vues 360° et zoomée, et nouveaux réglages par défaut pour un rendu fluide à 30 FPS avec contraste, vibrance et extension de plage limitée renforcés.
- **`better_camera`** (19/12/2026) : VisioPark 1 applique désormais réellement `sharp`, `easu` et `bicubic` ; netteté/RCAS sur la luminance seule, débruitage adaptatif optionnel (`denoise=0..100`), extension de plage limitée (`range=off|limited`), vue split plus fidèle, correction du dimensionnement `hires=1` de la vue arrière zoomée et nouvelle option `hires_zoom=0|1`.
- **`new_radio_icons`** (18/12/2026) : **corrections DAB+** — ajout de MTI (`F83A`) et Radio Mega (`F8A8`) pour Valence/Montélimar, mise à jour des logos Virgin Radio et Tsugi Radio, et correction de plusieurs associations de logos erronées.
- **`better_camera`** (16/12/2026) : nouveau **mode caméra rapide de haute qualité** par défaut — il offre des courbes et lignes de guidage plus lisses tout en consommant bien moins de ressources graphiques que le mode amélioré précédent, ce qui garde la caméra fluide. La netteté peut aussi être désactivée sans travail graphique inutile sur VisioPark 2. L'option de désentrelacement est désormais entièrement documentée et réglable.
- **`extended_carplay`** (19/12/2026) : **prise en charge du firmware `42.03.33.42_NAC-r0`** — les scripts détectent automatiquement le profil firmware et appliquent les offsets correspondants, en plus du support existant du `44.07.33.32_NAC-r0`.
- **`enable-tmc`** (14/12/2026) : première version — les **informations trafic sont définitivement réactivées** après le démarrage.
- **`fix_carplay_sound`** (14/12/2026) : première version — les **voix de Siri et du guidage CarPlay sont plus fortes** sans changer la musique ni la voix interne.
- **`new_radio_icons`** (14/12/2026) : première version — **587 logos de radios françaises** pour les stations d'origine et les stations DAB+/FM supplémentaires.

---

### Installation sans risque

> [!TIP]
> **Installation simplifiée (Bêta) :** pour faciliter l'installation des modules sur votre NAC Wave 4, vous pouvez essayer le projet compagnon actuellement en bêta-test : [**OpenMyNacWider**](https://github.com/smeukinou/OpenMyNacWider).

0. **Récupérer le projet :** téléchargez le ZIP depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, ou clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`.
1. **Vérifier la compatibilité :** suivez la vérification de compatibilité du module avant toute modification. Elle se contente de lire les informations et vous indique si le module convient à votre système.
2. **Sauvegarder :** enregistrez l'état d'origine à l'aide de l'étape de sauvegarde du module.
3. **Installer :** copiez le dossier du module dans `/tmp` sur le NAC avec un client SCP/SFTP comme WinSCP, ouvrez un terminal, allez dans le sous-dossier `scripts` du module, exécutez `chmod +x *`, puis lancez chaque étape dans l'ordre (`00_preflight_check.sh`, `01_backup.sh`, `02_apply_...sh`). Le README de chaque module contient la procédure complète pas-à-pas.
4. **Annuler si besoin :** chaque module inclut une procédure de rollback (`99_rollback.sh`). En cas de comportement inattendu, restaurez la sauvegarde et le système retrouve son fonctionnement d'origine. Comme `/tmp` est vidé au redémarrage, recopiez le dossier du module dans `/tmp` avant un rollback ; les sauvegardes sont conservées de façon persistante dans `/Data/mnt-wt/`.

Les modules sont indépendants : vous pouvez installer uniquement ceux que vous voulez, dans n'importe quel ordre, et en retirer un sans affecter les autres.

---

### Documentation technique

Pour les installateurs et utilisateurs avancés, les références techniques détaillées sont disponibles en français :

- Caméra : [`better_camera/README.md`](better_camera/README.md) · [`better_camera/USER_GUIDE.md`](better_camera/USER_GUIDE.md) · [`better_camera/ARCHITECTURE.md`](better_camera/ARCHITECTURE.md)
- CarPlay double écran i-Cockpit : [`better_icockpit_cp/README.md`](better_icockpit_cp/README.md)
- Trafic : [`enable-tmc/README.md`](enable-tmc/README.md) · [`enable-tmc/ARCHITECTURE.md`](enable-tmc/ARCHITECTURE.md)
- CarPlay plein écran : [`extended_carplay/README.md`](extended_carplay/README.md) · [`extended_carplay/ARCHITECTURE.md`](extended_carplay/ARCHITECTURE.md) · [`extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md`](extended_carplay/ICOCKPIT_CLUSTER_VIDEO.md)
- Son CarPlay : [`fix_carplay_sound/README.md`](fix_carplay_sound/README.md)
- Logos radio : [`new_radio_icons/README.md`](new_radio_icons/README.md) · [`preview.html`](new_radio_icons/preview.html)

---

### Crédits et avertissement

- Accès root et outillage : [ludwig-v/open-my-nac](https://github.com/ludwig-v/open-my-nac)
- Fourni tel quel à des fins éducatives et de personnalisation personnelle. La modification du système multimédia de votre véhicule comporte des risques inhérents — vérifiez toujours la compatibilité et conservez des sauvegardes.
