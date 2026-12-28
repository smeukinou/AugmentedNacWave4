# Better i-Cockpit CarPlay (`better_icockpit_cp`) — Dual-Screen CarPlay & Turn-by-Turn on NAC Wave4, the best Carplay extension for your Stellantis/Peugot car around

> *"This is what CarPlay should have looked like since the beginning."*

> **English** · [Français](#français)

## English

### Executive summary

**Better i-Cockpit CarPlay** unlocks true **dual-screen Apple CarPlay** and **native Turn-by-Turn (TBT)** on **Continental NAC Wave 4** (ideal alongside [`extended_carplay`](../extended_carplay/README.md) for a full `1920×720` central display). Your iPhone projects a dedicated CarPlay navigation stream directly into the **i-Cockpit instrument cluster** while keeping CarPlay on the main screen.

- **100% hardware-accelerated pipeline:** dual-stream H.264 video decoding runs on **two dedicated i.MX6 hardware VPU instances** (`libvpu.so.4`), paired with real-time stream decryption (`AES-128-CTR` / `ChaCha20-Poly1305`) and a **zero-copy DMA → Vivante GLES2 (`glTexDirectVIVMap`)** render path to `/dev/fb2`. Zero CPU video decoding, zero unnecessary memory copies, **ultra-low latency**.
- **Crazy smooth — your iPhone is the only FPS limit:** because every stage is hardware-accelerated and zero-copy, rendering is effortlessly fluid (up to **60 FPS** on the central display and configurable up to **60 FPS** on the cluster).
- **Reacts to your i-Cockpit setup:** dynamically adapts to every cluster view (*Navigation / Full*, *Personal*, *Popup*, and *Driving / Dials*), manages `viewAreas` / `safeArea` around notches and gauges, and automatically hides the secondary stream (`hideUI`) when you are in *Dials* view with no imminent maneuver (`<= 200 m`) so you keep your 3D cluster view.
- **Native i-Cockpit Turn-by-Turn (TBT):** full iAP2 `RouteGuidance` bridge to the NAC `ExportController` (`InfoNavMsg`, `NavNomRueMsg`, `NavZoomMsg`) — maneuver arrows, distances, street names, popups, ETA, and remaining distance appear natively in the cluster just like factory TomTom navigation.
- **No stock binary modified on disk:** all hooks are loaded in memory; preflight checks verify firmware compatibility first, and rollback cleanly removes the module so everything returns to stock (**100% reversible**).

### Latest changes

> **Last updated:** 2026-12-24
>
> **Latest changes:** improved Turn-by-Turn cluster guidance (street names prefixed with road numbers, more accurate roundabout, U-turn, and sharp-turn arrows, clean arrival and auto-clear when stopping guidance), refined *Personal* and *Popup* cluster layout margins, automatic hiding of the cluster map in *Dials* view when no maneuver is imminent, High-Fidelity Touch with improved touch responsiveness, and quieter default logging (`INFO`).

### Screenshots

Photos taken in a real NAC Wave 4 (Cirocco i-Cockpit cluster):

![Better i-Cockpit CarPlay Navigation view in a real NAC Wave 4](../screenshots/better-icockpit-cp-gmap2.jpg)

![Better i-Cockpit CarPlay Personal view in a real NAC Wave 4](../screenshots/better-icockpit-cp-gmap1.jpg)

![Better i-Cockpit CarPlay Popup view in a real NAC Wave 4](../screenshots/better-icockpit-cp-gmap-popup.jpg)

- [screenshots/better-icockpit-cp-gmap2.jpg](../screenshots/better-icockpit-cp-gmap2.jpg) — *Navigation* (full) cluster view with CarPlay map, native Turn-by-Turn maneuver arrow, street name, and ETA.
- [screenshots/better-icockpit-cp-gmap1.jpg](../screenshots/better-icockpit-cp-gmap1.jpg) — *Personal* cluster view with CarPlay map in the right dial and native Turn-by-Turn maneuver.
- [screenshots/better-icockpit-cp-gmap-popup.jpg](../screenshots/better-icockpit-cp-gmap-popup.jpg) — *Popup* cluster view with CarPlay map and native Turn-by-Turn maneuver alongside the 3D driving view.
- See the shared [screenshots gallery](../screenshots/).

### What changes in the car

- **Dual-screen CarPlay (`MainScreen` + `AltScreen`):** CarPlay runs on the central screen (with **High-Fidelity Touch** enabled, and in full `1920×720` if paired with `extended_carplay`), while a second independent CarPlay stream runs live inside the i-Cockpit cluster (`/dev/fb2` / LVDS2).
- **Instant reaction to i-Cockpit views:** switching between *Navigation*, *Personal*, *Popup*, or *Driving / Dials* on the steering wheel immediately adapts the CarPlay cluster layout and `safeArea` (or restores the stock 3D dials view when no maneuver is imminent).
- **Native Turn-by-Turn guidance:** maneuver arrows, distances, street names, guidance popups, and ETA/remaining distance are pushed natively to the i-Cockpit cluster.
- **Media metadata & album art:** song titles, artists, albums, and cover art from CarPlay are properly exported to the cluster.
- **Customizable without rebooting:** cluster CarPlay URLs (`showETA`, `showSpeedLimit`, `showCompass`, `maneuverLayout`) can be tweaked in `/etc/better_icockpit_cp.conf` and take effect on the next iPhone plug/unplug.
- **Reversing camera unaffected:** parking and reversing cameras always keep priority over the cluster display.

### Good to know

- **Target firmware:** verified exclusively for **`44.07.33.32_NAC-r0`**. Always run the compatibility check before installation.
- **Required companion (`extended_carplay`):** [`extended_carplay`](../extended_carplay/README.md) is required by `00_preflight_check.sh` (which verifies the `libCarPlayHMILib.so.1.0.0` checksum) and enables the full `1920×720` central display. Your i-Cockpit cluster must also have LVDS2 output enabled (`ERG_OVIP_DBZ_BTEL_ATT_DG_ECRAN_SECOND_000`).
- **Cluster compatibility (Cirocco only tested):** all tests and geometric calibrations (*Full / Personal / Popup*) were performed **exclusively on a Cirocco cluster**. It has **not been tested on a Visteon cluster** (the `visteon` profile currently mirrors Cirocco pending vehicle calibration).
- **Wireless CarPlay adapter (Carlinkit):** dual-screen mode was **tested successfully on a Carlinkit 5.0 "2air"** adapter running firmware **`2025.12.29.1746`**. **Important:** **High Speed mode must be enabled** in the adapter settings for smooth dual-stream operation.
- **100% reversible:** no stock system library under `/usr` is modified on disk; rollback removes all module files and restores the original configuration.

### Installation

The module is installed from a computer connected to the same network as the NAC. You only need to copy the module folder to the NAC with a file-transfer client, then run the provided scripts in order.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. The first script checks that the firmware is `44.07.33.32_NAC-r0` before changing anything.

#### 1. Copy the `better_icockpit_cp` folder to the NAC (SCP/SFTP)

1. Get the project on your computer: either **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Keep the `better_icockpit_cp` folder and its `scripts` subfolder together.
2. Install and open [WinSCP](https://winscp.net/) (free, Windows). On macOS or Linux, use FileZilla or the `scp` command.
3. Create a session with:
   - **File protocol:** `SCP` (or `SFTP`)
   - **Host name:** the IP address of your NAC (normally `192.168.4.2`)
   - **Port number:** `22`
   - **User name:** `root`
   - **Password:** your NAC root password
4. Click **Login** and accept the host key if prompted.
5. On the right side (the NAC), open `/tmp`. On the left side (your computer), open the project folder, then drag and drop the `better_icockpit_cp` folder into `/tmp`. You should see `/tmp/better_icockpit_cp/scripts/` on the NAC.
   - Command-line equivalent: `scp -r better_icockpit_cp root@192.168.4.2:/tmp/`

#### 2. Open a terminal on the NAC

In WinSCP, use **Commands → Open Terminal** (or `Ctrl+T` and accept PuTTY), or connect with any SSH client to `root@192.168.4.2`.

#### 3. Run the installation steps in order

```sh
cd /tmp/better_icockpit_cp/scripts
chmod +x *
```

Then run the scripts one by one (no manual backup script is needed since no stock firmware binaries are patched on disk):

1. **Compatibility check (read-only):**
   ```sh
   ./00_preflight_check.sh
   ```
   Continue only if the preflight check succeeds.
2. **Installation:** deploys the daemon, hooks, configuration (`/etc/better_icockpit_cp.conf`), and systemd service:
   ```sh
   ./02_apply_better_icockpit_cp.sh
   ```
3. **Restart the NAC:**
   ```sh
   reboot
   ```
   The SSH connection closes; this is normal.

After the restart, connect an iPhone (or Carlinkit 5.0 "2air" with **High Speed** enabled) and start CarPlay, then check:
- CarPlay runs smoothly on both the `1920×720` central screen and the i-Cockpit cluster.
- Switching i-Cockpit views (*Navigation*, *Personal*, *Dials*) updates the cluster layout immediately.
- Active navigation displays Turn-by-Turn maneuvers and ETA natively on the cluster.
- Logs can be inspected in `/tmp/better_icockpit_cp.log` (or captured with `./03_diag_snapshot.sh`).

> [!NOTE]
> `/tmp` is cleared when the NAC restarts. If you need to roll back later, copy the `better_icockpit_cp` folder to `/tmp` again with WinSCP first.

#### Rollback (undo everything)

Copy the `better_icockpit_cp` folder to `/tmp` again if needed (see step 1), then run:

```sh
cd /tmp/better_icockpit_cp/scripts
chmod +x *
./99_rollback.sh
reboot
```

This removes all module files, systemd services/drop-ins, and regenerates the stock `/etc/windowmanager.conf` and `/etc/wayland/compositor.conf` for `44.07.33.32_NAC-r0`.

### Configuration (`/etc/better_icockpit_cp.conf`)

All runtime options can be adjusted in `/etc/better_icockpit_cp.conf`. Changes to `carplay_cluster_url`, `carplay_cluster_url_notbt`, `carplay_personal_cluster_url`, `safe_area_*`, `tbt_enabled`, and `tbt_eta_enabled` take effect simply by unplugging and replugging the iPhone (no reboot required); other options apply after restarting the service (`systemctl restart better-icockpit-cp.service`) or rebooting.

| Parameter | Default | Description |
|---|---|---|
| `log_level` | `2` | Log verbosity: `0` = ERROR, `1` = WARN, `2` = INFO, `3` = DEBUG. |
| `log_max_kb` | `512` | Maximum log file size in KB (minimum `16`) before `.1` rotation, applied to module logs (`/tmp/better_icockpit_cp.log`, `/tmp/better_icockpit_hook.log`, `/tmp/better_icockpit_navhook.log`). |
| `cluster_max_fps` | `30` | Maximum frame rate declared to CarPlay for the instrument cluster stream (`10`–`60` FPS). |
| `cluster_hide_when_inactive` | `1` | `1` = hides the cluster CarPlay stream in *Driving / Dials* view when no maneuver is imminent (`<= 200 m`) so the stock 3D view remains visible; `0` = always keeps the cluster CarPlay stream active. |
| `carplay_hifi_touch` | `1` | `1` = enables High-Fidelity Touch on the main screen; `0` = keeps stock Low-Fidelity Touch. |
| `cluster_profile` | `auto` | Cluster geometry profile (`auto`, `cirocco`, `visteon`). `auto` probes NAC sources and falls back to `cirocco` (`visteon` currently mirrors `cirocco` pending vehicle calibration). |
| `safe_area_full` | *(commented: `200,130,600,346`)* | Optional override (`x,y,w,h` in `800×480` source coordinates) for the *Navigation / Full* view `safeArea`. Defaults shown are Cirocco's built-in values. |
| `safe_area_personal` | *(commented: `140,100,520,312`)* | Optional override (`x,y,w,h` in `800×480` source coordinates) for the *Personal* view `safeArea`. Defaults shown are Cirocco's built-in values. |
| `safe_area_popup` | *(commented: `204,150,392,255`)* | Optional override (`x,y,w,h` in `800×480` source coordinates) for the *Popup* view `safeArea`. Defaults shown are Cirocco's built-in values. |
| `carplay_cluster_url` | `maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=user&showCompass=user` | CarPlay URL for the *Navigation* (full) cluster view when `tbt_enabled=1` (defaults to map-only `/map` since native TBT handles maneuvers). Path: `maps:/car/instrumentcluster` (map + maneuver cards) or `maps:/car/instrumentcluster/map` (map only). Query options: `showETA=yes\|no\|user`, `showSpeedLimit=yes\|no\|user`, `showCompass=yes\|no\|user`, `maneuverLayout=rightAligned\|leftAligned\|topAligned`. |
| `carplay_cluster_url_notbt` | `maps:/car/instrumentcluster?showETA=no&showSpeedLimit=user&showCompass=user&maneuverLayout=rightAligned` | CarPlay URL for the *Navigation* (full) cluster view when `tbt_enabled=0` (defaults to CarPlay maneuver cards on the right). Uses the same path and query options as `carplay_cluster_url`. |
| `carplay_personal_cluster_url` | `maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=no&showCompass=no` | CarPlay URL for the *Personal* and *Popup* (reduced) cluster views. Uses the same path and query options as `carplay_cluster_url`. |
| `tbt_enabled` | `1` | Applies **only** to the *Navigation / Full* view (`1` = enables native Turn-by-Turn maneuver instructions; `0` = disables them in *Navigation / Full* view and switches CarPlay to `carplay_cluster_url_notbt`). All other views (*Personal*, *Popup*, *Driving / Dials*) **always** keep native Turn-by-Turn enabled. |
| `tbt_eta_enabled` | `1` | `1` = displays ETA and remaining distance to destination on the cluster (remains active even when `tbt_enabled=0`). |
| `tbt_min_interval_ms` | `200` | Minimum interval in milliseconds between Turn-by-Turn updates sent to the cluster. |

---

## Français

### Résumé exécutif

**Better i-Cockpit CarPlay** débloque le **véritable CarPlay double écran** et le **Turn-by-Turn (TBT) natif** sur **Continental NAC Wave 4** (idéal en complément d'[`extended_carplay`](../extended_carplay/README.md) pour profiter du plein écran `1920×720` sur l'écran central). Votre iPhone projette un second flux CarPlay dédié directement dans le **combiné i-Cockpit** tout en conservant CarPlay sur l'écran principal.

- **Pipeline 100 % accéléré en hardware :** le décodage vidéo multiflux H.264 tourne simultanément sur **deux instances matérielles du VPU i.MX6** (`libvpu.so.4`), couplé à un déchiffrement temps réel (`AES-128-CTR` / `ChaCha20-Poly1305`) et à une **architecture zero-copy DMA → Vivante GLES2 (`glTexDirectVIVMap`)** vers `/dev/fb2`. Zéro décodage CPU, zéro copie mémoire superflue, **latence ultra-faible (Low Latency)**.
- **Fluide à mort — la limite de FPS, c'est votre téléphone :** grâce à cette chaîne 100 % matérielle et zero-copy, l'affichage est d'une fluidité exemplaire (jusqu'à **60 FPS** sur l'écran central et configurable jusqu'à **60 FPS** sur le combiné).
- **Réactif au setup du i-Cockpit :** s'adapte en temps réel aux vues du combiné (*Navigation / Full*, *Personnel*, *Popup*, *Conduite / Cadrans*), gère les `viewAreas` / `safeArea` autour des encoches et compteurs, et masque automatiquement le second flux (`hideUI`) en vue *Cadrans* hors manœuvre imminente (`<= 200 m`) pour vous laisser la vue 3D d'origine.
- **Turn-by-Turn (TBT) du i-Cockpit géré nativement :** pont complet iAP2 `RouteGuidance` vers `ExportController` (`InfoNavMsg`, `NavNomRueMsg`, `NavZoomMsg`) — flèches de manœuvre, distances, noms de rues, popups, heure d'arrivée (ETA) et distance restante s'affichent dans le combiné exactement comme le GPS TomTom d'origine.
- **Aucun binaire stock modifié sur disque :** tous les hooks sont chargés en mémoire ; le preflight vérifie la compatibilité avant déploiement et le rollback supprime proprement le module pour tout remettre à l'état d'origine (**100 % réversible**).

### Derniers changements

> **Dernière mise à jour :** 24/12/2026
>
> **Derniers changements :** amélioration du guidage Turn-by-Turn sur le combiné (noms de rues préfixés par le numéro de route, flèches et angles de sortie plus précis pour les ronds-points, demi-tours et virages serrés, effacement propre à l'arrivée ou à l'arrêt du guidage), ajustement du cadrage en vues *Personnel* et *Popup*, masquage automatique de la carte en vue *Cadrans* hors manœuvre imminente, tactile haute précision avec réactivité améliorée et journalisation par défaut allégée (`INFO`).

### Captures d'écran

Photos prises dans un vrai NAC Wave 4 (combiné i-Cockpit Cirocco) :

![Better i-Cockpit CarPlay vue Navigation dans un vrai NAC Wave 4](../screenshots/better-icockpit-cp-gmap2.jpg)

![Better i-Cockpit CarPlay vue Personnel dans un vrai NAC Wave 4](../screenshots/better-icockpit-cp-gmap1.jpg)

![Better i-Cockpit CarPlay vue Popup dans un vrai NAC Wave 4](../screenshots/better-icockpit-cp-gmap-popup.jpg)

- [screenshots/better-icockpit-cp-gmap2.jpg](../screenshots/better-icockpit-cp-gmap2.jpg) — vue *Navigation* (plein écran) sur le combiné avec carte CarPlay, flèche Turn-by-Turn native, nom de rue et ETA.
- [screenshots/better-icockpit-cp-gmap1.jpg](../screenshots/better-icockpit-cp-gmap1.jpg) — vue *Personnel* avec carte CarPlay dans le cadran droit et manœuvre Turn-by-Turn native.
- [screenshots/better-icockpit-cp-gmap-popup.jpg](../screenshots/better-icockpit-cp-gmap-popup.jpg) — vue *Popup* avec carte CarPlay et manœuvre Turn-by-Turn native aux côtés de la vue conduite 3D.
- Voir la [galerie de captures](../screenshots/) partagée.

### Ce qui change dans la voiture

- **CarPlay double écran (`MainScreen` + `AltScreen`) :** CarPlay s'affiche sur l'écran central (avec le **tactile haute précision**, et en plein écran `1920×720` s'il est associé à `extended_carplay`), tandis qu'un second flux CarPlay indépendant s'affiche en direct dans le combiné i-Cockpit (`/dev/fb2` / LVDS2).
- **Réaction instantanée aux vues i-Cockpit :** changer de mode au volant (*Navigation*, *Personnel*, *Popup*, *Conduite / Cadrans*) adapte immédiatement le cadrage et la `safeArea` CarPlay du combiné (ou restaure les cadrans 3D d'origine hors manœuvre imminente).
- **Guidage Turn-by-Turn natif :** les flèches de direction, distances, noms de rues, popups de guidage et l'ETA s'affichent nativement sur le combiné i-Cockpit.
- **Métadonnées média & pochettes :** les titres, artistes, albums et pochettes CarPlay remontent correctement sur le combiné.
- **Personnalisable sans redémarrer :** les URLs CarPlay du combiné (`showETA`, `showSpeedLimit`, `showCompass`, `maneuverLayout`) se règlent dans `/etc/better_icockpit_cp.conf` et s'appliquent dès le prochain branchement de l'iPhone.
- **Caméra de recul inchangée :** les caméras de stationnement et de recul conservent toujours la priorité sur l'affichage du combiné.

### Bon à savoir

- **Firmware cible :** vérifié exclusivement pour **`44.07.33.32_NAC-r0`**. Lancez toujours la vérification de compatibilité avant l'installation.
- **Compagnon requis (`extended_carplay`) :** [`extended_carplay`](../extended_carplay/README.md) est requis par `00_preflight_check.sh` (qui vérifie l'empreinte de `libCarPlayHMILib.so.1.0.0`) et permet de profiter du plein écran `1920×720` sur l'écran central. Le combiné i-Cockpit doit également avoir la sortie LVDS2 active (`ERG_OVIP_DBZ_BTEL_ATT_DG_ECRAN_SECOND_000`).
- **Compatibilité combiné (Cirocco uniquement testé) :** les tests et la calibration géométrique (*Full / Personnel / Popup*) ont été réalisés **exclusivement sur combiné Cirocco**. Le module **n'a pas été testé sur combiné Visteon** (le profil `visteon` reprend actuellement les valeurs Cirocco en attente de calibration sur véhicule).
- **Adaptateur CarPlay sans fil (Carlinkit) :** le double écran a été **testé avec succès sur un adaptateur Carlinkit 5.0 "2air"** avec le firmware **`2025.12.29.1746`**. **Impératif :** le mode **High Speed** doit être activé dans les réglages de l'adaptateur pour assurer la fluidité du double flux.
- **100 % réversible :** aucune bibliothèque système sur `/usr` n'est modifiée sur disque ; le rollback supprime tous les fichiers du module et restaure la configuration d'origine.

### Installation

Le module s'installe depuis un ordinateur connecté au même réseau que le NAC. Il suffit de copier le dossier du module sur le NAC avec un client de transfert de fichiers, puis d'exécuter les scripts fournis dans l'ordre.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Le premier script vérifie que le firmware est bien `44.07.33.32_NAC-r0` avant toute modification.

#### 1. Copier le dossier `better_icockpit_cp` sur le NAC (SCP/SFTP)

1. Récupérez le projet sur votre ordinateur : soit **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, soit clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Gardez le dossier `better_icockpit_cp` et son sous-dossier `scripts` ensemble.
2. Installez et ouvrez [WinSCP](https://winscp.net/) (gratuit, Windows). Sous macOS ou Linux, utilisez FileZilla ou la commande `scp`.
3. Créez une session avec :
   - **Protocole de fichier :** `SCP` (ou `SFTP`)
   - **Nom d'hôte :** l'adresse IP de votre NAC (normalement `192.168.4.2`)
   - **Numéro de port :** `22`
   - **Nom d'utilisateur :** `root`
   - **Mot de passe :** le mot de passe root de votre NAC
4. Cliquez sur **Connexion** et acceptez la clé d'hôte si demandé.
5. À droite (le NAC), ouvrez `/tmp`. À gauche (votre ordinateur), ouvrez le dossier du projet, puis faites glisser le dossier `better_icockpit_cp` dans `/tmp`. Vous devez voir `/tmp/better_icockpit_cp/scripts/` sur le NAC.
   - Équivalent en ligne de commande : `scp -r better_icockpit_cp root@192.168.4.2:/tmp/`

#### 2. Ouvrir un terminal sur le NAC

Dans WinSCP, utilisez **Commandes → Ouvrir un terminal** (ou `Ctrl+T` puis acceptez PuTTY), ou connectez-vous avec n'importe quel client SSH sur `root@192.168.4.2`.

#### 3. Exécuter les étapes d'installation dans l'ordre

```sh
cd /tmp/better_icockpit_cp/scripts
chmod +x *
```

Puis exécutez les scripts un par un (aucun script de sauvegarde manuelle n'est nécessaire car aucun binaire du firmware n'est patché sur disque) :

1. **Vérification de compatibilité (lecture seule) :**
   ```sh
   ./00_preflight_check.sh
   ```
   Ne continuez que si la vérification de compatibilité réussit.
2. **Installation :** déploie le démon, les hooks, la configuration (`/etc/better_icockpit_cp.conf`) et le service systemd :
   ```sh
   ./02_apply_better_icockpit_cp.sh
   ```
3. **Redémarrer le NAC :**
   ```sh
   reboot
   ```
   La connexion SSH se ferme, c'est normal.

Après le redémarrage, branchez un iPhone (ou un Carlinkit 5.0 "2air" avec le mode **High Speed** activé) et lancez CarPlay, puis vérifiez :
- CarPlay s'affiche de façon fluide à la fois sur l'écran central `1920×720` et sur le combiné i-Cockpit.
- Le changement de vue au volant (*Navigation*, *Personnel*, *Cadrans*) adapte immédiatement l'affichage sur le combiné.
- Un guidage actif affiche nativement les instructions Turn-by-Turn et l'ETA sur le combiné.
- Les journaux sont consultables dans `/tmp/better_icockpit_cp.log` (ou exportables via `./03_diag_snapshot.sh`).

> [!NOTE]
> `/tmp` est vidé lorsque le NAC redémarre. Si vous devez faire un rollback plus tard, copiez d'abord de nouveau le dossier `better_icockpit_cp` dans `/tmp` avec WinSCP.

#### Rollback (annuler toute l'installation)

Copiez de nouveau le dossier `better_icockpit_cp` dans `/tmp` si nécessaire (voir étape 1), puis exécutez :

```sh
cd /tmp/better_icockpit_cp/scripts
chmod +x *
./99_rollback.sh
reboot
```

Le script supprime tous les fichiers, services et drop-ins systemd du module, puis régénère les fichiers d'origine `/etc/windowmanager.conf` et `/etc/wayland/compositor.conf` du firmware `44.07.33.32_NAC-r0`.

### Configuration (`/etc/better_icockpit_cp.conf`)

Tous les réglages sont centralisés dans `/etc/better_icockpit_cp.conf`. Les modifications sur `carplay_cluster_url`, `carplay_cluster_url_notbt`, `carplay_personal_cluster_url`, `safe_area_*`, `tbt_enabled` et `tbt_eta_enabled` sont prises en compte en débranchant puis rebranchant simplement l'iPhone (sans reboot) ; les autres paramètres s'appliquent après redémarrage du service (`systemctl restart better-icockpit-cp.service`) ou reboot.

| Paramètre | Défaut | Description |
|---|---|---|
| `log_level` | `2` | Niveau de détail des journaux : `0` = ERROR, `1` = WARN, `2` = INFO, `3` = DEBUG. |
| `log_max_kb` | `512` | Taille maximale en Ko (minimum `16`) avant rotation `.1`, appliquée aux journaux du module (`/tmp/better_icockpit_cp.log`, `/tmp/better_icockpit_hook.log`, `/tmp/better_icockpit_navhook.log`). |
| `cluster_max_fps` | `30` | Fréquence maximale déclarée à CarPlay pour le flux du combiné (`10`–`60` FPS). |
| `cluster_hide_when_inactive` | `1` | `1` = masque le second écran CarPlay en vue *Conduite / Cadrans* hors manœuvre imminente (`<= 200 m`) pour retrouver la vue 3D d'origine ; `0` = laisse toujours le second écran CarPlay actif. |
| `carplay_hifi_touch` | `1` | `1` = active le tactile haute précision sur l'écran central ; `0` = conserve le mode tactile d'origine. |
| `cluster_profile` | `auto` | Profil de géométrie du combiné (`auto`, `cirocco`, `visteon`). `auto` interroge le NAC puis retombe sur `cirocco` (`visteon` reprend actuellement les valeurs `cirocco` en attente de calibration sur véhicule). |
| `safe_area_full` | *(commenté : `200,130,600,346`)* | Surcharge optionnelle (`x,y,w,h` en repère source `800×480`) de la `safeArea` en vue *Navigation / Full*. Les valeurs indiquées sont les défauts Cirocco. |
| `safe_area_personal` | *(commenté : `140,100,520,312`)* | Surcharge optionnelle (`x,y,w,h` en repère source `800×480`) de la `safeArea` en vue *Personnel*. Les valeurs indiquées sont les défauts Cirocco. |
| `safe_area_popup` | *(commenté : `204,150,392,255`)* | Surcharge optionnelle (`x,y,w,h` en repère source `800×480`) de la `safeArea` en vue *Popup*. Les valeurs indiquées sont les défauts Cirocco. |
| `carplay_cluster_url` | `maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=user&showCompass=user` | URL CarPlay utilisée en vue *Navigation* (plein écran) lorsque `tbt_enabled=1` (carte seule `/map` par défaut car le TBT natif gère les manœuvres). Chemin : `maps:/car/instrumentcluster` (carte + manœuvres) ou `maps:/car/instrumentcluster/map` (carte seule). Paramètres : `showETA=yes\|no\|user`, `showSpeedLimit=yes\|no\|user`, `showCompass=yes\|no\|user`, `maneuverLayout=rightAligned\|leftAligned\|topAligned`. |
| `carplay_cluster_url_notbt` | `maps:/car/instrumentcluster?showETA=no&showSpeedLimit=user&showCompass=user&maneuverLayout=rightAligned` | URL CarPlay utilisée en vue *Navigation* (plein écran) lorsque `tbt_enabled=0` (manœuvres CarPlay à droite par défaut). Accepte les mêmes chemins et paramètres que `carplay_cluster_url`. |
| `carplay_personal_cluster_url` | `maps:/car/instrumentcluster/map?showETA=no&showSpeedLimit=no&showCompass=no` | URL CarPlay utilisée en vues *Personnel* et *Popup* (fenêtre réduite). Accepte les mêmes chemins et paramètres que `carplay_cluster_url`. |
| `tbt_enabled` | `1` | Ne concerne **que** la vue *Navigation / Full* (`1` = active les instructions Turn-by-Turn natives ; `0` = les désactive en vue *Navigation / Full* et bascule CarPlay sur `carplay_cluster_url_notbt`). Les autres vues (*Personnel*, *Popup*, *Conduite / Cadrans*) conservent **toujours** le Turn-by-Turn natif actif. |
| `tbt_eta_enabled` | `1` | `1` = affiche l'heure d'arrivée (ETA) et la distance restante jusqu'à destination (reste actif même si `tbt_enabled=0`). |
| `tbt_min_interval_ms` | `200` | Intervalle minimum en millisecondes entre deux rafraîchissements des trames Turn-by-Turn. |
