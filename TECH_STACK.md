# Project CHRISTINA — Technology Stack & Research Notes

## 1. Reference Projects Audited (Stage A)

| Project | Repository | Audited Commit | License | Key Takeaways Adopted |
| --- | --- | --- | --- | --- |
| **BongoCat** | `ayangweb/BongoCat` | `47a73ed1765b13fdd674ec356d51b5b16a6b5a5b` | Apache-2.0 | Always-on-top transparent frameless pet window, click-through behavior, low-overhead idle loop, window persistence, offline-first privacy |
| **Project AIRI** | `moeru-ai/airi` | `fdd03204c1c35658cafcb044d486b0a99dfbb102` | MIT | Decoupled AI companion architecture (renderer / persona / voice / emotion / desktop perception / plugins), emotion-driven animation |
| **Open-LLM-VTuber** | `Open-LLM-VTuber/Open-LLM-VTuber` | `992309c0aa19845960228f880013d4685fde93b5` | MIT / OSS | Decoupled dialogue & Live2D layer, emotion tags -> expression triggers, audio-driven lip sync, voice interruption, transparent pet mode |
| **Hermes Live2D** | `OnionStu/hermes-live2d` | `773d3620ce24f4eabf2832cd2816b981a385eb3f` | MIT | Local HTTP API (`127.0.0.1`) for external agent control (`/speak`, `/expression`, `/status`), speech bubble, window state persistence, PSD2Live-rigged character workflow |
| **PSD2Live** | `tsunehimatoi/psd2live` | `bd6e9d15a0f726f9c13565cd1f2ec2e4dde2490d` (v3.13.2 release) | GPL-3.0 (Editor/Cubism targets) / MIT (`p2lrt` runtime, WebGL `P2LPlayer`, IR) | Automated Live2D mesh/deformer/physics/parameter rigging from layered PSD & Layout Manifest; deterministic export to genuine `.moc3`, `.cmo3`, `.can3`, `.model3.json`, `.physics3.json`, `.motion3.json`, `.exp3.json`, and MIT WebGL/WASM `.p2lrt` |

## 2. Production Pipeline Architecture

- **Artwork & Semantic Layer Generation**: Nano Banana (`image-generator`) with single Master Character identity lock (`Master_Front_Default.png` + `Master_Head_HD.png`), chroma-key studio extraction, occlusion completion, and shared head/hair registration across all 8 skins.
- **Image Processing & QA**: Python 3 (`Pillow`, `OpenCV 4.11`, `NumPy`, `SciPy`, `scikit-image`, `psd-tools 1.28`) for sub-pixel registration, matte extraction + green despill, seam/halo checks on black/white/checkerboard backgrounds, and automated visual diffing.
- **Editable Layered PSD Generation**: Node.js `ag-psd` generating real sRGB layered `.psd` engineering files with preserved canvas coordinates and layer groups, verified via `psd-tools`.
- **Live2D Rigging & Export**: `PSD2Live` (v3.13.2 macOS ARM64) headless CLI + MCP authoring producing:
  - Authentic Cubism runtime deliverables (`.moc3`, `.model3.json`, `.physics3.json`, `.motion3.json`, `.exp3.json`, `.pose3.json`, `.cdi3.json`, Texture Atlas)
  - Authentic Cubism Editor project deliverables (`.cmo3`, `.can3`, `.psd2live`)
  - MIT-licensed open-source WebGL/WASM runtime deliverables (`.p2lrt`, `p2l_runtime.wasm`, `p2l.js`)
- **Desktop Application Stack**:
  - **Shell**: Electron + TypeScript + Vite + React + pnpm
  - **Renderer**: WebGL (`P2LPlayer` / `p2l_runtime.wasm` MIT runtime with full mesh deformation, clipping masks, blend modes, physics simulation, hit areas, and optional official Cubism Core drop-in adapter)
  - **Behavior Engine**: Hierarchical state machine (Idle, Observing, Thinking, Working, Talking, Annoyed, Dragging, Walking, Sitting, Sleeping, Waking, ChangingSkin) with independent expression, motion, prop, and skin layers
  - **Voice & Lip Sync**: Makise Kurisu Qwen3-TTS (`starrydark/Makise_Kurisu_Qwen3_TTS` running on user's Colab Tesla T4) batch-synthesized expression & interaction voice bank (`kurisu` + `amadeus` + `phone` voices) + Web Audio `AnalyserNode` real-time lip-sync (RMS + formant vowel mapping to `ParamMouthOpenY` and `ParamA/I/U/E/O`) + optional live Colab Gradio TTS endpoint bridge
  - **External Agent API**: Authenticated Local HTTP + WebSocket API bound strictly to `127.0.0.1` with bearer token, schema validation, rate limiting, and zero arbitrary shell execution
  - **QA & Packaging**: Vitest, Playwright, Python visual QA suite, `electron-builder` (macOS Apple Silicon `.dmg`/`.zip` + Windows target config)
