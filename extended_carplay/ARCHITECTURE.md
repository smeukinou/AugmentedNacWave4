# Architecture CarPlay & Analyse Firmware — NAC Wave4 (`44.07.33.32_NAC-r0` & `42.03.33.42_NAC-r0`)

Ce document détaille le fonctionnement interne du rendu Apple CarPlay sur NAC Wave4 (écran 10" Wide-HD `1920×720`, profil `[WHD]`) et justifie précisément chacune des modifications nécessaires pour obtenir un affichage plein écran `1920×720`.

---

## 1. Chaîne complète de rendu CarPlay sur NAC Wave4

```mermaid
flowchart TD
    A["ScreenAreas.ini\n[WHD] FULLSCREEN=@Rect(320 0 1280 720)"] --> B["libHmiScreenManager.so\nScreenManager::getVisibleArea(ScreenStatus)"]
    B --> C["libCarPlayHMILib.so\nCarPlayHMIScreenManagerAdaptor::getVisibleArea(isClim)\nCarPlayHMIUIFwkAdaptor::initialize()"]
    C --> D["INTERNET_0008SkinLogic.qml\nLayerWidget.layerMasks(x, y, w, h)"]
    C --> E["HMIAdaptor::requestSurface()\nshowSubsurface(x, y, w, h, 'CARPLAY_MAIN_ZONE')"]
    C --> F["libCarPlayAL.so\nCCarPlayAppLogic::setScreenSize(w, h)\nCCarPlayScreenType::setScreenType()"]
    F --> G["conn_DigitalIPodOut (oip-pi-dipo.service)\n+ libNmeCarPlay.so (Cinemo)"]
    G --> H["iPhone (CarPlay)\nwidthPixels / heightPixels / widthPhysical / heightPhysical"]
    I["HMIInternalApplication (Zone Z5)\nLWHDScreenUILogicZ5.qml (0..320)\nRWHDScreenUILogicZ5.qml (1600..1920)"] --> J["Wayland IVI Compositor\n(/etc/wayland/compositor.conf)\npicking-alpha = 1"]
    E --> J
    D --> J
```

### Rôle des composants impliqués

| Composant | Chemin sur le NAC | Rôle |
|---|---|---|
| **Zones d'écran** | `/usr/share/ovip/ScreenManager/ScreenAreas.ini` | Définit les rectangles `MINISTATUSBAR`, `STATUSBAR` et `FULLSCREEN` pour chaque profil (`[SD]`, `[HD]`, `[HD9]`, `[WHD]`). |
| **ScreenManager** | `/usr/lib/ovip/UIFramework/ScreenManager/libHmiScreenManager.so.1.0.0` | Charge `ScreenAreas.ini` dans `ScreenManagerConfigurator::populateVisibleAreaData()` et retourne le `QRect` via `getVisibleArea(ScreenStatus)`. |
| **CarPlay HMI Lib** | `/usr/share/ovip/CarPlayHMILib/libCarPlayHMILib.so.1.0.0` | Interroge `ScreenManager::getVisibleArea()`, renseigne `CarPlayApi` (`mirroringStartX/Y/Width/Height`), appelle `showSubsurface("CARPLAY_MAIN_ZONE")` et transmet `(w, h)` à `libCarPlayAL.so`. |
| **CarPlay QML** | `/media/datastore/ui/HMIApplications/CarPlay/qml/CarPlayHMILib/INTERNET_0008SkinLogic.qml` | Écran `FullscreenContentScreen` découpant un `LayerWidget` (`layerMasks`) aux coordonnées `CarPlayApi.mirroring*`. |
| **CarPlay App Logic** | `/usr/lib/ovip/Conn/libCarPlayAL.so.1.0.0` | Transmet `widthPixels`/`heightPixels` à DIPO/Cinemo (`CCarPlayManagerModel::setScreenSize`) et fournit les dimensions physiques en mm (`CCarPlayScreenType::setScreenType`). |
| **DIPO & Cinemo** | `/usr/bin/conn_DigitalIPodOut`, `/usr/lib/cinemo/libNmeCarPlay.so` | Service `oip-pi-dipo.service` (`com.contiautomotive.cedc`). Négocie la session CarPlay (résolution, DPI, audio, vidéo H.264, tactile) et rend dans la surface Wayland `CARPLAY_MAIN_ZONE`. |
| **Bandeaux latéraux Z5** | `/mnt/mmc_ovip/media/datastore/ui/HMIApplications/UIFramework/UIFwkApplications/HMIInternalApplication/qml/StatusBar/{L,R}WHDScreenUILogicZ5.qml` | Affichent les deux colonnes de `320 px` (`x=0..320` et `x=1600..1920`) contenant la clim, l'heure, la température et les raccourcis. |
| **Compositeur Wayland** | `/etc/wayland/compositor.conf` | Définit `CARPLAY_MAIN_ZONE` comme surface opaque (`opaque-surface-pattern`) et **`picking-alpha = 1`** (les pixels transparents ou masqués laissent passer le tactile). |

---

## 2. Pourquoi CarPlay reste bloqué en `1280×720` d'origine

1. **`ScreenAreas.ini` bride `[WHD]`** :
   ```ini
   [WHD]
   MINISTATUSBAR=@Rect(320 0 1280 720)
   STATUSBAR=@Rect(320 0 1280 720)
   FULLSCREEN=@Rect(320 0 1280 720)
   ```
   Même `FULLSCREEN` laisse `320 px` à gauche et `320 px` à droite.
2. **`libCarPlayHMILib.so` choisit `STATUSBAR (1)` dès que la clim est active** :
   `CCarPlayDiagnosis::isClimateAvailable()` lit les clés de télécodage `ERG_OVIP_DG5_BTEL_CLIM_ACTIVATION_000_LDBID` et `ERG_OVIP_E85_BTEL_CLIM_STATUSLINE_000_LDBID`. Lorsque la clim est présente, `libCarPlayHMILib.so` demande `ScreenStatus = 1` (`STATUSBAR`) au lieu de `2` (`FULLSCREEN`).
3. **`libCarPlayAL.so` annonce `183×109 mm`** :
   Pour la dalle 10,25" WHD (`1280×720` utile), `CCarPlayScreenType::setScreenType` envoie `183 mm × 109 mm` (ratio `1,68 ≈ 16:9`). En passant à `1920×720` (`ratio 2,67`), sans ajuster la largeur physique en mm, iOS calcule des pixels rectangulaires (image étirée).
4. **Les bandeaux `LWHDScreenUILogicZ5.qml` / `RWHDScreenUILogicZ5.qml` restent visibles** :
   Contrairement à `ScreenUILogicZ5.qml` (utilisé sur SD/HD), les versions WHD ne connectent pas `screenManager.onSgnFocusLost` pour se masquer lors de l'affichage d'un écran plein écran. Le patch ajoute ce handler **filtré sur CarPlay** (`carouselHandler.isCarPlayConnected && carouselHandler.getCurrentApp() === EnumQML.CA_INTERNET`) afin de ne pas masquer les bandeaux pour les autres écrans `FullscreenContentScreen` (caméras/Visiopark, visionneuse photo, reconnaissance vocale).

---

## 3. Empreintes SHA-256 de référence (`44.07.33.32_NAC-r0` et `42.03.33.42_NAC-r0`)

Les scripts détectent automatiquement le profil firmware à partir des SHA-256 des 4 bibliothèques originales. Une combinaison inconnue ou mélangée est refusée.

### Fichiers originaux (par firmware)

| Fichier | SHA-256 original 44.07.33.32 | SHA-256 original 42.03.33.42 |
|---|---|---|
| `libCarPlayHMILib.so.1.0.0` | `6841e16cdba3536285cbc9f2ebaaed29dffe1567aa2b7b9b72217464b6288245` | `e9e63c9a369f923691f75073532d3d464c5fc92b0c33d9d8c139b5ee89eba8e6` |
| `libCarPlayAL.so.1.0.0` | `d413022b0a324ac14c890c90892cc3ba246786a1d2e7e36a366f03d4d7c18377` | `de3fa63d87b7902cdeabe7d64ed0e5f12f29a92526f7d13ff0f23793ec74c732` |
| `libHMIInternalApplication.so.1.0.0` | `aa2364a06f826f4562da9aa063e6909fadd9ac30287f1a8337671b18101483b6` | `a1092fe43d2ccc8c2fb9f824946c3ad30d01286b643ac5325d3cb11f28d4c1b9` |
| `libPhoneHMILib.so.1.0.0` | `414cd00aae1e177f056e219dcc5126bf91e9754926c4bbaacb1c85a927c066eb` | `8e95f80e3590219f92a06226c1a725d7306d06f4debbeeec255d3c23a69bb95d` |

> `ScreenAreas.ini` n'est ni modifié ni vérifié par les scripts (vestige de l'ancienne approche).

### Détail des patchs binaires ARM (little-endian)

#### `libCarPlayHMILib.so.1.0.0` (4 octets + 2 × 24 octets — sans modifier `ScreenAreas.ini`)

Modifier `ScreenAreas.ini [WHD] FULLSCREEN` aurait des effets de bord sur d'autres composants du firmware qui appellent `ScreenManager::getVisibleArea(ScreenStatus::FULLSCREEN)` (bascule des icônes TomTom Navigation en SD dans `libNavigationAppLogicLib.so`, redimensionnement de `VideoCamera::setVisibleArea()` dans `libdriveapi.so`/`libDriveHMILib.so`, Android Auto sans clim dans `libAAutoHMILib.so`, WebBrowser dans `libPortalBrowserHMILib.so`).

À la place, trois points de `libCarPlayHMILib.so` sont patchés :

| Fonction | Adresse virtuelle | Offset fichier | Original (hex) | Patché (hex / ARM) |
|---|---|---|---|---|
| `CarPlayHMIBLAdaptor::isOffsetNeeded()` | `0x37ca2170` | `0x032170` | `0170a093` (`movls r7, #1`) | `0070a093` (`movls r7, #0` — supprime la marge de 40 px gauche/droite sur WHD) |
| `CarPlayHMIScreenManagerAdaptor::getVisibleArea(bool)` | `0x37caf52c` | `0x03f52c` | `0120a01308109ce50220a0030500a0e1cce18de58158ffeb` | `cce18de50000a0e30010a0e37f2700e3cf3200e30f0085e8` (`str lr,[sp,#0x1cc]; mov r0,#0; mov r1,#0; movw r2,#0x77f; movw r3,#0x2cf; stm r5,{r0-r3}`) |
| `CarPlayHMIScreenManagerAdaptor::getScreenSize(ScreenStatus)` | `0x37cb3868` | `0x043868` | `f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2` | `0010a0e30020a0e37f3700e3cfc200e30e1080e81eff2fe1` (`mov r1,#0; mov r2,#0; movw r3,#0x77f; movw ip,#0x2cf; stm r0,{r1-r3,ip}; bx lr`) |

- **SHA-256 post-patch** : `e1457407cbdb8200f987b898ac314498b74711547e57c95024409b6186393024`

#### `libCarPlayAL.so.1.0.0` (2 × 4 octets)

| Fonction | Adresse virtuelle | Offset fichier | Original (hex / ARM) | Patché (hex / ARM) |
|---|---|---|---|---|
| `CCarPlayScreenType::setScreenType(...)` (case 12,3" HD, `109 mm` hauteur) | `0x37d958b0` | `0x0958b0` | `b7 80 a0 e3` (`mov r8, #0xb7` = 183 mm) | `12 8e a0 e3` (`mov r8, #0x120` = 288 mm) |
| `CCarPlayScreenType::setScreenType(...)` (case 10,25" HD, `91 mm` hauteur) | `0x37d96548` | `0x096548` | `99 80 a0 e3` (`mov r8, #0x99` = 153 mm) | `f3 80 a0 e3` (`mov r8, #0xf3` = 243 mm) |

- **SHA-256 post-patch** : `d043f2bdc1bfefccae3e43dc945e4a5ea5e451e003ec62e03b14bb66f22b5e21`

> Note : sur 10,25" WHD, `243 mm / 91 mm = 2,670` pour un ratio pixels `1920 / 720 = 2,667` (0,14 % d'écart, pixels carrés).

#### `libHMIInternalApplication.so.1.0.0` (48 octets)

Sur WHD (`m_isWHD == 1`), `CStatusLineManager::isStatusLineAllowed()` court-circuitait et retournait toujours `true`, empêchant `CStatusLineManager::showWHDStatusBar()` d'appeler `ScreenManager::requestHide` sur `LWHDStatusBar` et `RWHDStatusBar`.

| Fonction | Adresse virtuelle | Offset fichier | Original (48 octets hex) | Patché (48 octets hex / ARM) |
|---|---|---|---|---|
| `CStatusLineManager::isStatusLineAllowed()` | `0x378fde70` | `0x01de70` | `000052e3000098e524008de50600001a244095e5060054e37100000a070054e3040054137040d5050000000a0140a0e3` | `244095e5000098e524008de5070054e3040054137040d5050400000a060054e374409505010054030040a0030140a013` (retourne `false` si `state==6 && offboardType==1` (CarPlay), conserve l'état précédent si `state==4/7`, retourne `true` sinon) |

- **SHA-256 post-patch** : `f3a63b44bc4aad5bdaa24e8a8f14030d4771e603c9b251e7a3ff69606fbb0a87`

#### `libPhoneHMILib.so.1.0.0` (4 octets — touche physique Téléphone → page principale CarPlay)

Lorsqu'une session CarPlay est active, l'appui sur la touche physique *Téléphone* passe par `HMIAdaptor::sltShowCarPlayMainScreen(bool isRequestedFromCarousel)`. Lorsque `isRequestedFromCarousel == 0`, le code d'origine appelle `ICarPlayQtService::requestShowCPPhoneScreen()` (offset vtable `+0x34`), ce qui déclenche `CarPlayHMIBLAdaptor::requestPhone()` → `CCarPlayDeviceControlManager::requestPhone()` → `requestUI("mobilephone:")`. En remplaçant par `+0x30`, l'appel bascule sur `ICarPlayQtService::requestShowCPMainScreen()`, identique à l'icône CarPlay du menu NAC (affiche CarPlay sans forcer `mobilephone:`).

| Fonction | Adresse virtuelle | Offset fichier | Original (hex) | Patché (hex / ARM) |
|---|---|---|---|---|
| `HMIAdaptor::sltShowCarPlayMainScreen(bool)` | `0x37d17b20` | `0x057b20` | `34609605` (`ldreq r6, [r6, #0x34]`) | `30609605` (`ldreq r6, [r6, #0x30]` — appelle `requestShowCPMainScreen()`) |

- **SHA-256 post-patch** : `97d9ab1669c5a998755b7da526dedebc3f0ad0b3e55718bd0b4874b9e4ad9bc7`

### Variante firmware `42.03.33.42_NAC-r0`

Les blocs ARM patchés sont identiques à ceux du 44.07 ; seuls les offsets et quelques octets originaux diffèrent (notamment le `BL` final de `getVisibleArea` : `075effeb` en 42.03 contre `8158ffeb` en 44.07).

| Fichier | Fonction | Offset 42.03 | Original (hex) | Patché (hex) | SHA-256 post-patch |
|---|---|---|---|---|---|
| `libCarPlayHMILib.so.1.0.0` | `isOffsetNeeded()` | `0x031ef8` | `0170a093` | `0070a093` | `917fee1acec675791bf4136f781aa15d4f66770507a8aac82464617abd00d59c` |
| | `getVisibleArea(bool)` | `0x03de64` | `0120a01308109ce50220a0030500a0e1cce18de5075effeb` | bloc 24 o identique au 44.07 | |
| | `getScreenSize(ScreenStatus)` | `0x041734` | `f04f2de981df4de2ec6b9fe5137e8de2e83b9fe560808de2` | bloc 24 o identique au 44.07 | |
| `libCarPlayAL.so.1.0.0` | `setScreenType` 12,3" | `0x0b936c` | `b780a0e3` | `128ea0e3` | `950a43cf6b5749dc0ac19bd9c60105d358f659d1d7d32aa1bf528fd64c1cecac` |
| | `setScreenType` 10,25" | `0x0ba004` | `9980a0e3` | `f380a0e3` | |
| `libHMIInternalApplication.so.1.0.0` | `isStatusLineAllowed()` | `0x01dd0c` | bloc 48 o byte-identique au 44.07 | bloc 48 o identique au 44.07 | `363824b54d7e00b7912abb760b5cc531b3ad0b357bcada79eefcb888784507c0` |
| `libPhoneHMILib.so.1.0.0` | `sltShowCarPlayMainScreen(bool)` | `0x057b6c` | `34609605` | `30609605` | `a1660005a43683c82f8c7d21c7610343f9153a3c91f08c2e07215938f0f4fb51` |

---

## 4. Points de montage sur le NAC (eMMC)

- **`/`** : partition système rootfs (contient `/usr/share/ovip/...` et `/usr/lib/ovip/...`).
- **`/mnt/mmc_ovip`** : partition `/dev/mmcblk1p2` montée en `ext4` **lecture seule** (`ro,noatime,nodiratime`) par `/usr/bin/early-init-storage.sh_eMMC-only`. `/media/datastore` est un lien symbolique vers `/mnt/mmc_ovip/media/datastore` créé par `media-datastore.service`.
- **`/Data/mnt-wt`** : partition persistante `/dev/persist` montée en écriture (*write-through*), idéale pour stocker la sauvegarde `/Data/mnt-wt/extended_carplay_backup/`.
