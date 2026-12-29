# New Radio Icons — French radio station logos for NAC Wave 4

> **English** · [Français](#français)

## English

### Executive summary

**New Radio Icons** gives your **Continental NAC Wave 4** **587 French radio station logos** for the radio screen. They cover the **94 stock French stations** plus many additional **DAB+ and FM stations**, including Lovely, Voltage, Antinéa Radio, France Maghreb 2, Radio Pitchoun, Radio Bonheur, FG Chic, Maxximum, Radio Monaco, Radio J, and more. Each station has a PNG and a TGA version in the exact size the radio screen already uses.

- **Stability:** logos are static image files copied to the radio logo folder. The original logos are backed up persistently, and rollback is a simple copy-back followed by a restart.
- **Performance:** no code runs on the NAC. Images use the exact size and format the radio interface already expects, so there is no extra decoding cost or slowdown.
- **No side effects:** only the station logo images for France are replaced. Radio reception, sound, navigation, phone, and cameras are untouched.

![New radio icons screenshot](../screenshots/new_radio_icons.jpeg)

### Latest changes

- **2026-12-29 — Türkiye (`TUR`):** 64 logo pairs: 15 firmware codes updated (5 of them now used by another station), 41 new codes from the FM-DX transmitter database. See [STATIONS_TUR.md](STATIONS_TUR.md).
- **2026-12-29 — Install scripts:** `scripts/install_logos.sh <COUNTRY>` and `scripts/rollback_logos.sh <COUNTRY>` on the NAC, and `scripts/deploy_logos.sh <COUNTRY>` to do everything from a computer in one command; each country's folder now comes with a `<COUNTRY>.sha256` checksum file.
- **2026-12-18 — DAB+ corrections:** adds MTI (`F83A`) and Radio Mega (`F8A8`) for Valence/Montélimar, updates Virgin Radio and Tsugi Radio logos, and fixes several incorrect station logo mappings.
- **2026-12-14 — First release:** adds 587 French radio logo pairs (94 stock stations plus many additional DAB+/FM stations), a browser preview, and a step-by-step installation guide.

### What you get

- **Final logos** ready to copy to the NAC, in PNG and TGA formats.
- **Browser preview** to check the logos before installing.
- **Install and rollback scripts** for one country at a time (`FRA`, `DEU`, `TUR`), with file checksums, a persistent backup and a check of the copy.
- **Verification tools** to check that every logo is present and valid.

### Screenshot

- [screenshots/new_radio_icons.jpeg](../screenshots/new_radio_icons.jpeg) — new radio logos displayed on the NAC radio screen (example: DAB Voltage).

### What changes in the car

- **More stations show their real logo** on the radio screen instead of a generic placeholder or missing image, in both FM and DAB+.
- **No menu changes:** the radio interface, presets, station list, and sound stay exactly as before.
- **Fully reversible:** restoring the backup and restarting the NAC brings back the original logos.

### Good to know

- **Target:** NAC Wave 4. The radio logo storage is read-only by default, so the logos are first copied to a temporary folder and then installed from the system terminal; the install script does both steps.
- **Reversibility:** original logos are saved during installation and can be restored at any time.

### Installation

The module only replaces image files. Two scripts do the work, for **one country at a time**: you name the country by its logo folder (`FRA` for France, `DEU` for Germany, `TUR` for Türkiye, see `stationLogos/`). Only that country's files are copied to the NAC, and only that country's logo folder is changed.

- `scripts/install_logos.sh <COUNTRY>` runs **on the NAC**. It checks the files against `stationLogos/<COUNTRY>.sha256`, checks free space, backs up the original logos once to `/Data/mnt-wt/radio_logos_backup/<COUNTRY>`, copies the new ones, checks the copy and sets the logo partition back to read-only.
- `scripts/rollback_logos.sh <COUNTRY>` runs **on the NAC** and restores the original logos.
- `scripts/deploy_logos.sh <COUNTRY>` runs **on your computer** (Linux, macOS, or Git Bash/WSL on Windows). It sends that one country's logos and the two scripts to the NAC and runs the installation, over a single SSH connection.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. Get the project first: **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Check the logos first in [preview.html](preview.html).

#### Option A — from a terminal on your computer (one command)

```sh
sh new_radio_icons/scripts/deploy_logos.sh --reboot FRA
```

Enter the NAC root password when asked. `--reboot` restarts the NAC at the end; leave it out to restart later yourself. Another address than `192.168.4.2`: add it at the end, e.g. `... FRA root@192.168.4.5`. To undo:

```sh
sh new_radio_icons/scripts/deploy_logos.sh --rollback --reboot FRA
```

#### Option B — with WinSCP (Windows)

1. Open [WinSCP](https://winscp.net/) with **File protocol** `SFTP` (recommended for many small files), **Host name** the NAC's address (normally `192.168.4.2`), **Port** `22`, **User name** `root` and your NAC root password.
2. On the right side (the NAC), open `/tmp` and create a folder `new_radio_icons` in it (`F7`), then open it.
3. On the left side (your computer), drag these four items into `/tmp/new_radio_icons`:
   - `new_radio_icons/stationLogos/FRA` (the folder)
   - `new_radio_icons/stationLogos/FRA.sha256`
   - `new_radio_icons/scripts/install_logos.sh`
   - `new_radio_icons/scripts/rollback_logos.sh`
4. Open a terminal (**Commands → Open Terminal**, or any SSH client to `root@192.168.4.2`) and run:
   ```sh
   sh /tmp/new_radio_icons/install_logos.sh --reboot FRA
   ```

The script stops, with nothing changed, if a file is missing or damaged. It then tells you which one.

To undo, copy `rollback_logos.sh` to `/tmp` again if needed (`/tmp` is emptied by every restart), then run:

```sh
sh /tmp/rollback_logos.sh --reboot FRA
```

The rollback puts the original logos back and removes the logos the module added, so the folder is exactly as the firmware shipped it. The backup stays in `/Data/mnt-wt/radio_logos_backup/FRA`.

> [!NOTE]
> Without the scripts, the same steps by hand: back up `/mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/` to `/Data/mnt-wt/radio_logos_backup/FRA/` (first time only), `mount -o remount,rw /mnt/mmc_ovip`, copy the files, `chmod 0644`, `sync`, `mount -o remount,ro /mnt/mmc_ovip`, `reboot`.

### Documentation

- [preview.html](preview.html) — browser preview of all logos.
- Germany: [STATIONS_DEU.md](STATIONS_DEU.md) (station list) and [preview_DEU.html](preview_DEU.html).
- Türkiye: [STATIONS_TUR.md](STATIONS_TUR.md) (station list) and [preview_TUR.html](preview_TUR.html).

---

## Français

### Résumé exécutif

**New Radio Icons** fournit à votre **Continental NAC Wave 4** **587 logos de radios françaises** pour l'écran radio. Ils couvrent les **94 stations françaises d'origine** ainsi que de nombreuses **stations DAB+ et FM supplémentaires**, dont Lovely, Voltage, Antinéa Radio, France Maghreb 2, Radio Pitchoun, Radio Bonheur, FG Chic, Maxximum, Radio Monaco, Radio J, etc. Chaque station dispose d'une version PNG et d'une version TGA exactement au format déjà utilisé par l'écran radio.

- **Stabilité :** les logos sont des fichiers image statiques copiés dans le dossier des logos radio. Les logos d'origine sont sauvegardés de façon persistante, et le rollback consiste simplement à les recopier puis à redémarrer.
- **Performance :** aucun code ne s'exécute sur le NAC. Les images ont exactement la taille et le format déjà attendus par l'interface radio, donc aucun coût de décodage supplémentaire ni ralentissement.
- **Absence d'effets de bord :** seules les images des logos des stations françaises sont remplacées. La réception radio, le son, la navigation, le téléphone et les caméras ne sont pas touchés.

![Capture nouveaux logos radio](../screenshots/new_radio_icons.jpeg)

### Derniers changements

- **29/12/2026 — Turquie (`TUR`) :** 64 paires de logos : 15 codes du firmware mis à jour (dont 5 désormais utilisés par une autre station), 41 nouveaux codes issus de la base d'émetteurs FM-DX. Voir [STATIONS_TUR.md](STATIONS_TUR.md).
- **29/12/2026 — Scripts d'installation :** `scripts/install_logos.sh <PAYS>` et `scripts/rollback_logos.sh <PAYS>` sur le NAC, et `scripts/deploy_logos.sh <PAYS>` pour tout faire depuis un ordinateur en une commande ; chaque dossier de pays est accompagné d'un fichier de sommes de contrôle `<PAYS>.sha256`.
- **18/12/2026 — Corrections DAB+ :** ajout de MTI (`F83A`) et Radio Mega (`F8A8`) pour Valence/Montélimar, mise à jour des logos Virgin Radio et Tsugi Radio, et correction de plusieurs associations de logos erronées.
- **14/12/2026 — Première version :** ajout de 587 paires de logos radio françaises (94 stations d'origine et de nombreuses stations DAB+/FM supplémentaires), d'un aperçu dans le navigateur et d'un guide d'installation pas-à-pas.

### Ce que vous obtenez

- **Les logos finaux** prêts à copier sur le NAC, aux formats PNG et TGA.
- **Un aperçu navigateur** pour vérifier les logos avant l'installation.
- **Des scripts d'installation et de rollback** pour un pays à la fois (`FRA`, `DEU`, `TUR`), avec sommes de contrôle des fichiers, sauvegarde persistante et vérification de la copie.
- **Des outils de vérification** pour contrôler que chaque logo est présent et valide.

### Capture d'écran

- [screenshots/new_radio_icons.jpeg](../screenshots/new_radio_icons.jpeg) — nouveaux logos radio affichés sur l'écran radio du NAC (exemple : DAB Voltage).

### Ce qui change dans la voiture

- **Davantage de stations affichent leur vrai logo** sur l'écran radio au lieu d'une image générique ou manquante, en FM comme en DAB+.
- **Aucun changement de menu :** l'interface radio, les préréglages, la liste des stations et le son restent exactement comme avant.
- **Entièrement réversible :** restaurer la sauvegarde puis redémarrer le NAC remet les logos d'origine.

### Bon à savoir

- **Cible :** NAC Wave 4. Le stockage des logos radio est en lecture seule par défaut, les logos sont donc d'abord copiés dans un dossier temporaire puis installés depuis le terminal du système ; le script d'installation fait les deux étapes.
- **Réversibilité :** les logos d'origine sont sauvegardés à l'installation et peuvent être restaurés à tout moment.

### Installation

Le module remplace uniquement des fichiers image. Deux scripts s'en chargent, **pour un seul pays à la fois** : le pays est désigné par le nom de son dossier de logos (`FRA` pour la France, `DEU` pour l'Allemagne, `TUR` pour la Turquie, voir `stationLogos/`). Seuls les fichiers de ce pays sont copiés sur le NAC, et seul le dossier de logos de ce pays est modifié.

- `scripts/install_logos.sh <PAYS>` s'exécute **sur le NAC**. Il vérifie les fichiers avec `stationLogos/<PAYS>.sha256`, contrôle l'espace libre, sauvegarde une fois les logos d'origine dans `/Data/mnt-wt/radio_logos_backup/<PAYS>`, copie les nouveaux, vérifie la copie et repasse la partition des logos en lecture seule.
- `scripts/rollback_logos.sh <PAYS>` s'exécute **sur le NAC** et restaure les logos d'origine.
- `scripts/deploy_logos.sh <PAYS>` s'exécute **sur votre ordinateur** (Linux, macOS, ou Git Bash/WSL sous Windows). Il envoie au NAC les logos de ce seul pays et les deux scripts, puis lance l'installation, en une seule connexion SSH.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Récupérez d'abord le projet : **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, ou `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Vérifiez d'abord les logos dans [preview.html](preview.html).

#### Option A — depuis un terminal sur votre ordinateur (une seule commande)

```sh
sh new_radio_icons/scripts/deploy_logos.sh --reboot FRA
```

Saisissez le mot de passe root du NAC quand il est demandé. `--reboot` redémarre le NAC à la fin ; sans lui, redémarrez plus tard vous-même. Autre adresse que `192.168.4.2` : ajoutez-la à la fin, par ex. `... FRA root@192.168.4.5`. Pour annuler :

```sh
sh new_radio_icons/scripts/deploy_logos.sh --rollback --reboot FRA
```

#### Option B — avec WinSCP (Windows)

1. Ouvrez [WinSCP](https://winscp.net/) avec **Protocole de fichier** `SFTP` (recommandé pour de nombreux petits fichiers), **Nom d'hôte** l'adresse du NAC (normalement `192.168.4.2`), **Port** `22`, **Nom d'utilisateur** `root` et le mot de passe root du NAC.
2. À droite (le NAC), ouvrez `/tmp`, créez-y un dossier `new_radio_icons` (`F7`), puis ouvrez-le.
3. À gauche (votre ordinateur), faites glisser ces quatre éléments dans `/tmp/new_radio_icons` :
   - `new_radio_icons/stationLogos/FRA` (le dossier)
   - `new_radio_icons/stationLogos/FRA.sha256`
   - `new_radio_icons/scripts/install_logos.sh`
   - `new_radio_icons/scripts/rollback_logos.sh`
4. Ouvrez un terminal (**Commandes → Ouvrir un terminal**, ou n'importe quel client SSH sur `root@192.168.4.2`) et lancez :
   ```sh
   sh /tmp/new_radio_icons/install_logos.sh --reboot FRA
   ```

Le script s'arrête sans rien modifier si un fichier manque ou est abîmé, et indique lequel.

Pour annuler, recopiez si besoin `rollback_logos.sh` dans `/tmp` (`/tmp` est vidé à chaque redémarrage), puis lancez :

```sh
sh /tmp/rollback_logos.sh --reboot FRA
```

Le rollback remet les logos d'origine et supprime les logos ajoutés par le module : le dossier redevient exactement celui livré avec le firmware. La sauvegarde reste dans `/Data/mnt-wt/radio_logos_backup/FRA`.

> [!NOTE]
> Sans les scripts, les mêmes étapes à la main : sauvegarder `/mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/` dans `/Data/mnt-wt/radio_logos_backup/FRA/` (la première fois uniquement), `mount -o remount,rw /mnt/mmc_ovip`, copier les fichiers, `chmod 0644`, `sync`, `mount -o remount,ro /mnt/mmc_ovip`, `reboot`.

### Documentation

- [preview.html](preview.html) — aperçu navigateur de tous les logos.
- Allemagne : [STATIONS_DEU.md](STATIONS_DEU.md) (liste des stations) et [preview_DEU.html](preview_DEU.html).
- Turquie : [STATIONS_TUR.md](STATIONS_TUR.md) (liste des stations) et [preview_TUR.html](preview_TUR.html).
