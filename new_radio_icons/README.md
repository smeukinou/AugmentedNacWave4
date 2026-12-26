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

- **2026-12-26 — Dark-zone readability & standalone build:** transparent logos with dark/black areas are now automatically placed on a rounded **Graphite Dark Glass** tile (`#4B5563` → `#334155` with a subtle border) so they remain clearly readable on the NAC's dark background without using a white background (opaque and already high-contrast logos are unchanged). `PI_Code_List.csv` is also now bundled directly in `new_radio_icons/` so the scripts run without `extracted_firmware/`.
- **2026-12-18 — DAB+ corrections:** adds MTI (`F83A`) and Radio Mega (`F8A8`) for Valence/Montélimar, updates Virgin Radio and Tsugi Radio logos, and fixes several incorrect station logo mappings.
- **2026-12-14 — First release:** adds 587 French radio logo pairs (94 stock stations plus many additional DAB+/FM stations), a browser preview, and a step-by-step installation guide.

### What you get

- **Final logos** ready to copy to the NAC, in PNG and TGA formats.
- **Browser preview** to check the logos before installing.
- **Step-by-step deployment guide** for transferring the files and installing them safely.
- **Verification tools** to check that every logo is present and valid.

### Screenshot

- [screenshots/new_radio_icons.jpeg](../screenshots/new_radio_icons.jpeg) — new radio logos displayed on the NAC radio screen (example: DAB Voltage).

### What changes in the car

- **More stations show their real logo** on the radio screen instead of a generic placeholder or missing image, in both FM and DAB+.
- **No menu changes:** the radio interface, presets, station list, and sound stay exactly as before.
- **Fully reversible:** restoring the backup and restarting the NAC brings back the original logos.

### Good to know

- **Target:** NAC Wave 4. The radio logo storage is read-only by default, so the guide uses a simple two-step procedure: transfer the logos to a temporary folder, then install them from the system terminal.
- **Reversibility:** original logos are saved during installation and can be restored at any time.

### Installation

This module is a little different from the others: it only replaces image files, so there is no installation script to run. You copy the logo folder to the NAC with a file-transfer client, then run a few copy-paste commands in a terminal to back up the original logos and install the new ones.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. On the NAC, the radio logo storage is read-only by default, which is why the logos are first copied to `/tmp` and then installed from the terminal.

#### 1. Copy the `FRA` logo folder to the NAC (SCP/SFTP)

1. Get the project on your computer: either **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`.
2. Install and open [WinSCP](https://winscp.net/) (free, Windows). On macOS or Linux, use FileZilla or the `sftp`/`scp` command.
3. Create a session with:
   - **File protocol:** `SCP` (or `SFTP`, recommended for many small files)
   - **Host name:** the IP address of your NAC (normally `192.168.4.2`)
   - **Port number:** `22`
   - **User name:** `root`
   - **Password:** your NAC root password
4. Click **Login** and accept the host key if prompted.
5. On the right side (the NAC), open `/tmp`, create a `new_radio_icons` folder inside it (right-click → **New → Directory**, or `F7`), then open `/tmp/new_radio_icons`.
6. On the left side (your computer), open `new_radio_icons/stationLogos/`, then drag and drop the `FRA` folder into `/tmp/new_radio_icons` on the right. You should end up with `/tmp/new_radio_icons/FRA/` containing 1174 files (587 `.png` + 587 `.tga`).
   - Command-line equivalent:
     ```sh
     ssh root@192.168.4.2 "mkdir -p /tmp/new_radio_icons"
     scp -r new_radio_icons/stationLogos/FRA root@192.168.4.2:/tmp/new_radio_icons/
     ```

#### 2. Open a terminal on the NAC

In WinSCP, use **Commands → Open Terminal** (or `Ctrl+T` and accept PuTTY), or connect with any SSH client to `root@192.168.4.2`.

#### 3. Back up the original logos and install the new ones

Copy-paste these commands in order:

```sh
# 1. Check that all 1174 files arrived (expected result: 1174)
ls -1 /tmp/new_radio_icons/FRA | wc -l

# 2. Persistently back up the original logos (first installation only)
if [ ! -d /Data/mnt-wt/radio_logos_backup/FRA ]; then
    mkdir -p /Data/mnt-wt/radio_logos_backup/FRA
    cp -a /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/* /Data/mnt-wt/radio_logos_backup/FRA/
fi

# 3. Make the logo partition writable
mount -o remount,rw /mnt/mmc_ovip

# 4. Copy the new logos and set their permissions
cp -f /tmp/new_radio_icons/FRA/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/
chmod 0644 /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/*

# 5. Synchronise and set the partition back to read-only
sync
mount -o remount,ro /mnt/mmc_ovip

# 6. Clean up the temporary folder
rm -rf /tmp/new_radio_icons
```

#### 4. Restart the NAC

```sh
reboot
```

The SSH connection closes; this is normal. After the restart, select a few FM and DAB+ stations on the radio screen to check that their new logos appear.

> [!NOTE]
> `/tmp` is cleared when the NAC restarts. The backup of the original logos stays in `/Data/mnt-wt/radio_logos_backup/FRA`.

#### Rollback (restore the original logos)

Copy-paste these commands, then the NAC restarts automatically:

```sh
mount -o remount,rw /mnt/mmc_ovip
cp -f /Data/mnt-wt/radio_logos_backup/FRA/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/
chmod 0644 /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/*
sync
mount -o remount,ro /mnt/mmc_ovip
reboot
```

### Documentation

- [preview.html](preview.html) — browser preview of all logos.

---

## Français

### Résumé exécutif

**New Radio Icons** fournit à votre **Continental NAC Wave 4** **587 logos de radios françaises** pour l'écran radio. Ils couvrent les **94 stations françaises d'origine** ainsi que de nombreuses **stations DAB+ et FM supplémentaires**, dont Lovely, Voltage, Antinéa Radio, France Maghreb 2, Radio Pitchoun, Radio Bonheur, FG Chic, Maxximum, Radio Monaco, Radio J, etc. Chaque station dispose d'une version PNG et d'une version TGA exactement au format déjà utilisé par l'écran radio.

- **Stabilité :** les logos sont des fichiers image statiques copiés dans le dossier des logos radio. Les logos d'origine sont sauvegardés de façon persistante, et le rollback consiste simplement à les recopier puis à redémarrer.
- **Performance :** aucun code ne s'exécute sur le NAC. Les images ont exactement la taille et le format déjà attendus par l'interface radio, donc aucun coût de décodage supplémentaire ni ralentissement.
- **Absence d'effets de bord :** seules les images des logos des stations françaises sont remplacées. La réception radio, le son, la navigation, le téléphone et les caméras ne sont pas touchés.

![Capture nouveaux logos radio](../screenshots/new_radio_icons.jpeg)

### Derniers changements

- **26/12/2026 — Lisibilité sur fond sombre & autonomie des scripts :** les logos transparents contenant des zones noires/sombres sont désormais placés automatiquement sur une tuile arrondie **Graphite Dark Glass** (`#4B5563` → `#334155` avec fin liseré) pour rester parfaitement lisibles sur le fond noir du NAC sans recourir à un fond blanc (les logos opaques et ceux déjà contrastés restent inchangés). `PI_Code_List.csv` est également intégré directement dans `new_radio_icons/` afin que les scripts fonctionnent sans `extracted_firmware/`.
- **18/12/2026 — Corrections DAB+ :** ajout de MTI (`F83A`) et Radio Mega (`F8A8`) pour Valence/Montélimar, mise à jour des logos Virgin Radio et Tsugi Radio, et correction de plusieurs associations de logos erronées.
- **14/12/2026 — Première version :** ajout de 587 paires de logos radio françaises (94 stations d'origine et de nombreuses stations DAB+/FM supplémentaires), d'un aperçu dans le navigateur et d'un guide d'installation pas-à-pas.

### Ce que vous obtenez

- **Les logos finaux** prêts à copier sur le NAC, aux formats PNG et TGA.
- **Un aperçu navigateur** pour vérifier les logos avant l'installation.
- **Un guide de déploiement pas-à-pas** pour transférer les fichiers et les installer en toute sécurité.
- **Des outils de vérification** pour contrôler que chaque logo est présent et valide.

### Capture d'écran

- [screenshots/new_radio_icons.jpeg](../screenshots/new_radio_icons.jpeg) — nouveaux logos radio affichés sur l'écran radio du NAC (exemple : DAB Voltage).

### Ce qui change dans la voiture

- **Davantage de stations affichent leur vrai logo** sur l'écran radio au lieu d'une image générique ou manquante, en FM comme en DAB+.
- **Aucun changement de menu :** l'interface radio, les préréglages, la liste des stations et le son restent exactement comme avant.
- **Entièrement réversible :** restaurer la sauvegarde puis redémarrer le NAC remet les logos d'origine.

### Bon à savoir

- **Cible :** NAC Wave 4. Le stockage des logos radio est en lecture seule par défaut, c'est pourquoi le guide utilise une procédure simple en deux étapes : transférer les logos dans un dossier temporaire, puis les installer depuis le terminal du système.
- **Réversibilité :** les logos d'origine sont sauvegardés à l'installation et peuvent être restaurés à tout moment.

### Installation

Ce module est un peu différent des autres : il remplace uniquement des fichiers image, il n'y a donc aucun script d'installation à exécuter. Vous copiez le dossier des logos sur le NAC avec un client de transfert de fichiers, puis vous lancez quelques commandes à copier-coller dans un terminal pour sauvegarder les logos d'origine et installer les nouveaux.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Sur le NAC, le stockage des logos radio est en lecture seule par défaut ; c'est pourquoi les logos sont d'abord copiés dans `/tmp`, puis installés depuis le terminal.

#### 1. Copier le dossier de logos `FRA` sur le NAC (SCP/SFTP)

1. Récupérez le projet sur votre ordinateur : soit **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, soit clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`.
2. Installez et ouvrez [WinSCP](https://winscp.net/) (gratuit, Windows). Sous macOS ou Linux, utilisez FileZilla ou la commande `sftp`/`scp`.
3. Créez une session avec :
   - **Protocole de fichier :** `SCP` (ou `SFTP`, recommandé pour beaucoup de petits fichiers)
   - **Nom d'hôte :** l'adresse IP de votre NAC (normalement `192.168.4.2`)
   - **Numéro de port :** `22`
   - **Nom d'utilisateur :** `root`
   - **Mot de passe :** le mot de passe root de votre NAC
4. Cliquez sur **Connexion** et acceptez la clé d'hôte si demandé.
5. À droite (le NAC), ouvrez `/tmp`, créez un dossier `new_radio_icons` à l'intérieur (clic droit → **Nouveau → Répertoire**, ou `F7`), puis ouvrez `/tmp/new_radio_icons`.
6. À gauche (votre ordinateur), ouvrez `new_radio_icons/stationLogos/`, puis faites glisser le dossier `FRA` dans `/tmp/new_radio_icons` à droite. Vous devez obtenir `/tmp/new_radio_icons/FRA/` contenant 1174 fichiers (587 `.png` + 587 `.tga`).
   - Équivalent en ligne de commande :
     ```sh
     ssh root@192.168.4.2 "mkdir -p /tmp/new_radio_icons"
     scp -r new_radio_icons/stationLogos/FRA root@192.168.4.2:/tmp/new_radio_icons/
     ```

#### 2. Ouvrir un terminal sur le NAC

Dans WinSCP, utilisez **Commandes → Ouvrir un terminal** (ou `Ctrl+T` puis acceptez PuTTY), ou connectez-vous avec n'importe quel client SSH sur `root@192.168.4.2`.

#### 3. Sauvegarder les logos d'origine et installer les nouveaux

Copiez-collez ces commandes dans l'ordre :

```sh
# 1. Vérifier que les 1174 fichiers sont bien arrivés (résultat attendu : 1174)
ls -1 /tmp/new_radio_icons/FRA | wc -l

# 2. Sauvegarde persistante des logos d'origine (première installation uniquement)
if [ ! -d /Data/mnt-wt/radio_logos_backup/FRA ]; then
    mkdir -p /Data/mnt-wt/radio_logos_backup/FRA
    cp -a /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/* /Data/mnt-wt/radio_logos_backup/FRA/
fi

# 3. Remonter la partition des logos en écriture
mount -o remount,rw /mnt/mmc_ovip

# 4. Copier les nouveaux logos et appliquer les droits
cp -f /tmp/new_radio_icons/FRA/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/
chmod 0644 /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/*

# 5. Synchroniser et repasser la partition en lecture seule
sync
mount -o remount,ro /mnt/mmc_ovip

# 6. Nettoyer le dossier temporaire
rm -rf /tmp/new_radio_icons
```

#### 4. Redémarrer le NAC

```sh
reboot
```

La connexion SSH se ferme, c'est normal. Après le redémarrage, sélectionnez quelques stations FM et DAB+ sur l'écran radio pour vérifier que leurs nouveaux logos s'affichent.

> [!NOTE]
> `/tmp` est vidé lorsque le NAC redémarre. La sauvegarde des logos d'origine reste dans `/Data/mnt-wt/radio_logos_backup/FRA`.

#### Rollback (restaurer les logos d'origine)

Copiez-collez ces commandes, puis le NAC redémarre automatiquement :

```sh
mount -o remount,rw /mnt/mmc_ovip
cp -f /Data/mnt-wt/radio_logos_backup/FRA/* /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/
chmod 0644 /mnt/mmc_ovip/media/datastore/radio/stationLogos/FRA/*
sync
mount -o remount,ro /mnt/mmc_ovip
reboot
```

### Documentation

- [preview.html](preview.html) — aperçu navigateur de tous les logos.
