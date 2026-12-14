# Project CHRISTINA — Makise Kurisu Multi-Skin Live2D Desktop Pet

> **STEINS;GATE · Makise Kurisu / 牧瀬紅莉栖 (Amadeus · Divergence 1.048596)**  
> A full-featured, multi-skin **Live2D Desktop Pet** with real **15-bone articulated skeleton animation** (torso, arms, forearms, hands, thighs, calves, feet), **20 continuous blendable expressions** with native face-clipped Live2D blush/tears/sweat, **32 authentic Steins;Gate Japanese AI voices** synthesized from `starrydark/Makise_Kurisu_Qwen3_TTS` with real-time FFT lip-sync, and an authenticated local HTTP/WebSocket Agent control API.

---

## Visual Showcase

### Steins;Gate Re:Boot Native Full-Body Live2D Skins (Real WebGL GPU Rendering)
![Re:Boot Full-Body Live2D Skins & Poses](09_QA_Report/e2e_reboot/reboot_fullbody_montage.png)

### Steins;Gate Re:Boot Native HD Facial Expressions (1:1 E-mote Resolution)
![Re:Boot 12 Facial Expressions](09_QA_Report/e2e_reboot/reboot_12_expressions_montage.png)

### Classic 8 Hot-Swappable Live2D Skins (All 10 Skins Hot-Swappable)
![All 8 Live2D Skins](09_QA_Report/live_8_skins_montage.png)

### All 20 Close-Up Expressions (Native Face-Clipped Blush, Tears & Sweat Under Front Hair)
![All 20 Expressions Close-Up](09_QA_Report/all_20_expressions_closeup.png)

### Full-Body Articulated Torso, Arm, Hand & Leg Choreography
![Full-Body Limb Motions](09_QA_Report/body_limb_motions_montage.png)

<p align="center">
  <img src="09_QA_Report/e2e_screenshots/showcase_01_Tsundere_Voice.png" width="38%" alt="Tsundere Japanese Voice & Shy Knees-In Pose" />
  &nbsp;&nbsp;&nbsp;
  <img src="09_QA_Report/e2e_screenshots/showcase_02_Happy_DrPepper.png" width="38%" alt="Happy Dr Pepper Pose & Voice" />
</p>

---

## Core Features

1. **Real Commercial-Grade Live2D Rigging (96 Parameters · 15-Bone Skeleton)**
   - Unified `1664×2496` character canvas with native `1024×1024` supersampled HD head layers shared across all 8 skins for zero-drift hot-swapping.
   - Smooth Steins;Gate anime eye & eyelash geometry, zero-seam front hair, anatomical collar/scarf neck Z-order, and **native face-clipped Live2D expression variants** (`ParamBlush`, `ParamTears`, `ParamSweat`) rendered inside WebGL beneath front hair.
   - Rigged via headless **PSD2Live 3.13.2 MCP** (`modern-full` + `skeleton_auto`), exporting:
     - Editable layered RGB `.psd` masters (`04_Master_PSD/`)
     - Live2D Cubism `.moc3`, `.model3.json`, `.physics3.json`, `.cdi3.json`, and `.cmo3` projects (`05_Live2D_Models/`)
     - MIT-licensed WebGL/WASM `.p2lrt` runtime rigs (`07_Desktop_App/public/models/`) for zero-restriction out-of-the-box execution.

2. **Full-Body Expression & Speech-Synchronized Animation**
   - Every single one of the **20 expressions** (`Neutral`, `Thinking`, `Curious`, `Confused`, `Surprised`, `Annoyed`, `Angry`, `Tsundere`, `Embarrassed`, `Smirk`, `Smile`, `Happy`, `Laugh`, `Sad`, `Crying`, `Tired`, `Sleepy`, `Disdain`, `Focused`, `Determined`) drives matched **torso lean/sway, arm/forearm/hand gestures, and leg/knee/foot stances** (`ParamSkelUpperBody`, `ParamSkelLowerBody`, `ParamArmLA/LB/HandL`, `ParamArmRA/RB/HandR`, `ParamLegLA/LB/FootL`, `ParamLegRA/RB/FootR`, `ParamSkelKneesIn`, `ParamBodyLean`).
   - Live speech energy modulates conversational arm gestures, head nods, and knee weight shifts in sync with Japanese dialogue.
   - **19 desktop motion clips** (`greeting`, `think`, `arms_crossed`, `hair_tuck`, `stretch`, `yawn`, `sit_edge` with swinging legs, `desk_sleep`, `laptop_work`, `read_notes`, `check_phone`, `drink_dr_pepper`, etc.) + **7 toggleable props** (Dr Pepper, flip phone, research notebook, laptop, headphones, Divergence Meter, lab flask).

3. **10 Pixel-Aligned Hot-Swappable Skins (2 Re:Boot Official Native + 8 Classic)**
   - `Skin_08_Reboot_Default` — **Steins;Gate Re:Boot Official Casual** (Default, 1:1 native huke E-mote HD face & full body)
   - `Skin_09_Reboot_LabCoat` — **Steins;Gate Re:Boot Official Lab Coat** (1:1 native huke E-mote HD face & lab coat)
   - `Skin_00_Default` — Classic Kurisu (white shirt, red tie, khaki jacket, black shorts, tights, boots)
   - `Skin_01_LabCoat` — Future Gadget Lab white lab coat
   - `Skin_02_Maid` — Classic black & white lace maid outfit with headdress
   - `Skin_03_Swimsuit` — Sporty black & crimson one-piece swimsuit
   - `Skin_04_Winter` — Winter jacket & knit crimson scarf
   - `Skin_05_SERN` — SERN tactical white/crimson jacket & ID badge
   - `Skin_06_Pajamas` — Cream loungewear pajamas with burgundy piping
   - `Skin_07_EveningDress` — Wine-red halter-neck evening gown

4. **32 Authentic Steins;Gate Japanese AI Voices + Real-Time FFT Lip-Sync**
   - Synthesized via `starrydark/Makise_Kurisu_Qwen3_TTS` (speakers: `kurisu`, `amadeus`, `phone`) and loudness-normalized to `-16 LUFS`.
   - 20 expression-matched lines + 12 event/Agent lines (startup greeting, Amadeus boot, phone call, Dr Pepper celebration, head-poke tsundere, spam annoyance, `ぬるぽ→ガッ！`, Agent working/done/error alerts) with Japanese display + concise Chinese subtitle gloss.
   - Web Audio `AnalyserNode` real-time vowel lip-sync (`ParamMouthOpenY` + `ParamA/I/U/E/O`) + precomputed 30fps RMS envelopes + optional live Colab Gradio TTS bridge.

5. **Transparent Desktop Pet UX & Local Authenticated Agent API**
   - Frameless transparent always-on-top Electron window with triangle/alpha click-through hit-testing, global cursor eye/body tracking, smooth dragging, system tray, control panel, and adaptive FPS (`60 / 30 / 15`).
   - Global hotkeys: `Cmd/Ctrl + Shift + H` (toggle visibility), `Cmd/Ctrl + Shift + L` (toggle click-through lock).
   - Local-only (`127.0.0.1:38274`) Bearer-authenticated HTTP & WebSocket API (`~/.christina/api_token`) validated with Zod and rate-limited.

---

## Quick Start

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

### Build macOS Apple Silicon (M1 / M2 / M3 / M4) App Bundle (`.dmg` / `.zip`)

```bash
cd 07_Desktop_App
pnpm install
pnpm package:mac
```

All 10 Live2D `.p2lrt` models (including both Steins;Gate Re:Boot native skins) and the WebAssembly runtime are pre-bundled in `07_Desktop_App/public/` with zero native C++ addons, so `pnpm package:mac` builds a standalone ARM64 `.dmg` and `.zip` directly on Apple Silicon Macs (output in `10_Deliverables/electron-dist/`).

### Run Automated Tests

```bash
cd 07_Desktop_App
pnpm test
```

---

## Local Agent HTTP / WebSocket API Examples

```bash
TOKEN=$(cat ~/.christina/api_token)

# Health & live status
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:38274/api/status

# Trigger Tsundere expression + matched body/arm/leg pose + Japanese voice
curl -X POST http://127.0.0.1:38274/api/expression \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"expression":"Tsundere","playVoice":true}'

# Hot-swap to Lab Coat skin (zero drift, live pose transfer)
curl -X POST http://127.0.0.1:38274/api/skin \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"skinId":"Skin_01_LabCoat"}'

# Report external AI Agent task completion
curl -X POST http://127.0.0.1:38274/api/state \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"agentStatus":"completed"}'
```

---

## Repository Structure

| Directory | Contents |
| :--- | :--- |
| `01_Master_Artwork/` | Canonical front master, 1024×1024 HD head, turnaround views |
| `02_Skins/` | Source & registered full-body artwork for all 10 skins |
| `03_RGBA_Layers/` | Semantic RGBA decomposed layers + `layout.json` manifests + 7 props |
| `04_Master_PSD/` | 10 editable layered RGB sRGB `.psd` master files |
| `05_Live2D_Models/` | Exported Cubism `.moc3`, `.cmo3`, `.physics3.json`, `.model3.json`, `rig_manifest.json` |
| `06_Runtime_Models/` | Voice bank (`voices_manifest.json` + 32 normalized `.mp3` clips) |
| `07_Desktop_App/` | Electron 35 + React 19 + TypeScript 5.9 + WebGL/WASM Live2D Desktop App |
| `08_Automation/` | Layer decomposition, PSD builder, PSD2Live MCP rigging, TTS synthesis & Playwright E2E QA scripts |
| `09_QA_Report/` | Automated metrics (`qa_metrics.json`), `QA_TEST_REPORT.md`, 20-expression & limb-motion montages |

---

## Documentation & Licenses

- [TECH_STACK.md](TECH_STACK.md)
- [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
- [ASSET_MANIFEST.json](ASSET_MANIFEST.json)
- [09_QA_Report/QA_TEST_REPORT.md](09_QA_Report/QA_TEST_REPORT.md)

> **Fan Project Notice**: *Steins;Gate* and *Makise Kurisu* are the intellectual property of MAGES. / 5pb. / Nitroplus. This project is a non-commercial fan-made desktop companion created for research and personal use.
