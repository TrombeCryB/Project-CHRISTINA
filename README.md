<p align="center">
  <strong>English</strong> |
  <a href="docs/README.zh-CN.md">简体中文</a> |
  <a href="docs/README.ja.md">日本語</a> |
  <a href="docs/README.ko.md">한국어</a>
</p>

# Project CHRISTINA — Makise Kurisu Multi-Skin Live2D Desktop Pet

> **STEINS;GATE · Makise Kurisu / 牧瀬紅莉栖 (Amadeus · Divergence 1.048596)**  
> A cross-platform (Windows x64 & Apple Silicon macOS) **Live2D Desktop Companion** powered by **Steins;Gate Re:Boot official E-mote HD artwork**, **10 hot-swappable skins** sharing the official HD head & GPU face-clipped expression rig, **130 offline voices** (120 authentic 2009 Asami Imai lines + 10 unique Amadeus/Agent event clips), and an **optional Amadeus AI Brain** with local VLM (`.gguf`) import, explicitly authorized screen/system awareness, and optional local Kurisu AI voice synthesis.

---

## Visual Showcase

### All 10 Unified Re:Boot HD-Head Live2D Skins (Live WebGL GPU Rendering)
![All 10 Live2D Skins](09_QA_Report/live_10_skins_montage.png)

### Steins;Gate Re:Boot Native Full-Body Skins & Official Dual Arm Poses (Relaxed / Arms Crossed)
![Re:Boot Full-Body Live2D Skins & Poses](09_QA_Report/e2e_reboot/reboot_fullbody_montage.png)

### Steins;Gate Re:Boot Native HD Facial Expressions (GPU Face-Clipped Multiply Blush & Gloom)
![Re:Boot 12 Facial Expressions](09_QA_Report/e2e_reboot/reboot_12_expressions_montage.png)

---

## Core Features

1. **Unified Official Re:Boot E-mote HD Rig Across All 10 Skins**
   - Every single one of the **10 hot-swappable skins** shares the **Steins;Gate Re:Boot 1024×1024 HD head & 3-part back hair** with seamless Nano Banana 3 shoulder/collar completion and unified E-mote 2.5D rigging (zero broken arm-folding distortion).
   - **GPU Face-Clipped Expression Variants**: `facedetail blush`, `facedetail gloom`, `front hair shadow`, and `facedetail tears` are hardware-masked to `ArtMeshFace` with `Multiply` blending inside WebGL — zero blush bleed even at maximum head turn.
   - **Official Dual Arm-Pose Switching**: `Skin_08_Reboot_Default` and `Skin_09_Reboot_LabCoat` support seamless official `Relaxed` ↔ `Arms Crossed` transitions (`ParamPoseRelaxed` / `ParamPoseCrossed`).
   - **10 Included Skins**:
     - `Skin_08_Reboot_Default` — Steins;Gate Re:Boot Official Casual *(Default, native dual arm poses)*
     - `Skin_09_Reboot_LabCoat` — Steins;Gate Re:Boot Official Lab Coat *(native dual arm poses)*
     - `Skin_00_Default` — Classic Casual (white shirt, red tie, khaki jacket, shorts, tights, boots)
     - `Skin_01_LabCoat` — Future Gadget Lab White Coat
     - `Skin_02_Maid` — MayQueen Maid Outfit with aligned headdress
     - `Skin_03_Swimsuit` — Sporty Black & Crimson Swimsuit
     - `Skin_04_Winter` — Akihabara Winter Jacket & Knit Crimson Scarf
     - `Skin_05_SERN` — SERN Tactical Techwear Jacket & ID Badge
     - `Skin_06_Pajamas` — Ivory Home Pajamas with Burgundy Piping
     - `Skin_07_EveningDress` — Burgundy Halter Evening Gown

2. **130 Offline Voices + Real-Time FFT Vowel Lip-Sync**
   - **120 authentic 2009 Asami Imai (今井麻美) original Kurisu voices** (categorized across nickname retorts, tsundere banter, shy reactions, daily care, and iconic science quotes) + **10 unique Amadeus/desktop-pet event clips**.
   - Every voice is loudness-normalized (`-16 LUFS`), bundled offline with precomputed 30fps RMS envelopes, Japanese + Chinese subtitles, and tagged across **12 offline situational reaction buckets** (`coding`, `error`, `late_night`, `tired`, `praise`, `scold`, `gaming`, `idle`, `curious`, `greeting`, `shy`, `science`).

3. **Clean, Distraction-Free Desktop UX**
   - **Full-Body / Bust (VN Close-Up)** one-click view switching.
   - **Hideable UI Chrome**: Both the bottom-left status chip (hidden by default) and the **5 right-side floating quick buttons** can be toggled on/off anytime from **Settings** or the **System Tray** (right-click Kurisu or use the tray icon to reopen the panel anytime).
   - Precision alpha click-through, DPI-safe smooth window dragging (no High-DPI window creep on Windows), global cursor eye/head tracking, adaptive FPS (`60 / 30 / 15`), and global hotkeys (`Cmd/Ctrl + Shift + H` hide/show, `Cmd/Ctrl + Shift + L` click-through lock).

---

## Quick Start

### Windows PC & macOS (Run from Source)

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

> **Windows Silent Launcher**: Double-click `07_Desktop_App/Launch_CHRISTINA.vbs` to start Kurisu silently with no terminal window.

### Package Native Apple Silicon Mac App (M1 / M2 / M3 / M4 Max `.dmg` & `.zip`)

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:mac
```

All 10 `.p2lrt` Live2D models, 130 `.mp3` voices, WebAssembly runtime (`p2l_runtime.wasm`), and `local_tts_server.py` are bundled cleanly with zero native C++ Node addons. Output is written to `10_Deliverables/electron-dist/`.

### Package Windows Installer (`.exe`)

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:win
```

### Run Automated Tests

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm test
```

---

## Optional Feature: Amadeus AI Brain & Local Model / Kurisu Voice Weights

> **Strictly Optional & Privacy-First**: The core desktop pet works **100% offline with zero GPU/API requirements**. All AI networking, screen vision, system telemetry, and local AI voice weights are **OFF by default** and activate only when you explicitly enable and authorize them in the **`AI大脑&TTS`** tab.

### 1. Connect an LLM / Vision Model (VLM)

Open the control panel (right-click Kurisu) → **`AI大脑&TTS`** tab:

- **Option A — OpenAI-Compatible API (Cloud or Local Server)**:
  - One-click presets for **Ollama** (`http://127.0.0.1:11434/v1`), **LM Studio** (`http://127.0.0.1:1234/v1`), **OpenAI**, **DeepSeek**, and **Gemini**.
  - Any vision-capable model (e.g., `qwen2.5-vl:7b`, `gpt-4o-mini`, `gemini-2.5-flash`) automatically understands authorized screen snapshots.
- **Option B — Direct Local `.gguf` Model Import (Built-in `llama-server` Launcher)**:
  1. Install [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (`brew install llama.cpp` on Mac, or download Windows release with `llama-server.exe`).
  2. Click **Import Model (`.gguf`)** and optionally **Import Vision Projector (`.mmproj.gguf`)** to enable offline screen vision.
  3. Click **Start Local Model** — CHRISTINA launches a local-only `127.0.0.1:38276` server with GPU offload (`-ngl 99`, Metal on Apple Silicon / CUDA or Vulkan on Windows).

### 2. Explicit Privacy Authorizations (Default: ALL OFF)

- **Screen Vision (`allowScreenVision`)**: When checked, captures a compressed local screenshot (`1024×576` JPEG) *only* when you click **"Look at Screen/Status"** or when periodic observation triggers, sending it solely to your chosen endpoint (or 100% local GGUF server).
- **System Telemetry (`allowSystemTelemetry`)**: Read-only local status (foreground app name, CPU/RAM usage, idle seconds, local hour). Click **"Preview Telemetry"** anytime to inspect the exact string sent.
- **Auto Periodic Observation**: Optionally reacts every `15s–300s` based on what you're doing (coding, debugging errors, late-night work, gaming, etc.).

### 3. 3-Tier Speech Output (Including Optional Local Makise Kurisu AI Voice Weights)

How real-time custom speech works: the LLM/VLM outputs structured JSON (`expression`, `motion`, `replyJp`, `replyCn`, `fallbackVoiceTag`), which is then passed to your chosen speech tier:

| Tier | Speech Mode | Setup & Behavior |
| :--- | :--- | :--- |
| **Tier 1 (Default)** | **Offline 2009 Original Voices (120 lines)** | **Zero setup, 0 VRAM.** Instant authentic Asami Imai situational voice matching + live AI Japanese/Chinese subtitles + FFT lip-sync. |
| **Tier 2 (Optional)** | **Local Kurisu AI Voice Weights** | Synthesizes *any* dynamic line spoken by the AI in Makise Kurisu's voice using `08_Automation/local_tts_server.py` (`127.0.0.1:38275`). Supports **`starrydark/Makise_Kurisu_Qwen3_TTS`** (PyTorch CUDA / Apple Silicon MPS) or a local **GPT-SoVITS** server URL. Auto-falls back to Tier 1 if offline. |
| **Tier 3 (Optional)** | **Colab Gradio Cloud TTS** | Connects to a remote Gradio endpoint (`kurisu` / `amadeus` / `phone` timbre) with automatic offline fallback. |

#### Setting Up Optional Local Kurisu AI Voice Weights

```bash
# 1. Install Python 3.10+ and PyTorch (CUDA on Windows NVIDIA or MPS on Apple Silicon Mac)
pip install torch torchaudio transformers accelerate soundfile

# 2. Download Makise Kurisu Qwen3-TTS weights from Hugging Face (or prepare your GPT-SoVITS folder)
#    e.g. starrydark/Makise_Kurisu_Qwen3_TTS -> save to a local directory

# 3. In Project CHRISTINA -> AI大脑&TTS -> select "Local AI Weights" ->
#    click "Import Weight Directory" -> click "Start Voice Service"
#    (or run manually: python 08_Automation/local_tts_server.py --weights /path/to/weights)
```

### Hardware & Configuration Requirements

| Usage Mode | Minimum / Recommended Hardware | Software Requirements |
| :--- | :--- | :--- |
| **Base Desktop Pet + 130 Offline Voices** | Any Windows 10/11 x64 or Apple Silicon Mac (4 GB RAM, integrated GPU) | None (prebuilt app) or Node 20 + pnpm |
| **Cloud LLM/VLM API + Offline 2009 Voices** | Same as Base (0 GB local VRAM) | API Key (OpenAI / DeepSeek / Gemini) |
| **Local 7B LLM/VLM (`GGUF` + `mmproj`)** | **Windows**: NVIDIA GPU ≥ 8 GB VRAM (RTX 3060/4060+)<br>**Mac**: Apple Silicon ≥ 16 GB Unified Memory (M1/M2/M3/M4 Pro/Max recommended) | `llama.cpp` (`llama-server`) or Ollama / LM Studio |
| **Local Kurisu AI Voice Weights (`Qwen3-TTS` / `GPT-SoVITS`)** | **Windows**: NVIDIA RTX ≥ 8 GB VRAM (CUDA)<br>**Mac**: Apple Silicon ≥ 16 GB Unified Memory (M1/M2/M3/M4 Max MPS)<br>*(CPU fallback works but takes ~8–20s per sentence)* | Python 3.10+, PyTorch, Transformers / GPT-SoVITS + downloaded voice weights |
| **Full Local VLM + Local Kurisu AI Voice Simultaneously** | **Windows**: ≥ 16 GB VRAM (RTX 4080/4090) or 32 GB RAM<br>**Mac**: **M1/M2/M3/M4 Max ≥ 32 GB Unified Memory** (ideal) | `llama.cpp` + Python 3.10+ PyTorch |

---

## Local Agent HTTP / WebSocket API (`127.0.0.1:38274`)

```bash
TOKEN=$(cat ~/.christina/api_token)

# Health & live status
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:38274/api/status

# Trigger Tsundere expression + matched 2009 voice
curl -X POST http://127.0.0.1:38274/api/expression \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"expression":"Tsundere","playVoice":true}'

# Hot-swap skin (zero drift, live pose transfer)
curl -X POST http://127.0.0.1:38274/api/skin \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"skinId":"Skin_09_Reboot_LabCoat"}'
```

---

## Repository Structure

| Directory | Contents |
| :--- | :--- |
| `01_Master_Artwork/` | Canonical master references & turnaround sheets |
| `02_Skins/` | Source artwork & 256×256 thumbnails for all 10 skins |
| `03_RGBA_Layers/` | Official Re:Boot HD head (`head_reboot/`), back hair (`hair_back_reboot/`), E-mote skin layers & 7 props |
| `04_Master_PSD/` | 10 editable layered sRGB `.psd` master files |
| `05_Live2D_Models/` | Exported Cubism `.moc3`, `.cmo3`, `.physics3.json`, `.model3.json`, `rig_manifest.json` |
| `06_Runtime_Models/` | Compressed `.p2lrt` models + 130 normalized `.mp3` voice bank (`voices_manifest.json`) |
| `07_Desktop_App/` | Electron 35 + React 19 + TypeScript 5.8 + WebGL/WASM Live2D Desktop App + Amadeus AI Brain |
| `08_Automation/` | E-mote layer builder, PSD builder, PSD2Live MCP rigging, 2009 voice pack builder, `local_tts_server.py`, Playwright QA |
| `09_QA_Report/` | Live GPU render montages, automated QA reports & metrics |
| `docs/` | Multilingual READMEs (`zh-CN`, `ja`, `ko`) |

---

## Documentation & Licenses

- [TECH_STACK.md](TECH_STACK.md)
- [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
- [ASSET_MANIFEST.json](ASSET_MANIFEST.json)
- [09_QA_Report/QA_TEST_REPORT.md](09_QA_Report/QA_TEST_REPORT.md)

> **Fan Project Notice**: *Steins;Gate* and *Makise Kurisu* are the intellectual property of MAGES. / 5pb. / Nitroplus. This project is a non-commercial fan-made desktop companion created for research and personal use.
