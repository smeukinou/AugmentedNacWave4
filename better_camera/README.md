# Better Camera — Enhanced VisioPark 1 & VisioPark 2

> **English** · [Français](#français)

## English

### Executive summary

**Better Camera** improves the image from the **VisioPark 1 and VisioPark 2** reversing/parking cameras on a **Continental NAC Wave 4**. The picture is more vibrant and more contrasted, with better black handling and saturation. This gives the image a more modern look and a stronger impression of quality, directly on the camera screen.

- **Stability:** the factory system is left in place. The module checks compatibility before installation, keeps a backup, and can be removed cleanly to restore the original camera image — without restarting the whole system.
- **Performance:** the default mode is the new fast high-quality mode. It uses **much less graphics power** than the previous enhanced mode, so the camera stays fluid. Turning sharpening off also avoids unnecessary work on VisioPark 2.
- **No side effects:** the factory menus, climate sidebars, parking sensors, and other driving functions stay untouched. You can use Better Camera alongside the CarPlay improvements without conflict.

![Better Camera split comparison in a real NAC Wave 4](../screenshots/better_camera.jpg)

### Latest changes

- **2026-12-19:**
  - VisioPark 1 now really applies `shader=sharp`, `easu` and `bicubic` (previously all three used the same shader).
  - Luma-only sharpening/RCAS, optional edge-preserving `denoise=0..100`, optional limited-range expansion `range=off|limited`, and a more accurate split view (including the VP1 geometry pass).
  - Fixed `hires=1` sizing of the VisioPark 1 zoomed rear view (`512×288` now targets `819×624` instead of `819×461`), with a new `hires_zoom=0|1` option: `0` (default) keeps the zoomed view at its native FBO size for smoothness, `1` enables the full `819×624` upscale.
- **2026-12-16:**
  - New **fast high-quality camera mode** becomes the default, with **2× to 3× less graphics work** than the previous enhanced mode, for better fluidity.
  - VisioPark 2 image processing is optimised when sharpening is off.
  - All image modes and the **deinterlacing** option are now clearly documented so you can adjust the picture to your taste.
- **2026-12-15:** first release of the module and addition of deinterlacing control.

### What you can adjust in the car

- **Picture mode:** fast high-quality, sharp, detail-focused, or original factory rendering.
- **Sharpness:** adaptive sharpening, or off if you prefer a softer image.
- **Contrast, vibrance, and black level:** fine-tune the image to your taste.
- **Denoising and range expansion:** optional edge-preserving denoise and limited-range correction.
- **Deinterlacing:** several levels to clean up moving lines and comb artifacts.
- **Side-by-side comparison:** display the original and enhanced images together to see the difference live.
- **VisioPark 1:** higher-resolution view and 360° view kept active at standstill.
- **VisioPark 2:** improved rendering of the external camera feed.

### Screenshot

Real capture in a NAC Wave 4, with the live split comparison (the yellow vertical line separates the original feed on the left from the enhanced rendering on the right):

![Better Camera split view in a real NAC Wave 4](../screenshots/better_camera.jpg)

- [screenshots/better_camera.jpg](../screenshots/better_camera.jpg)
- See the [screenshots gallery](../screenshots/) and the visual comparison boards in [`examples/`](examples/):
  - [vp1_comparison_grid.png](examples/vp1_comparison_grid.png)
  - [vp2_comparison_grid.png](examples/vp2_comparison_grid.png)
  - [vp2_grading_comparison.png](examples/vp2_grading_comparison.png)
  - [vp2_split_preview.png](examples/vp2_split_preview.png)

### Good to know

- **Target firmware:** verified for **`44.07.33.32_NAC-r0`**. Run the compatibility check before installation.
- **Compatibility with other camera tools:** this module is designed for VisioPark 1/2 parking camera systems. It is independent of single-camera tools.
- **Reversibility:** no original system file is overwritten. The rollback restores the original camera rendering immediately, without a full restart.

### Installation and Configuration

The module is installed from a computer connected to the same network as the NAC. You only need to copy the module folder to the NAC with a file-transfer client, then run the provided scripts in order.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. The first script checks that the firmware is `44.07.33.32_NAC-r0` before changing anything.

#### 1. Copy the `better_camera` folder to the NAC (SCP/SFTP)

1. Get the project on your computer: either **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Keep the `better_camera` folder and its `scripts` subfolder together.
2. Install and open [WinSCP](https://winscp.net/) (free, Windows). On macOS or Linux, use FileZilla or the `scp` command.
3. Create a session with:
   - **File protocol:** `SCP` (or `SFTP`)
   - **Host name:** the IP address of your NAC (normally `192.168.4.2`)
   - **Port number:** `22`
   - **User name:** `root`
   - **Password:** your NAC root password
4. Click **Login** and accept the host key if prompted.
5. On the right side (the NAC), open `/tmp`. On the left side (your computer), open the project folder, then drag and drop the `better_camera` folder into `/tmp`. You should see `/tmp/better_camera/scripts/` on the NAC.
   - Command-line equivalent: `scp -r better_camera root@192.168.4.2:/tmp/`

#### 2. Open a terminal on the NAC

In WinSCP, use **Commands → Open Terminal** (or `Ctrl+T` and accept PuTTY), or connect with any SSH client to `root@192.168.4.2`.

#### 3. Run the installation steps in order

```sh
cd /tmp/better_camera/scripts
chmod +x *
```

Then run the scripts one by one:

1. **Compatibility check (read-only):**
   ```sh
   ./00_preflight_check.sh
   ```
   Continue only if the last line is `PREFLIGHT OK`.
2. **Backup:** saves the original service file in `/Data/mnt-wt/better_camera_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation:** installs the enhancement and restarts the parking camera service automatically (no reboot needed):
   ```sh
   ./02_apply_better_camera.sh
   ```
   Wait for `Better Camera installé avec succès`.

Engage reverse or parking camera to check the image. You can also inspect the log:

```sh
cat /tmp/better_camera.log
```

#### 4. Configuration (optional and adjustable at any time)

Settings are stored in `/etc/better_camera.conf`. To change them, edit the values in the block below, then copy-paste the whole block into the terminal (it writes the file, protects it again, and restarts the camera service without rebooting):

```sh
mount -o remount,rw /
cat > /etc/better_camera.conf <<'EOF'
hires=1
hires_zoom=0
scale=1.6
shader=bicubic
rcas=70
contrast=50
vibrance=55
black=12
denoise=0
range=off
split=0
deinterlace=stock
keep_360=1
trace=1
EOF
sync
mount -o remount,ro /
systemctl restart ovip-parking-aid.service
```

Every setting (picture modes, sharpness, contrast, vibrance, black level, deinterlacing, split comparison) is explained in [USER_GUIDE.md](USER_GUIDE.md). Set `trace=0` if you no longer need `/tmp/better_camera.log`.

#### Rollback (restore the original camera)

`/tmp` is cleared when the NAC restarts. If the `better_camera` folder is no longer in `/tmp`, copy it to `/tmp` again with WinSCP (step 1). The backup itself stays in `/Data/mnt-wt/better_camera_backup`. Then run:

```sh
cd /tmp/better_camera/scripts
chmod +x *
./99_rollback.sh
```

The camera service restarts immediately with the original rendering; no reboot is required.

### Documentation

- [USER_GUIDE.md](USER_GUIDE.md) — full guide to every picture setting and recommended profiles (French).
- [ARCHITECTURE.md](ARCHITECTURE.md) — technical analysis for advanced users (French).

---

## Français

### Résumé exécutif

**Better Camera** améliore l'image des caméras de recul/stationnement **VisioPark 1 et VisioPark 2** d'un **Continental NAC Wave 4**. L'image est plus vibrante et plus contrastée, avec une meilleure gestion des noirs et de la saturation. Elle est ainsi perçue comme plus moderne, avec un meilleur ressenti de qualité, directement sur l'écran caméra.

- **Stabilité :** le système d'origine est conservé. Le module vérifie la compatibilité avant l'installation, garde une sauvegarde et peut être retiré proprement pour restaurer l'image caméra d'origine — sans redémarrer tout le système.
- **Performance :** le mode par défaut est le nouveau mode rapide de haute qualité. Il consomme **bien moins de ressources graphiques** que le mode amélioré précédent, ce qui garde la caméra fluide. Désactiver la netteté évite aussi un travail inutile sur VisioPark 2.
- **Absence d'effets de bord :** les menus d'origine, les bandeaux de climatisation, les radars de stationnement et les autres fonctions de conduite restent intacts. Better Camera peut être utilisé avec les améliorations CarPlay sans conflit.

![Comparaison Better Camera dans un vrai NAC Wave 4](../screenshots/better_camera.jpg)

### Derniers changements

- **19/12/2026 :**
  - VisioPark 1 applique désormais réellement `shader=sharp`, `easu` et `bicubic` (les trois utilisaient auparavant le même shader).
  - Netteté/RCAS sur la luminance seule, débruitage adaptatif optionnel `denoise=0..100`, extension de plage limitée optionnelle `range=off|limited`, et vue split plus fidèle (y compris la passe de géométrie VP1).
  - Correction du dimensionnement `hires=1` de la vue arrière zoomée VisioPark 1 (le FBO stock `512×288` cible désormais `819×624` au lieu de `819×461`), avec une nouvelle option `hires_zoom=0|1` : `0` (défaut) garde la vue zoomée à sa taille native pour la fluidité, `1` active l'agrandissement complet `819×624`.
- **16/12/2026 :**
  - Le nouveau **mode caméra rapide de haute qualité** devient le mode par défaut, avec **2× à 3× moins de travail graphique** que le mode amélioré précédent, pour une meilleure fluidité.
  - Le traitement d'image VisioPark 2 est optimisé lorsque la netteté est désactivée.
  - Tous les modes d'image et l'option de **désentrelacement** sont désormais clairement documentés pour ajuster l'image à votre goût.
- **15/12/2026 :** première version du module et ajout du contrôle du désentrelacement.

### Ce que vous pouvez régler dans la voiture

- **Mode d'image :** rapide haute qualité, net, orienté détails, ou rendu d'origine.
- **Netteté :** netteté adaptative, ou désactivée si vous préférez une image plus douce.
- **Contraste, vibrance et niveau de noir :** réglage fin de l'image selon vos préférences.
- **Débruitage et extension de plage :** débruitage adaptatif optionnel et correction de plage limitée.
- **Désentrelacement :** plusieurs niveaux pour nettoyer les lignes en mouvement et les artefacts de peigne.
- **Comparaison côte à côte :** affiche l'image d'origine et l'image améliorée ensemble pour voir la différence en direct.
- **VisioPark 1 :** vue en meilleure résolution et vue 360° maintenue active à l'arrêt.
- **VisioPark 2 :** meilleur rendu du flux de la caméra externe.

### Capture d'écran

Capture réelle dans un NAC Wave 4, avec la comparaison en direct en mode split (la ligne verticale jaune sépare le flux d'origine à gauche du rendu amélioré à droite) :

![Comparaison Better Camera dans un vrai NAC Wave 4](../screenshots/better_camera.jpg)

- [screenshots/better_camera.jpg](../screenshots/better_camera.jpg)
- Voir la [galerie de captures](../screenshots/) et les planches comparatives dans [`examples/`](examples/) :
  - [vp1_comparison_grid.png](examples/vp1_comparison_grid.png)
  - [vp2_comparison_grid.png](examples/vp2_comparison_grid.png)
  - [vp2_grading_comparison.png](examples/vp2_grading_comparison.png)
  - [vp2_split_preview.png](examples/vp2_split_preview.png)

### Bon à savoir

- **Firmware cible :** vérifié pour **`44.07.33.32_NAC-r0`**. Lancez la vérification de compatibilité avant l'installation.
- **Compatibilité avec les autres outils caméra :** ce module est prévu pour les systèmes de caméra de stationnement VisioPark 1/2. Il est indépendant des outils pour caméra simple.
- **Réversibilité :** aucun fichier système d'origine n'est écrasé. Le rollback restaure immédiatement le rendu caméra d'origine, sans redémarrage complet.

### Installation et configuration

Le module s'installe depuis un ordinateur connecté au même réseau que le NAC. Il suffit de copier le dossier du module sur le NAC avec un client de transfert de fichiers, puis d'exécuter les scripts fournis dans l'ordre.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Le premier script vérifie que le firmware est bien `44.07.33.32_NAC-r0` avant toute modification.

#### 1. Copier le dossier `better_camera` sur le NAC (SCP/SFTP)

1. Récupérez le projet sur votre ordinateur : soit **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, soit clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Gardez le dossier `better_camera` et son sous-dossier `scripts` ensemble.
2. Installez et ouvrez [WinSCP](https://winscp.net/) (gratuit, Windows). Sous macOS ou Linux, utilisez FileZilla ou la commande `scp`.
3. Créez une session avec :
   - **Protocole de fichier :** `SCP` (ou `SFTP`)
   - **Nom d'hôte :** l'adresse IP de votre NAC (normalement `192.168.4.2`)
   - **Numéro de port :** `22`
   - **Nom d'utilisateur :** `root`
   - **Mot de passe :** le mot de passe root de votre NAC
4. Cliquez sur **Connexion** et acceptez la clé d'hôte si demandé.
5. À droite (le NAC), ouvrez `/tmp`. À gauche (votre ordinateur), ouvrez le dossier du projet, puis faites glisser le dossier `better_camera` dans `/tmp`. Vous devez voir `/tmp/better_camera/scripts/` sur le NAC.
   - Équivalent en ligne de commande : `scp -r better_camera root@192.168.4.2:/tmp/`

#### 2. Ouvrir un terminal sur le NAC

Dans WinSCP, utilisez **Commandes → Ouvrir un terminal** (ou `Ctrl+T` puis acceptez PuTTY), ou connectez-vous avec n'importe quel client SSH sur `root@192.168.4.2`.

#### 3. Exécuter les étapes d'installation dans l'ordre

```sh
cd /tmp/better_camera/scripts
chmod +x *
```

Puis exécutez les scripts un par un :

1. **Vérification de compatibilité (lecture seule) :**
   ```sh
   ./00_preflight_check.sh
   ```
   Ne continuez que si la dernière ligne affiche `PREFLIGHT OK`.
2. **Sauvegarde :** enregistre le fichier de service d'origine dans `/Data/mnt-wt/better_camera_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation :** installe l'amélioration et redémarre automatiquement le service de caméra de stationnement (aucun redémarrage du NAC nécessaire) :
   ```sh
   ./02_apply_better_camera.sh
   ```
   Attendez le message `Better Camera installé avec succès`.

Passez la caméra de recul ou de stationnement pour vérifier l'image. Vous pouvez aussi consulter le journal :

```sh
cat /tmp/better_camera.log
```

#### 4. Configuration (facultative, modifiable à tout moment)

Les réglages se trouvent dans `/etc/better_camera.conf`. Pour les modifier, ajustez les valeurs dans le bloc ci-dessous puis copiez-collez le bloc entier dans le terminal (il écrit le fichier, le repasse en lecture seule et redémarre le service caméra sans redémarrer le NAC) :

```sh
mount -o remount,rw /
cat > /etc/better_camera.conf <<'EOF'
hires=1
hires_zoom=0
scale=1.6
shader=bicubic
rcas=70
contrast=50
vibrance=55
black=12
denoise=0
range=off
split=0
deinterlace=stock
keep_360=1
trace=1
EOF
sync
mount -o remount,ro /
systemctl restart ovip-parking-aid.service
```

Chaque réglage (modes d'image, netteté, contraste, vibrance, niveau de noir, désentrelacement, comparaison côte à côte) est expliqué dans [USER_GUIDE.md](USER_GUIDE.md). Mettez `trace=0` si vous n'avez plus besoin du journal `/tmp/better_camera.log`.

#### Rollback (restaurer la caméra d'origine)

`/tmp` est vidé lorsque le NAC redémarre. Si le dossier `better_camera` n'est plus dans `/tmp`, copiez-le de nouveau dans `/tmp` avec WinSCP (étape 1). La sauvegarde reste dans `/Data/mnt-wt/better_camera_backup`. Exécutez ensuite :

```sh
cd /tmp/better_camera/scripts
chmod +x *
./99_rollback.sh
```

Le service caméra redémarre immédiatement avec le rendu d'origine ; aucun redémarrage n'est nécessaire.

### Documentation

- [USER_GUIDE.md](USER_GUIDE.md) — guide complet de chaque réglage d'image et des profils recommandés (en français).
- [ARCHITECTURE.md](ARCHITECTURE.md) — analyse technique pour utilisateurs avancés (en français).
