# Project CHRISTINA — Automated & Visual QA Report (v2.0 Articulated Overhaul)

**Date**: 2026-12-14  
**Platform**: `darwin-arm64` (Apple Silicon macOS)  
**App Runtime**: Electron 35.7.5 + React 19 + TypeScript 5.9 + MIT `p2l_runtime.wasm` WebGL Live2D Renderer  

## 1. Asset, PSD, Live2D Skeleton & Japanese Voice Integrity Audit
- **Layered Master PSD Files (`04_Master_PSD/`)**: 8 / 8 PASS (`1664×2496` RGB 8-bit sRGB, 36–43 semantic layers per skin, zero-seam front hair, anatomical neck-behind-collar Z-order, 44px shoulder-socket overlap).
- **Articulated Live2D Models (`05_Live2D_Models/` & `07_Desktop_App/public/models/`)**: 8 / 8 PASS — rigged via headless **PSD2Live 3.13.2 MCP** (`modern-full` + `skeleton_auto`), generating **96 parameters** (`88` on floor-length `Skin_07_EveningDress`) including **15 articulated armature bones** (`upper_body`, `lower_body`, `head`, `arm_upper_l/r`, `arm_fore_l/r`, `hand_l/r`, `leg_upper_l/r`, `leg_lower_l/r`, `foot_l/r`, `ParamSkelKneesIn`) plus **native face-clipped Live2D variants** (`ParamBlush`, `ParamTears`, `ParamSweat`).
- **Colab Authentic Japanese Kurisu Voice Bank (`starrydark/Makise_Kurisu_Qwen3_TTS`)**: 32 / 32 PASS (20 expression lines + 12 event/Agent lines in authentic *Steins;Gate* Japanese across `kurisu`, `amadeus`, and `phone` speakers, normalized to `-16 LUFS` with 30fps RMS lip-sync envelopes).
- **Independent RGBA Props**: 7 / 7 PASS.

## 2. Unit & Local HTTP API Verification
- **Vitest Suite (`tests/engine.test.ts`, `tests/api.test.ts`)**: **8 / 8 PASS** (includes 1050× state-machine + expression blending + full-body bone clamping + speech-choreography tests, and local HTTP API auth/validation tests).
- **Live Electron HTTP API Checks (`127.0.0.1`)**: **11 / 11 PASS** (401 unauthenticated rejection, 400 Zod malformed payload rejection, 200 authenticated `/api/status`, `/api/skins`, `/api/expressions`, `/api/voices`, `/api/expression`, `/api/skin`, `/api/state`, `/api/speak`).

## 3. Live Electron WebGL Rendering & Stress Tests
| Metric | Result | Target / Notes |
| :--- | :--- | :--- |
| Live Skins Rendered & Captured | **8 / 8** | 43–50 ArtMeshes, 88–96 Live2D parameters per skin |
| Active Render FPS | 60 FPS (idle) / 47 FPS (during rapid stress swaps) | Adaptive 60 / 30 / 15 FPS |
| **100× Live WebGL Skin-Switching Stress Test** | **PASS** (100 swaps in 464 ms) | Avg `4 ms`, Max `70 ms` |
| **JS Heap Memory (Before → After 100 Swaps)** | **168.8 MB → 168.8 MB** | **0.00 MB growth** (GPU & WASM buffers disposed cleanly) |
| **1000× Live Expression + Motion Stress Test** | **PASS** (1000 transitions in 7 ms) | 0 errors, 0 crashes |
| Console / Page Errors | `0` | Clean run |
| **8-Hour Continuous Soak Test** | **NOT RUN (未验证)** | Honestly documented; interactive session cannot wait 8 wall-clock hours |
| **Windows NSIS Installer** | **NOT BUILT ON MACOS HOST** | macOS ARM64 `.dmg` (208 MB) & `.zip` (204 MB) packaged and verified |

## 4. Visual Inspection Evidence & Defects Fixed
1. `09_QA_Report/all_20_expressions_closeup.png` — Zoomed-in 5×4 close-up contact sheet of **all 20 expressions** rendered live in Electron WebGL.
2. `09_QA_Report/body_limb_motions_montage.png` — 4×2 full-body pose comparison (`Neutral`, `Thinking`, `Surprised`, `Angry`, `Tsundere`, `Happy`, `Greeting`, `SitEdge`) verifying visible torso lean, articulated arms/forearms/hands, and knee/leg/foot stances.
3. `09_QA_Report/live_8_skins_montage.png` — All 8 newly rigged skins rendered live in Electron WebGL.
4. `09_QA_Report/e2e_screenshots/expr20/winter_tsundere_closeup.png` — Direct visual regression check on `Skin_04_Winter` with `Tsundere` blush and crimson knit scarf.
5. **Visual & Animation Defects Diagnosed & Resolved**:
   - **Out-of-bounds Blush**: Deleted floating DOM `<svg className="expr-accent-layer">` ellipses completely; replaced with native Live2D face-clipped `ParamBlush`, `ParamTears`, and `ParamSweat` layers rendered inside WebGL beneath front hair.
   - **Notched / Misaligned Eyes**: Rebuilt 2×-supersampled continuous *Steins;Gate* upper/lower eyelashes, eyelid folds, almond sclera, irises, and eyebrows matched pixel-for-pixel to `Master_Head_HD.png`, eliminating bangs bite-holes and W-shaped Angry lash distortion.
   - **Hair Seams & Neck Z-Order**: Eliminated temple 50%/50% alpha split seam, tapered the right side-hair lock smoothly into a pointed anime tip, and placed `neck` beneath collars and scarves across all 8 skins.
   - **Static Body / Duplicate Hands / Shoulder Cracks**: Enabled `PSD2Live` MCP `skeleton_auto` (15 articulated bones), eliminated hand-to-thigh layer leaks, separated jacket coat-tails from forearms, added 44px shoulder-socket tuck overlap, and choreographed distinct torso, arm, and leg poses + speech-synchronized gestures across all 20 expressions and 19 motions.
