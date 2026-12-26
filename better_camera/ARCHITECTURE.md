# Architecture VisioPark 1 & VisioPark 2 — NAC Wave4 (`44.07.33.32_NAC-r0`)

Ce document détaille la chaîne complète de rendu caméra, les traitements effectués et les tailles de surfaces en jeu pour **VisioPark 1** et **VisioPark 2**, ainsi que le rôle exact de `better_camera`.

---

## 1. VisioPark 1 (`libVP1.so` + `libvpcore_*.so` + `libvpsm_*.so`) — Caméra arrière seule

Sur VisioPark 1, la caméra arrière analogique arrive directement sur le NAC. **Le NAC effectue lui-même** le désentrelacement, le redressement fisheye, la reconstitution 360° et la gestion du timeout d'immobilité.

```mermaid
flowchart TD
    A["Caméra arrière analogique\n640×480 (NTSC) / 704×576 (PAL)"] --> B["libVP1.so (CCaptureVFLBase)\nDésentrelacement IPU (/dev/mxc_ipu)\n→ glTexDirectVIVMap"]
    B --> C["libvpcore_g1N / g2N / g2P.so\nPasse 1 (s4_lut) : redressement fisheye\nStock : FBO 512×390 (main) + 208×390 (360°)\nBetter Camera : FBO 819×624 + 333×624"]
    C --> D["libvpcore_*.so\nPasse 2 (fade_factor) → Fenêtre Wayland 1280×720\nBetter Camera : Luma CAS / RCAS + grading en 1:1"]
    E["libvpsm_g1N / g2N.so\nMachine à états + timeout 360°\nBetter Camera : eng_VPSM_Step (keep_360=1)"] --> C
    D --> F["DRIVE_0158SkinLogic.qml (stock)\nMasques 819×624 + 333×624\nÉcran WHD 1920×720 (bandeaux clim Z5 intacts)"]
```

### Tailles de surfaces en jeu (VisioPark 1, écran WHD `1920×720`, DPI `×1,6`)

| Étape | Stock | Avec `better_camera` |
|---|---|---|
| **Entrée capteur (texture OpenGL)** | `640×480` (NTSC) / `704×576` (PAL) | Identique (`640×480` / `704×576`) |
| **FBO vue principale (`s4_lut`)** | `512×390` (perte verticale `480/576 → 390`) ; vue zoomée `512×288` | **`819×624`** (`scale=1.6`, 1:1 avec l'écran) ; vue zoomée native par défaut (`hires_zoom=0`), ou normalisée `819×624` avec `hires_zoom=1` |
| **FBO panneau 360° (`s4_lut`)** | `208×390` | **`333×624`** (`scale=1.6`, 1:1 avec l'écran) |
| **Fenêtre Wayland `parkaid`** | `1280×720` (centrée `x=320..1600`) | **`1920×720`** plein écran WHD (`fullscreen=1`, bandeaux clim Z5 masqués via `libbetter_camera_hmi.so` sans modifier `libHMIInternalApplication.so`) |
| **Zones affichées (QML `DRIVE_0158` & Park Assist `0166`/`0167`/`3644`/`3783`)** | `819×624` (gauche) + `333×624` (droite) | **`1536×624`** (vue principale `x=12..1548`, lignes de trajectoire verrouillées pixel-pour-pixel) + **`333×624`** (panneau 360° natif 1:1, `x=1575..1908`) ; barre du bas `96 px` et overlays Park Assist préservés |
| **Correction couleurs VP1 (360° & zoom)** | — | L'upscaling `hires` s'applique **uniquement** dans `glFramebufferTexture2D` sur les vrais FBO (jamais sur les LUT `s4_lut` ni les textures uploadées via `glTexSubImage2D`) |

---

## 2. VisioPark 2 (`libVP2.so` + `libxsg.so`) — Caméras avant & arrière

Sur VisioPark 2, un **calculateur externe dédié (ECU VisioPark 2)** reçoit les caméras avant/arrière et **effectue lui-même** le redressement fisheye, le stitching 360° et le timeout d'immobilité (via le bus CAN). Le NAC reçoit un flux vidéo analogique **déjà composé** et agit comme un afficheur OpenGL.

```mermaid
flowchart TD
    A["Calculateur externe VisioPark 2\n• Redressement fisheye\n• Reconstitution 360° + timeout immobilité\n• Sortie vidéo analogique composée"] --> B["libVP2.so (CVP2Capture / CCaptureVFLBase)\nCapture /dev/video0 + IPU /dev/mxc_ipu\n→ glTexDirectVIVMap (ex. 720×480 / 704×576)"]
    B --> C["libVP2.so (CVP2Renderer / CRenderBase)\n+ libxsg.so (glProgramBinaryOES / glShaderBinary)\nBetter Camera : GLSL Bicubic / Sharp / EASU + Luma CAS, denoise, range, grading"]
    C --> D["Fenêtre Wayland parkaid 1280×720\nZones QML 819×624 + 333×624\nÉcran WHD 1920×720 (bandeaux clim Z5 intacts)"]
```

### Tailles de surfaces et limites (VisioPark 2)

| Étape | Stock | Avec `better_camera` |
|---|---|---|
| **Entrée flux ECU VP2 (`/dev/video0`)** | **`720×480`** (NTSC, format `0x8fc3` = `GL_VIV_UYVY` confirmé en live via `glTexDirectVIVMap`) ou `720×576` (PAL) | Identique (désentrelacement matériel `/dev/mxc_ipu` pilotable via `deinterlace=` dans `CCaptureVFLBase::initIPU`, défaut firmware = `2` / `LOW_MOTION`) |
| **Redressement / FBO 360° / Timeout 360°** | Calculé dans le **boîtier externe VisioPark 2** | **Non modifiable depuis le NAC** (`libVP2.so` ne fait pas le calcul 360° et n'utilise pas `libvpsm`) |
| **Shader d'affichage (`libVP2.so` / `libxsg.so`)** | Shader binaire précompilé (`glProgramBinaryOES` / `glShaderBinary`), copie bilinéaire simple | Remplacé à la volée par GLSL ES 2.0 spécialisé compilé sur GPU Vivante (`libGLSLC.so`) : **`shader=sharp`** (défaut en `fullscreen=2`) / `stock` / `bicubic` / `easu` + `rcas` (`rcas_taps=2\|3`, UVs précalculées en vertex shader), `light_360`, `denoise`, `range` + `black` fusionnés côté CPU, calculs couleur `lowp` |
| **Fenêtre Wayland `parkaid`** | `1280×720` (centrée `x=320..1600`) | **`fullscreen=1`** (`1920×720` natif GPU : `1536×624` + `333×624`) ou **`fullscreen=2`** (défaut, **30 FPS** avec `shader=sharp` : surface GPU `1280×720` remappée `1024×624` + `222×624` et étirée matériellement en `1920×720` par Wayland/IPU) |
| **Raccourci double-clic touche piano Voiture & `getVisibleArea`** | — (menu Voiture `DRIVE_0001` uniquement ; `getVisibleArea` = `1280×720`) | `libbetter_camera_drive.so` (`LD_PRELOAD` sur `ovip-sys-veh-drive-app.service`, **0 patch binaire** sur `libDriveHMILib.so.1.0.0`) : (1) retourne `QRect(0, 0, 1919, 719)` dans `HMITransitionHandler::getVisibleArea()` quand `fullscreen=1` ; (2) intercepte `CmdManager::sltInputCmdReceived` (`INTER_HMI_OPEN_DRIVE = 22`) avec garde automatique VP2 (`getGsrv2Presence() == 1 \|\| getPvcMenuConfiguration() != 0`, 100 % transparent sur VP1) puis déclenche `CHMIPASAdaptor::setPVCVideoStatus(1)` (+ `HMITransitionHandler::setAcvnVParkByDrvr(true)` si `getGsrv2Presence() == 1`) sur double-clic ≤ `double_click_ms` |

---

## 3. Empreintes SHA-256 de référence (`44.07.33.32_NAC-r0`)

| Fichier | SHA-256 |
|---|---|
| `/usr/bin/ovip/Vehicle/parkaid` | `19aefbd53c39feb94f37629f03f90420604eb1fc9821884b18c690840a32f593` |
| `/usr/lib/ovip/Vehicle/libVP1.so` | `e1942467c78c3b89fc57eece72827c8974f2e0452c822e1787ef9af35ff5b1e2` |
| `/usr/lib/ovip/Vehicle/libVP2.so` | `ca067fc0bae2775828145068d0c1e05211ab9157a53ea430143ed87cfd845e78` |
| `/usr/lib/libxsg.so` | `d4e36b40d6bb0c3ef0cea7b7c4387666bdeafde0489e2d8145120881e2bc3c5a` |
| `/usr/lib/ovip/Vehicle/libvpcore_g1N.so` | `ccfddb853b7bcd0d83e975f22e14084bd164b8ec7b9bc8fc97be74d29af739eb` |
| `/usr/lib/ovip/Vehicle/libvpcore_g2N.so` | `855491ba375e18817ab2c4c111338ddb771a69b6020c73da4f275009dfd883cd` |
| `/usr/lib/ovip/Vehicle/libvpcore_g2P.so` | `f3946b3e239be504a3e44a42fe945567e950a4b0d3e9014a535d8c098fdf07cf` |
| `/usr/lib/ovip/Vehicle/DriveHMILib/libDriveHMILib.so.1.0.0` (stock, non modifié) | `03b6472bcb1bad9db5e9ed1c9e8315f31e80defd60f7a535bee4751df21cd248` |
| `DRIVE_0158SkinLogic.qml` (stock) | `7e98c33d35bcdbb65cea18cd7afc046ef8594cbd00448af4f764211478f1fe50` |
| `DRIVE_0158SkinLogic.qml` (plein écran `1920×720`) | `5cb648bd6f0af2a6ecde8b409649486ac04ee1bc771a8bd7fe518d8b777b998f` |
| `DRIVE_0166SkinLogic.qml` (Park Assist + VisioPark, plein écran `1920×720`) | `b85070c9d9db82b17be59224337c476dfe537f69ff09e47469233ff1a885df13` |
| `DRIVE_0167SkinLogic.qml` (Park Assist + VisioPark, plein écran `1920×720`) | `e104a5adae94946d34bf51ff68895c76cd1e0c7002c09e2437783fd218c771d5` |
| `DRIVE_3644SkinLogic.qml` (Full Park Assist ACPK, plein écran `1920×720`) | `dd2686750d70a2dd5203e694e4ecf6d2c7f741c85cab7ae18465f103f71e99eb` |
| `DRIVE_3783SkinLogic.qml` (Park Assist Gen2, plein écran `1920×720`) | `ce3f8ebde52119b62d0efa502941a38e38b3c341fd88e4b817bcc9460342bb26` |
| `libbetter_camera.so` (compilé GLIBC 2.4/2.17, VP1+VP2, shaders spécialisés + vertex-UV + `lowp` + `light_360` + `fullscreen=2` + profileur `eglSwapBuffers`) | `c2d5eb46a921e351a4dcd040b73a148d183c4350ae324fc4a1a8f1229f5b795c` |
| `libbetter_camera_hmi.so` (compilé GLIBC 2.4, masquage Z5 sur `DRIVE_0158` & Park Assist `0166`/`0167`/`3644`/`3783`) | `3ec14191cafe1a408b9790c2bcf56d859c556af28a2841fddb70eaeabb42de83` |
| `libbetter_camera_drive.so` (compilé GLIBC 2.4/2.17, `getVisibleArea` 1920×720 + double-clic VP2) | `b974e96b451fbeec34ba819913af62f89b65c49eee1d56419dc8dfbf267fcae8` |
