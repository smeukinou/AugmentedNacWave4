# Extended CarPlay — Full-screen CarPlay on NAC Wave4 (Peugeot 10" WHD)

> **English** · [Français](#français)

## English

### Executive summary

**Extended CarPlay** lets **Apple CarPlay fill the whole 10" Wide-HD screen** on a **Continental NAC Wave 4** instead of leaving the two climate sidebars visible on the left and right. You get a wider, more comfortable map and app view while CarPlay is displayed. The physical *Phone* button also opens the **CarPlay main page/dashboard** instead of forcing the phone app.

- **Stability:** the module checks compatibility before installation, keeps a persistent backup of the original state, and includes a complete rollback that restores the original display.
- **Performance:** CarPlay rendering stays native and fluid. No extra software or background service is added.
- **No side effects:** the sidebars are hidden only while CarPlay is active. HD navigation, parking cameras, Android Auto, the browser, and the rest of the system keep their normal behaviour.

![Extended CarPlay screenshot](../screenshots/extended_carplay.jpeg)

### Latest changes

> **Last updated:** 2026-12-19
>
> **Latest changes:** added support for firmware **`42.03.33.42_NAC-r0`** alongside `44.07.33.32_NAC-r0`. The scripts detect the firmware profile automatically from the system libraries and apply the matching offsets, so the same installation procedure works on both versions.

### What changes in the car

- **Full-screen CarPlay:** the two climate sidebars disappear while CarPlay is shown, so CarPlay uses the entire 1920×720 display. The image keeps correct proportions.
- **Phone button:** with CarPlay active, pressing the physical *Phone* key takes you to the CarPlay home/dashboard instead of the phone app. You can still reach the phone app from CarPlay as usual.
- **Climate controls:** the physical *Climate* button on the piano keys or the Peugeot icon in CarPlay brings you back to the NAC interface whenever you need the climate screen.
- **Everything else unchanged:** HD navigation, parking cameras, Android Auto, the browser, and other functions continue to work normally.
- **Fully reversible:** rollback restores the original screen layout and button behaviour.

### Screenshot & video

- [screenshots/extended_carplay.jpeg](../screenshots/extended_carplay.jpeg) — full-screen CarPlay on the 10" Wide-HD display.
- [screenshots/extended-carplay2.mov](../screenshots/extended-carplay2.mov) — demo video of full-screen CarPlay on the 10" Wide-HD display.

### Good to know

- **Target firmware:** verified for **`44.07.33.32_NAC-r0`** and **`42.03.33.42_NAC-r0`**. Run the compatibility check before installation.
- **10" Wide-HD display:** this module is designed for Peugeot 10" Wide-HD screens where CarPlay normally leaves climate sidebars visible.
- **Reversibility:** all changes can be undone at any time from the backup created during installation.

### Installation

The module is installed from a computer connected to the same network as the NAC. You only need to copy the module folder to the NAC with a file-transfer client, then run the provided scripts in order.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. The first script checks that the firmware is one of the supported versions (`44.07.33.32_NAC-r0` or `42.03.33.42_NAC-r0`) before changing anything.

#### 1. Copy the `extended_carplay` folder to the NAC (SCP/SFTP)

1. Get the project on your computer: either **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Keep the `extended_carplay` folder and its `scripts` subfolder together.
2. Install and open [WinSCP](https://winscp.net/) (free, Windows). On macOS or Linux, use FileZilla or the `scp` command.
3. Create a session with:
   - **File protocol:** `SCP` (or `SFTP`)
   - **Host name:** the IP address of your NAC (normally `192.168.4.2`)
   - **Port number:** `22`
   - **User name:** `root`
   - **Password:** your NAC root password
4. Click **Login** and accept the host key if prompted.
5. On the right side (the NAC), open `/tmp`. On the left side (your computer), open the project folder, then drag and drop the `extended_carplay` folder into `/tmp`. You should see `/tmp/extended_carplay/scripts/` on the NAC.
   - Command-line equivalent: `scp -r extended_carplay root@192.168.4.2:/tmp/`

#### 2. Open a terminal on the NAC

In WinSCP, use **Commands → Open Terminal** (or `Ctrl+T` and accept PuTTY), or connect with any SSH client to `root@192.168.4.2`.

#### 3. Run the installation steps in order

```sh
cd /tmp/extended_carplay/scripts
chmod +x *
```

Then run the scripts one by one:

1. **Compatibility check (read-only):**
   ```sh
   ./00_preflight_check.sh
   ```
   Continue only if the last line is `PREFLIGHT OK`.
2. **Backup:** saves the original files in `/Data/mnt-wt/extended_carplay_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation:** applies the changes:
   ```sh
   ./02_apply_extended_carplay.sh
   ```
   Wait for `Patchs appliqués avec succès` and the expected SHA-256 values.
4. **Restart the NAC:**
   ```sh
   reboot
   ```
   The SSH connection closes; this is normal.

After the restart, connect an iPhone and start CarPlay, then check:
- CarPlay fills the whole 10" screen, edge to edge, with round icons.
- Touch responds on the left dock and the right edge of the screen.
- The physical *Climate* button opens the climate screen.
- The physical *Phone* button opens the CarPlay home/dashboard.
- Leaving CarPlay brings both climate sidebars back normally.

> [!NOTE]
> `/tmp` is cleared when the NAC restarts. If you need to roll back later, copy the module folder to `/tmp` again with WinSCP first; the backup itself stays in `/Data/mnt-wt/extended_carplay_backup`.

#### Rollback (undo everything)

Copy the module folder to `/tmp` again if needed (see step 1), then run:

```sh
cd /tmp/extended_carplay/scripts
chmod +x *
./99_rollback.sh
reboot
```

### Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — technical analysis for advanced users (French).
- [ICOCKPIT_CLUSTER_VIDEO.md](ICOCKPIT_CLUSTER_VIDEO.md) — notes on the i-Cockpit cluster video behaviour (French).

---

## Français

### Résumé exécutif

**Extended CarPlay** permet à **Apple CarPlay d'occuper tout l'écran 10" Wide-HD** sur un **Continental NAC Wave 4**, au lieu de laisser visibles les deux bandeaux de climatisation à gauche et à droite. Vous gagnez une carte et des applications plus larges et plus confortables pendant l'affichage de CarPlay. Le bouton physique *Téléphone* ouvre également la **page principale / le tableau de bord CarPlay** au lieu de forcer l'application téléphone.

- **Stabilité :** le module vérifie la compatibilité avant l'installation, conserve une sauvegarde persistante de l'état d'origine et inclut un rollback complet qui restaure l'affichage d'origine.
- **Performance :** l'affichage CarPlay reste natif et fluide. Aucun logiciel supplémentaire ni service en arrière-plan n'est ajouté.
- **Absence d'effets de bord :** les bandeaux ne sont masqués que pendant que CarPlay est actif. La navigation HD, les caméras de stationnement, Android Auto, le navigateur et le reste du système conservent leur comportement normal.

![Capture Extended CarPlay](../screenshots/extended_carplay.jpeg)

### Derniers changements

> **Dernière mise à jour :** 19/12/2026
>
> **Derniers changements :** ajout du support du firmware **`42.03.33.42_NAC-r0`** en plus du `44.07.33.32_NAC-r0`. Les scripts détectent automatiquement le profil firmware à partir des bibliothèques système et appliquent les offsets correspondants, si bien que la même procédure d'installation fonctionne sur les deux versions.

### Ce qui change dans la voiture

- **CarPlay plein écran :** les deux bandeaux de climatisation disparaissent pendant l'affichage de CarPlay, qui utilise donc tout l'écran 1920×720. L'image conserve des proportions correctes.
- **Bouton Téléphone :** avec CarPlay actif, l'appui sur la touche physique *Téléphone* amène à l'accueil / au tableau de bord CarPlay au lieu de l'application téléphone. L'application téléphone reste accessible depuis CarPlay comme d'habitude.
- **Commandes de climatisation :** la touche physique *Clim* sur les touches piano ou l'icône Peugeot dans CarPlay ramène à l'interface NAC dès que vous avez besoin de l'écran de climatisation.
- **Tout le reste inchangé :** la navigation HD, les caméras de stationnement, Android Auto, le navigateur et les autres fonctions continuent de fonctionner normalement.
- **Entièrement réversible :** le rollback restaure la disposition d'écran et le comportement des boutons d'origine.

### Capture d'écran et vidéo

- [screenshots/extended_carplay.jpeg](../screenshots/extended_carplay.jpeg) — CarPlay plein écran sur l'écran 10" Wide-HD.
- [screenshots/extended-carplay2.mov](../screenshots/extended-carplay2.mov) — vidéo de démonstration de CarPlay plein écran sur l'écran 10" Wide-HD.

### Bon à savoir

- **Firmware cible :** vérifié pour **`44.07.33.32_NAC-r0`** et **`42.03.33.42_NAC-r0`**. Lancez la vérification de compatibilité avant l'installation.
- **Écran 10" Wide-HD :** ce module est prévu pour les écrans Peugeot 10" Wide-HD sur lesquels CarPlay laisse normalement visibles les bandeaux de climatisation.
- **Réversibilité :** toutes les modifications peuvent être annulées à tout moment depuis la sauvegarde créée à l'installation.

### Installation

Le module s'installe depuis un ordinateur connecté au même réseau que le NAC. Il suffit de copier le dossier du module sur le NAC avec un client de transfert de fichiers, puis d'exécuter les scripts fournis dans l'ordre.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Le premier script vérifie que le firmware fait partie des versions prises en charge (`44.07.33.32_NAC-r0` ou `42.03.33.42_NAC-r0`) avant toute modification.

#### 1. Copier le dossier `extended_carplay` sur le NAC (SCP/SFTP)

1. Récupérez le projet sur votre ordinateur : soit **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, soit clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Gardez le dossier `extended_carplay` et son sous-dossier `scripts` ensemble.
2. Installez et ouvrez [WinSCP](https://winscp.net/) (gratuit, Windows). Sous macOS ou Linux, utilisez FileZilla ou la commande `scp`.
3. Créez une session avec :
   - **Protocole de fichier :** `SCP` (ou `SFTP`)
   - **Nom d'hôte :** l'adresse IP de votre NAC (normalement `192.168.4.2`)
   - **Numéro de port :** `22`
   - **Nom d'utilisateur :** `root`
   - **Mot de passe :** le mot de passe root de votre NAC
4. Cliquez sur **Connexion** et acceptez la clé d'hôte si demandé.
5. À droite (le NAC), ouvrez `/tmp`. À gauche (votre ordinateur), ouvrez le dossier du projet, puis faites glisser le dossier `extended_carplay` dans `/tmp`. Vous devez voir `/tmp/extended_carplay/scripts/` sur le NAC.
   - Équivalent en ligne de commande : `scp -r extended_carplay root@192.168.4.2:/tmp/`

#### 2. Ouvrir un terminal sur le NAC

Dans WinSCP, utilisez **Commandes → Ouvrir un terminal** (ou `Ctrl+T` puis acceptez PuTTY), ou connectez-vous avec n'importe quel client SSH sur `root@192.168.4.2`.

#### 3. Exécuter les étapes d'installation dans l'ordre

```sh
cd /tmp/extended_carplay/scripts
chmod +x *
```

Puis exécutez les scripts un par un :

1. **Vérification de compatibilité (lecture seule) :**
   ```sh
   ./00_preflight_check.sh
   ```
   Ne continuez que si la dernière ligne affiche `PREFLIGHT OK`.
2. **Sauvegarde :** enregistre les fichiers d'origine dans `/Data/mnt-wt/extended_carplay_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation :** applique les modifications :
   ```sh
   ./02_apply_extended_carplay.sh
   ```
   Attendez le message `Patchs appliqués avec succès` et les valeurs SHA-256 attendues.
4. **Redémarrer le NAC :**
   ```sh
   reboot
   ```
   La connexion SSH se ferme, c'est normal.

Après le redémarrage, branchez un iPhone et lancez CarPlay, puis vérifiez :
- CarPlay occupe tout l'écran 10", de bord à bord, avec des icônes rondes.
- Le tactile répond sur le dock à gauche et sur le bord droit de l'écran.
- La touche physique *Clim* ouvre l'écran de climatisation.
- La touche physique *Téléphone* ouvre la page principale / le tableau de bord CarPlay.
- En quittant CarPlay, les deux bandeaux de climatisation réapparaissent normalement.

> [!NOTE]
> `/tmp` est vidé lorsque le NAC redémarre. Si vous devez faire un rollback plus tard, copiez d'abord de nouveau le dossier du module dans `/tmp` avec WinSCP ; la sauvegarde, elle, reste dans `/Data/mnt-wt/extended_carplay_backup`.

#### Rollback (annuler toute l'installation)

Copiez de nouveau le dossier du module dans `/tmp` si nécessaire (voir étape 1), puis exécutez :

```sh
cd /tmp/extended_carplay/scripts
chmod +x *
./99_rollback.sh
reboot
```

### Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — analyse technique pour utilisateurs avancés (en français).
- [ICOCKPIT_CLUSTER_VIDEO.md](ICOCKPIT_CLUSTER_VIDEO.md) — notes sur le comportement vidéo du combiné i-Cockpit (en français).
