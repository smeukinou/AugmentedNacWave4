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
| **Fenêtre Wayland `parkaid`** | `1280×720` (centrée `x=320..1600`) | Identique (`1280×720`) |
| **Zones affichées (QML `DRIVE_0158`)** | `819×624` (gauche) + `333×624` (droite) | Identiques (bandeaux clim Z5 préservés) |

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
| **Shader d'affichage (`libVP2.so` / `libxsg.so`)** | Shader binaire précompilé (`glProgramBinaryOES` / `glShaderBinary`), copie bilinéaire simple | Remplacé à la volée par GLSL ES 2.0 compilé sur GPU Vivante (`libGLSLC.so`) : **`shader=bicubic`** (défaut) / `sharp` / `easu` / `stock` + `rcas` (Luma CAS), `denoise`, `range` et grading ; `u_textureSize` est fourni par `CRenderBase::drawQuad` |
| **Fenêtre Wayland `parkaid`** | `1280×720` (centrée `x=320..1600`) | Identique (`1280×720`) |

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
| `libbetter_camera.so` (compilé GLIBC 2.4, VP1+VP2) | `cc49591c271c3d4d8d4fef06957027ce0c2f3eaa44a8180b71b21f71e085d604` |
