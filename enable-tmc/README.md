# Enable Pay-TMC + BetterTrafic — Re-enable Pay-TMC and force traffic information activation on NAC Wave4

> **English** · [Français](#français)

## English

### Executive summary

**Enable Pay-TMC + BetterTrafic** combines two complementary changes for **Continental NAC Wave 4** in a single module:

- **Enable Pay-TMC** makes **Pay-TMC traffic information** available again after every startup by removing the forced disabling of `mctx.dat` in `NavKitApp`.
- **BetterTrafic** forces `mLiveServicesAllowed` to `true` in `libNavigationAppLogicLib.so.1.0.0` so the NAC attempts to start the traffic service through `GenKit` and `libConnector.so`.

- **Stability:** the changes are small and targeted. The module checks compatibility before installation, keeps a backup, and can be fully undone with a rollback.
- **Performance:** nothing extra runs in the background. The traffic service loads its normal data and is started only under the usual conditions.
- **No side effects:** navigation, radio, phone, cameras, and other functions are untouched.
- **Fully reversible:** restoring the backup returns both original binaries and the original behaviour.

### Latest changes

- **2026-12-19 — BetterTrafic integration:** adds local activation of the traffic service, combined preflight, backup, installation and rollback scripts, and updated bilingual documentation.
- **2026-12-14 — First release:** adds the module with compatibility check, backup, installation, and rollback procedures, plus installation and technical documentation. Traffic information is now restored at every startup.

### What changes in the car

- **Pay-TMC:** `mctx.dat` is kept after each start instead of being renamed to `disabled_mctx.dat`, so `tmcserver` can load its Pay-TMC service table.
- **BetterTrafic:** the local `mLiveServicesAllowed` lock is bypassed. When user consent/privacy, Internet connectivity and certificate checks pass, the NAC calls `StartService(1)` on `GenKit`, which runs `ConnectorMain()` and enables `libConnector` connectivity.
- **Traffic events appear where available:** actual traffic display still depends on active FM Pay-TMC transmitters in your country/region, on the traffic service response, and on the priority of the traffic service you use.
- **No change to menus or other features:** navigation guidance, radio, phone, cameras, and climate controls behave as usual.
- **Fully reversible:** restoring the backup returns both binaries and the system to its original behaviour.

### Screenshot

- Dedicated screenshot: none yet — see the shared [screenshots gallery](../screenshots/).

### Good to know

- **Target firmware:** verified for **`44.07.33.32_NAC-r0`**. Run the compatibility check before installation.
- **Reversibility:** all changes can be undone at any time from the backup created during installation in `/Data/mnt-wt/enable_tmc_backup`.
- **BetterTrafic does not provide a subscription to the traffic service:** it only removes the local NAC gate. Actual access to traffic feeds depends on the service response. Without a valid entitlement, the service may refuse the session or return no usable traffic data.
- **BetterTrafic does not directly unlock FM RDS-TMC:** RDS-TMC remains a local path (`FM tuner → tmcserver → CRDSTMCServiceLinux → CTrafficProviderRDS → CTrafficSupply`). If `libConnector` starts and advertises its traffic provider while the traffic service provides no usable traffic, that provider can take priority over the local RDS-TMC provider. If your goal is only FM RDS-TMC without a subscription to the traffic service, keep this limitation in mind before applying BetterTrafic.
- **Unified installation:** the provided scripts apply both patches together.

### Installation

The module is installed from a computer connected to the same network as the NAC. You only need to copy the module folder to the NAC with a file-transfer client, then run the provided scripts in order.

> [!IMPORTANT]
> Your NAC Wave 4 must already be rooted with SSH/SFTP access. The first script checks that the firmware is `44.07.33.32_NAC-r0` and that both binaries match the expected original state before changing anything.

#### 1. Copy the `enable-tmc` folder to the NAC (SCP/SFTP)

1. Get the project on your computer: either **download the ZIP** from GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) and extract it, or clone it with `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Keep the `enable-tmc` folder and its `scripts` subfolder together.
2. Install and open [WinSCP](https://winscp.net/) (free, Windows). On macOS or Linux, use FileZilla or the `scp` command.
3. Create a session with:
   - **File protocol:** `SCP` (or `SFTP`)
   - **Host name:** the IP address of your NAC (normally `192.168.4.2`)
   - **Port number:** `22`
   - **User name:** `root`
   - **Password:** your NAC root password
4. Click **Login** and accept the host key if prompted.
5. On the right side (the NAC), open `/tmp`. On the left side (your computer), open the project folder, then drag and drop the `enable-tmc` folder into `/tmp`. You should see `/tmp/enable-tmc/scripts/` on the NAC.
   - Command-line equivalent: `scp -r enable-tmc root@192.168.4.2:/tmp/`

#### 2. Open a terminal on the NAC

In WinSCP, use **Commands → Open Terminal** (or `Ctrl+T` and accept PuTTY), or connect with any SSH client to `root@192.168.4.2`.

#### 3. Run the installation steps in order

```sh
cd /tmp/enable-tmc/scripts
chmod +x *
```

Then run the scripts one by one:

1. **Compatibility check (read-only):**
   ```sh
   ./00_preflight_check.sh
   ```
   Continue only if the last line is `PREFLIGHT OK`.
2. **Backup:** saves the original files in `/Data/mnt-wt/enable_tmc_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation:** applies both Pay-TMC and BetterTrafic changes:
   ```sh
   ./02_apply_enable_tmc.sh
   ```
   Wait for `Patchs Enable Pay-TMC + BetterTrafic appliqués avec succès` and both expected SHA-256 values.
4. **Restart the NAC:**
   ```sh
   reboot
   ```
   The SSH connection closes; this is normal. After the restart, Pay-TMC and the BetterTrafic activation attempt are active according to the conditions described above.

> [!NOTE]
> `/tmp` is cleared when the NAC restarts. If you need to roll back later, copy the module folder to `/tmp` again with WinSCP first; the backup itself stays in `/Data/mnt-wt/enable_tmc_backup`.

#### Rollback (undo everything)

Copy the module folder to `/tmp` again if needed (see step 1), then run:

```sh
cd /tmp/enable-tmc/scripts
chmod +x *
./99_rollback.sh
reboot
```

### Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — technical analysis for advanced users (French).

---

## Français

### Résumé exécutif

**Enable Pay-TMC + BetterTrafic** regroupe deux modifications complémentaires pour **Continental NAC Wave 4** dans un seul module :

- **Enable Pay-TMC** rend de nouveau disponible l'**information trafic Pay-TMC** après chaque démarrage en supprimant la désactivation forcée de `mctx.dat` dans `NavKitApp`.
- **BetterTrafic** force `mLiveServicesAllowed` à `true` dans `libNavigationAppLogicLib.so.1.0.0` afin que le NAC tente de démarrer le service trafic via `GenKit` et `libConnector.so`.

- **Stabilité :** les modifications sont ciblées et de faible ampleur. Le module vérifie la compatibilité avant l'installation, conserve une sauvegarde et peut être entièrement annulé par un rollback.
- **Performance :** rien de supplémentaire ne tourne en arrière-plan. Le service trafic charge ses données normales et n'est démarré que dans les conditions habituelles.
- **Absence d'effets de bord :** la navigation, la radio, le téléphone, les caméras et les autres fonctions ne sont pas touchés.
- **Entièrement réversible :** restaurer la sauvegarde remet les deux binaires et le comportement d'origine.

### Derniers changements

- **19/12/2026 — Intégration de BetterTrafic :** ajout de l'activation locale du service trafic, scripts de préflight, sauvegarde, installation et rollback combinés, et documentation bilingue mise à jour.
- **14/12/2026 — Première version :** ajout du module avec vérification de compatibilité, sauvegarde, installation et rollback, ainsi que la documentation d'installation et technique. L'information trafic est désormais restaurée à chaque démarrage.

### Ce qui change dans la voiture

- **Pay-TMC :** `mctx.dat` est conservé après chaque démarrage au lieu d'être renommé en `disabled_mctx.dat`, afin que `tmcserver` puisse charger sa table de services Pay-TMC.
- **BetterTrafic :** le verrou local `mLiveServicesAllowed` est levé. Si le consentement/Vie Privée, la connexion Internet et la vérification du certificat sont valides, le NAC appelle `StartService(1)` sur `GenKit`, qui lance `ConnectorMain()` et active la connectivité de `libConnector`.
- **Les événements trafic s'affichent là où ils sont disponibles :** l'affichage effectif dépend toujours de la présence d'émetteurs Pay-TMC FM actifs dans votre pays/région, de la réponse du service trafic et de la priorité du service trafic utilisé.
- **Aucun changement de menu ni d'autre fonction :** le guidage, la radio, le téléphone, les caméras et la climatisation fonctionnent comme d'habitude.
- **Entièrement réversible :** restaurer la sauvegarde remet les deux binaires et le système dans son comportement d'origine.

### Capture d'écran

- Capture dédiée : aucune pour l'instant — voir la [galerie de captures](../screenshots/) partagée.

### Bon à savoir

- **Firmware cible :** vérifié pour **`44.07.33.32_NAC-r0`**. Lancez la vérification de compatibilité avant l'installation.
- **Réversibilité :** toutes les modifications peuvent être annulées à tout moment depuis la sauvegarde créée à l'installation dans `/Data/mnt-wt/enable_tmc_backup`.
- **BetterTrafic ne fournit pas d'abonnement au service trafic :** il lève uniquement le verrou local du NAC. L'accès effectif aux flux trafic dépend de la réponse du service. Sans droit valide, le service peut refuser la session ou ne renvoyer aucune donnée trafic exploitable.
- **BetterTrafic ne débloque pas directement le RDS-TMC FM :** le RDS-TMC reste un chemin local (`tuner FM → tmcserver → CRDSTMCServiceLinux → CTrafficProviderRDS → CTrafficSupply`). Si `libConnector` démarre et annonce son provider trafic alors que le service trafic ne fournit aucun trafic exploitable, ce provider peut prendre la priorité sur le provider RDS-TMC local. Si votre objectif est uniquement le RDS-TMC FM sans abonnement au service trafic, tenez compte de cette limite avant d'appliquer BetterTrafic.
- **Installation unifiée :** les scripts fournis appliquent les deux patchs ensemble.

### Installation

Le module s'installe depuis un ordinateur connecté au même réseau que le NAC. Il suffit de copier le dossier du module sur le NAC avec un client de transfert de fichiers, puis d'exécuter les scripts fournis dans l'ordre.

> [!IMPORTANT]
> Votre NAC Wave 4 doit déjà être rooté avec un accès SSH/SFTP. Le premier script vérifie que le firmware est bien `44.07.33.32_NAC-r0` et que les deux binaires correspondent à l'état d'origine attendu avant toute modification.

#### 1. Copier le dossier `enable-tmc` sur le NAC (SCP/SFTP)

1. Récupérez le projet sur votre ordinateur : soit **téléchargez le ZIP** depuis GitHub ([AugmentedNacWave4](https://github.com/smeukinou/AugmentedNacWave4) → **Code → Download ZIP**) puis décompressez-le, soit clonez-le avec `git clone https://github.com/smeukinou/AugmentedNacWave4.git`. Gardez le dossier `enable-tmc` et son sous-dossier `scripts` ensemble.
2. Installez et ouvrez [WinSCP](https://winscp.net/) (gratuit, Windows). Sous macOS ou Linux, utilisez FileZilla ou la commande `scp`.
3. Créez une session avec :
   - **Protocole de fichier :** `SCP` (ou `SFTP`)
   - **Nom d'hôte :** l'adresse IP de votre NAC (normalement `192.168.4.2`)
   - **Numéro de port :** `22`
   - **Nom d'utilisateur :** `root`
   - **Mot de passe :** le mot de passe root de votre NAC
4. Cliquez sur **Connexion** et acceptez la clé d'hôte si demandé.
5. À droite (le NAC), ouvrez `/tmp`. À gauche (votre ordinateur), ouvrez le dossier du projet, puis faites glisser le dossier `enable-tmc` dans `/tmp`. Vous devez voir `/tmp/enable-tmc/scripts/` sur le NAC.
   - Équivalent en ligne de commande : `scp -r enable-tmc root@192.168.4.2:/tmp/`

#### 2. Ouvrir un terminal sur le NAC

Dans WinSCP, utilisez **Commandes → Ouvrir un terminal** (ou `Ctrl+T` puis acceptez PuTTY), ou connectez-vous avec n'importe quel client SSH sur `root@192.168.4.2`.

#### 3. Exécuter les étapes d'installation dans l'ordre

```sh
cd /tmp/enable-tmc/scripts
chmod +x *
```

Puis exécutez les scripts un par un :

1. **Vérification de compatibilité (lecture seule) :**
   ```sh
   ./00_preflight_check.sh
   ```
   Ne continuez que si la dernière ligne affiche `PREFLIGHT OK`.
2. **Sauvegarde :** enregistre les fichiers d'origine dans `/Data/mnt-wt/enable_tmc_backup`.
   ```sh
   ./01_backup.sh
   ```
3. **Installation :** applique les modifications Pay-TMC et BetterTrafic :
   ```sh
   ./02_apply_enable_tmc.sh
   ```
   Attendez le message `Patchs Enable Pay-TMC + BetterTrafic appliqués avec succès` et les deux valeurs SHA-256 attendues.
4. **Redémarrer le NAC :**
   ```sh
   reboot
   ```
   La connexion SSH se ferme, c'est normal. Après le redémarrage, le Pay-TMC et la tentative d'activation BetterTrafic sont actifs selon les conditions décrites ci-dessus.

> [!NOTE]
> `/tmp` est vidé lorsque le NAC redémarre. Si vous devez faire un rollback plus tard, copiez d'abord de nouveau le dossier du module dans `/tmp` avec WinSCP ; la sauvegarde, elle, reste dans `/Data/mnt-wt/enable_tmc_backup`.

#### Rollback (annuler toute l'installation)

Copiez de nouveau le dossier du module dans `/tmp` si nécessaire (voir étape 1), puis exécutez :

```sh
cd /tmp/enable-tmc/scripts
chmod +x *
./99_rollback.sh
reboot
```

### Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — analyse technique pour utilisateurs avancés (en français).
