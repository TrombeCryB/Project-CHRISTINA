<p align="center">
  <strong>English</strong> |
  <a href="docs/README.zh-CN.md">简体中文</a> |
  <a href="docs/README.ja.md">日本語</a> |
  <a href="docs/README.ko.md">한국어</a>
</p>

# Project CHRISTINA — Makise Kurisu Multi-Skin Live2D Desktop Pet

> **STEINS;GATE · Makise Kurisu / 牧瀬紅莉栖 (Amadeus · Divergence 1.048596)**  
> A cross-platform (Windows x64 & Apple Silicon macOS) **Live2D Desktop Companion** powered by **Steins;Gate Re:Boot official E-mote HD artwork**, **10 hot-swappable skins** sharing the official HD head & GPU face-clipped expression rig, **130+ offline voices** (120 authentic 2009 Asami Imai lines + 10 Amadeus/Agent clips + **zero-rebuild custom synthesized voice pack import**), a **non-overlapping floating speech bubble** with adjustable transparency, and an **optional Amadeus AI Brain** featuring **Multi-Profile LLM/VLM switching**, **Voice-Bank Grounded Selection (100% exact audio-text sync)**, and a **local dialogue history & TTS corpus flywheel**.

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
   - Every single one of the **10 hot-swappable skins** shares the **Steins;Gate Re:Boot 1024×1024 HD head & 3-part back hair** with seamless shoulder/collar completion and unified E-mote 2.5D rigging (zero broken arm-folding distortion).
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

2. **130+ Offline Voices, Exact Audio-Bubble Sync & Real-Time FFT Lip-Sync**
   - **120 authentic 2009 Asami Imai (今井麻美) original Kurisu voices** (nickname retorts, tsundere banter, shy reactions, daily care, iconic science quotes) + **10 unique Amadeus/desktop-pet event clips** + **unlimited expandable Custom Voice Packs**.
   - Every voice is loudness-normalized (`-16 LUFS`), bundled offline with precomputed 30fps RMS envelopes, Japanese + Chinese subtitles, and tagged across **12 desktop reaction buckets** (`coding`, `error`, `late_night`, `tired`, `praise`, `scold`, `gaming`, `idle`, `curious`, `greeting`, `shy`, `science`).
   - **1:1 Audio-End Bubble Synchronization**: Speech bubbles stay displayed for the full duration of the spoken audio clip and close cleanly at the exact moment playback finishes (or when clicked to stop).

3. **Detached Floating Speech Bubble & Native macOS / Windows Craftsmanship**
   - **Zero Head Occlusion**: Speech bubbles render in a separate **focus-free transparent floating window** (`focusable: false`, `showInactive`) positioned snugly ~8px above Kurisu's hair crown in both Full-Body & Bust views, with a zero-seam clipped tail pointing toward her. Automatically flips cleanly to the **Left** or **Right** of her head when dragged near the top edge of the screen, and follows drags/scales in lockstep.
   - **Adjustable Bubble Background Opacity (`15%–100%`)**: Tune bubble glass transparency right from **Settings** with a live checkerboard preview swatch and high-contrast text shadow.
   - **Official Game App Icon & Apple-Style Menu Bar Silhouette**:
     - Packaged with the official **MAGES. 1024×1024 *STEINS;GATE* Makise Kurisu** macOS HIG squircle icon (`build/icon.icns`, `build/icon.ico`, `build/icon.png`).
     - macOS menu bar uses a crisp `@1x/@2x/@3x` Apple **Template Image** monochrome silhouette of the **Future Gadget Lab Member Pin** (automatically renders pure white in Dark Mode and pure black in Light Mode); Windows uses a full-color Kurisu tray icon.
   - **Polished Window Controls**:
     - **Draggable Control Panel Header** (`⋮⋮` grip bar) so the settings window moves effortlessly anywhere on screen.
     - **Jitter-Free Scaling**: Preview-on-drag / commit-on-release scale slider + one-click **`− / 75% / 100% / 125% / 150% / +`** presets, proportional Live2D camera framing, FBO cleanup on resize, and responsive narrow-window layout.
     - **Hideable UI Chrome**: Toggle the bottom-left status chip (hidden by default) and the **5 right-side floating quick pills** anytime from **Settings** or the **System Tray**.
     - Precision alpha click-through, DPI-safe smooth dragging, global cursor gaze tracking, adaptive FPS (`60 / 30 / 15`), and global hotkeys (`Cmd/Ctrl + Shift + H` hide/show, `Cmd/Ctrl + Shift + L` click-through lock).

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

All 10 `.p2lrt` Live2D models, 130 `.mp3` voices, WebAssembly runtime (`p2l_runtime.wasm`), official icons, and `local_tts_server.py` are bundled cleanly with zero native C++ Node addons. Output is written to `10_Deliverables/electron-dist/`.

### Package Windows Installer (`.exe`) & Run Tests

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm package:win   # Build Windows x64 NSIS installer with official Kurisu icon
pnpm test          # Run 24 automated Vitest unit tests (engine, API, profiles, voice sync, bubble layout, corpus)
```

---

## Optional Feature: Amadeus AI Brain, Multi-Profile Models & Self-Growing Voice Corpus

> **Strictly Optional & Privacy-First**: The core desktop pet works **100% offline with zero GPU/API requirements**. All AI networking, screen vision, system telemetry, and local AI voice synthesis are **OFF by default** and activate only when you explicitly enable and authorize them in the **`AI大脑&TTS`** tab.

### 1. Multi-Profile LLM / Vision Model (VLM) Manager

Open the control panel (right-click Kurisu) → **`AI大脑&TTS`** tab:

- **Save & Switch Multiple Model Profiles**:
  - Maintain separate named configurations simultaneously (e.g., corporate OpenAI-compatible gateway, DeepSeek, Gemini, OpenAI, local Ollama, LM Studio, or local `.gguf`) with **`+ 新增配置`**, **`复制当前`** (reuses your gateway URL & API Key to switch models in seconds), **`测试连接`** (live latency + JSON response verification), and 1-click active profile switching.
  - Full **reasoning-model compatibility** (`max_tokens: 1536`, `reasoning_content` fallback, and automatic `/v1` base URL normalization).
- **Direct Local `.gguf` Model Import (Built-in `llama-server` Launcher)**:
  1. Install [`llama.cpp`](https://github.com/ggml-org/llama.cpp) (`brew install llama.cpp` on Mac, or download Windows release with `llama-server.exe`).
  2. Click **Import Model (`.gguf`)** and optionally **Import Vision Projector (`.mmproj.gguf`)** to enable offline screen vision.
  3. Click **Start Local Model** — CHRISTINA launches a local-only `127.0.0.1:8081` server with GPU offload (`-ngl 99`, Metal on Apple Silicon / CUDA or Vulkan on Windows).

### 2. Explicit Privacy Authorizations (Default: ALL OFF)

- **Screen Vision (`allowScreenVision`)**: Captures a compressed local screenshot (`1024×576` JPEG) *only* when you click **"Look at Screen/Status"** or when periodic observation triggers, sending it solely to your active endpoint (never saved to disk).
- **System Telemetry (`allowSystemTelemetry`)**: Read-only local status (foreground app name, CPU/RAM usage, idle seconds, local hour). Click **"Preview Telemetry"** anytime to inspect the exact string sent.
- **Auto Periodic Observation**: Optionally reacts every `15s–300s` to what you're doing (coding, high RAM builds, late-night work, gaming, etc.).

### 3. Self-Growing Voice Corpus Flywheel & 100% Audio-Text Exact Sync

Because freeform LLMs phrase every line slightly differently, real-time TTS can be heavy on GPU/latency. Project CHRISTINA solves this with a **closed-loop offline voice flywheel**:

1. **Voice-Bank Grounded Selection (`优先选已配音台词` vs `自由创作新台词`)**:
   - **Prefer Voiced Lines *(Default)***: Before each turn, a context-aware selector ranks the Top-24 matching pre-voiced lines (giving **top priority to your own synthesized Custom Voice Pack** + 120 original 2009 lines, while penalizing the last 10 spoken lines to prevent repetition). When a line fits what's on screen, the LLM selects its `selectedVoiceId` directly → **100% word-for-word identical Kurisu voice & subtitle, 0ms TTS delay, 0 VRAM!** Unique questions or novel screens still generate fresh lines automatically.
   - **Free-Create Mode**: Switch with 1 click whenever you want Kurisu to freely invent brand-new lines to harvest fresh scripts for your next voice synthesis batch.
2. **Local Dialogue History & Inline Generalization (`ai-dialogue-history.jsonl`)**:
   - Every AI screen observation and chat reply is persisted locally (text & lightweight context metadata ONLY — **zero screenshots stored**), automatically deduplicated with `hitCount`.
   - Inside **`AI大脑&TTS` → Section 4**, filter by `All / Screen Observe / ⭐ Starred / Unvoiced`, star ⭐ your favorite lines, click **`✎`** to **generalize** project-specific names into reusable phrasing, and click **Export TTS Corpus (`.json`)**.
3. **Batch Synthesize & Zero-Rebuild Voice Pack Import**:
   - Batch-synthesize exported lines once via your Colab Gradio Kurisu model or local Qwen3-TTS server using the included script (auto-computes duration, 30fps `rms_30fps` lip-sync envelopes, and supports resume):
     ```bash
     python3 08_Automation/batch_synthesize_corpus.py \
       --jobs ~/Desktop/christina_tts_corpus_YYYY-MM-DD.json \
       --out ~/Desktop/kurisu_custom_voice_pack \
       --gradio-url https://your-colab-endpoint.gradio.live
     ```
   - Click **Import Synthesized Voice Pack** in the app and pick that folder — your new Kurisu voice clips load immediately with **zero app rebuild** and jump straight to the top of the LLM's voiced line bank!

### 4. 3-Tier Real-Time Speech Fallback

| Tier | Speech Mode | Setup & Behavior |
| :--- | :--- | :--- |
| **Tier 1 (Default)** | **Exact Voice-Bank + Offline 2009 Voices** | **Zero setup, 0 VRAM.** Plays exact matched Custom Voice Pack / 2009 Asami Imai clips (or situational fallback for brand-new lines) with live FFT lip-sync. |
| **Tier 2 (Optional)** | **Local Kurisu AI Voice Weights** | Synthesizes arbitrary dynamic lines in Makise Kurisu's voice via `08_Automation/local_tts_server.py` (`127.0.0.1:38275`) supporting **`starrydark/Makise_Kurisu_Qwen3_TTS`** (CUDA / Apple Silicon MPS) or local **GPT-SoVITS**. Auto-falls back to Tier 1 if offline. |
| **Tier 3 (Optional)** | **Colab Gradio Cloud TTS** | Connects to a remote Gradio endpoint (`kurisu` / `amadeus` / `phone` timbre) with automatic offline fallback. |

### Hardware & Configuration Requirements

| Usage Mode | Minimum / Recommended Hardware | Software Requirements |
| :--- | :--- | :--- |
| **Base Desktop Pet + 130+ Offline Voices** | Any Windows 10/11 x64 or Apple Silicon Mac (4 GB RAM, integrated GPU) | None (prebuilt app) or Node 20 + pnpm |
| **Cloud LLM/VLM API + Exact Voice-Bank / Custom Pack** | Same as Base (0 GB local VRAM) | API Key (OpenAI / DeepSeek / Gemini / custom gateway) |
| **Local 7B LLM/VLM (`GGUF` + `mmproj`)** | **Windows**: NVIDIA GPU ≥ 8 GB VRAM (RTX 3060/4060+)<br>**Mac**: Apple Silicon ≥ 16 GB Unified Memory (M1/M2/M3/M4 Pro/Max recommended) | `llama.cpp` (`llama-server`) or Ollama / LM Studio |
| **Local Kurisu AI Voice Weights (`Qwen3-TTS` / `GPT-SoVITS`)** | **Windows**: NVIDIA RTX ≥ 8 GB VRAM (CUDA)<br>**Mac**: Apple Silicon ≥ 16 GB Unified Memory (M1/M2/M3/M4 Max MPS)<br>*(CPU fallback works, ~8–20s/sentence)* | Python 3.10+, PyTorch, Transformers / GPT-SoVITS + downloaded voice weights |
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
| `07_Desktop_App/` | Electron 35 + React 19 + TypeScript 5.8 + WebGL/WASM Live2D Desktop App, Detached Bubble Window, Multi-Profile AI Brain, Dialogue History & Custom Voice Pack Loader, Official Icons & 24 Vitest tests |
| `08_Automation/` | E-mote layer builder, PSD builder, PSD2Live MCP rigging, 2009 voice pack builder, `local_tts_server.py`, `batch_synthesize_corpus.py`, Playwright QA |
| `09_QA_Report/` | Live GPU render montages, automated QA reports & metrics |
| `docs/` | Multilingual READMEs (`zh-CN`, `ja`, `ko`) |

---

## Documentation & Licenses

- [CHANGELOG.md](CHANGELOG.md)
- [TECH_STACK.md](TECH_STACK.md)
- [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
- [ASSET_MANIFEST.json](ASSET_MANIFEST.json)
- [09_QA_Report/QA_TEST_REPORT.md](09_QA_Report/QA_TEST_REPORT.md)

> **Fan Project Notice**: *Steins;Gate* and *Makise Kurisu* are the intellectual property of MAGES. / 5pb. / Nitroplus. This project is a non-commercial fan-made desktop companion created for research and personal use.
