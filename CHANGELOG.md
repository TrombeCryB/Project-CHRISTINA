# Changelog — Project CHRISTINA

## v1.2.0 (2026-12-15)
- **Self-Growing Voice Corpus & Voice-Bank Grounded Selection**:
  - Added local JSONL dialogue history store (`ai-dialogue-history.jsonl`, text & lightweight metadata only — zero screenshots stored) with Japanese deduplication + `hitCount`, starring (`⭐`), inline text generalization editing (`✎`), and 1-click TTS corpus JSON export.
  - Added **Voice-Bank Grounded Selection** (`prefer_voiced` vs `free_create`) so the LLM picks exact pre-voiced lines (prioritizing user-synthesized Custom Voice Packs + 120 original 2009 voices, with anti-repeat memory) for **100% word-for-word audio-text sync** at 0 GPU latency.
  - Added zero-rebuild **Custom Voice Pack Loader** (`custom_voices_manifest.json`) and batch synthesis tool `08_Automation/batch_synthesize_corpus.py` (supports Colab Gradio & local Qwen3-TTS with auto duration + 30fps `rms_30fps` lip-sync envelope calculation).
- **Detached Floating Speech Bubble & Audio-End Sync**:
  - Moved speech bubbles to a separate focus-free transparent floating window positioned snugly ~8px above Kurisu's hair crown (zero head occlusion in Full-Body & Bust views; auto-flips Left/Right near screen top edges; moves/scales in lockstep).
  - Added adjustable **Bubble Background Opacity (`15%–100%`)** slider in Settings with live checkerboard preview and zero-seam clipped tail.
  - Fixed `VoiceEngine` timer race so speech bubbles stay open for the entire audio duration and close simultaneously on playback end.
- **Official Icons & Desktop Polish**:
  - Bundled official MAGES. 1024×1024 *STEINS;GATE* Makise Kurisu App Icon (`icon.icns`, `icon.ico`, `icon.png`) and Apple-native monochrome **Future Gadget Lab Member Pin** Retina Template menu bar silhouette (`trayTemplate.png` / `@2x` / `@3x`).
  - Added **Multi-Profile AI Model Manager** (`+ 新增配置`, `复制当前`, `测试连接`, 1-click switch, reasoning-model `max_tokens: 1536` + `/v1` auto-retry), **draggable Control Panel header**, and **jitter-free scale slider** with preset buttons (`75% / 100% / 125% / 150%`).
  - Expanded Vitest automated test suite to **24/24 passing tests** across 6 suites.

## v1.1.0 (2026-12-15)
- Unified all 10 hot-swappable Live2D skins with official *Steins;Gate Re:Boot* 1024×1024 HD head & E-mote rigging, GPU face-clipped Multiply blush/gloom, and native dual arm poses (`Skin_08_Reboot_Default`, `Skin_09_Reboot_LabCoat`).
- Added 120 authentic 2009 Asami Imai original Kurisu voices + 10 unique Amadeus/Agent event voices (130 total), optional Amadeus AI Brain with local GGUF & screen/telemetry authorization, `local_tts_server.py`, Full/Bust view toggle, hideable quick pills/status chip, and 4-language docs.

## v1.0.1 (2026-12-14)
- Rewrote all 32 Makise Kurisu voice lines into authentic Steins;Gate Japanese (`仮説と検証`, `助手・クリスティーナ・ザ・ゾンビ`, `べ、別にアンタのために…`, `ドクペ`, `アマデウス紅莉栖`, `ぬるぽ→ガッ！`) and re-synthesized all 32 clips in Japanese via Colab `starrydark/Makise_Kurisu_Qwen3_TTS`.
- Updated anime speech bubble to display authentic Japanese lines prominently with a subtle muted Chinese translation gloss, and defaulted Live Colab TTS to `Japanese`.

## v1.0.0 (2026-12-14)
- **Stage A**: Audited `BongoCat`, `Project AIRI`, `Open-LLM-VTuber`, `Hermes Live2D`, and `PSD2Live` (v3.13.2). Indexed all 24 original & upscaled reference files without overwriting originals.
- **Stage B**: Generated unique Master Character (`Master_Front_Default.png`), 1024×1024 HD Head (`Master_Head_HD.png`), occlusion-completed blank bald face (`Plate_Head_BaldBlank_Face.png`), isolated front hair (`Plate_Head_FrontHair_Isolated.png`), occlusion-completed back hair (`Plate_BackHair_Isolated.png`), occlusion-completed under-jacket body (`Plate_Body_UnderJacket_Default.png`), and pixel-locked skins (`Skin_01_LabCoat`, `Skin_02_Maid`, `Skin_03_Swimsuit`) via Nano Banana 3; registered & Master-Head-unified `Skin_04_Winter`, `Skin_05_SERN`, `Skin_06_Pajamas`, and `Skin_07_EveningDress` from user reference sheets after Nano Banana 3 5-hour quota limit.
- **Stage C**: Decomposed 28 shared HD head layers + multi-segment back hair + per-skin semantic body/outfit layers + 7 independent props; generated and verified 11 editable RGB sRGB layered `.psd` files via `ag-psd` and `psd-tools`.
- **Stage D & E**: Auto-rigged all 8 skins using `PSD2Live 3.13.2` into genuine `.cmo3`, `.can3`, `.moc3`, `.model3.json`, `.physics3.json` (16 pendulum physics groups), `.cdi3.json` (79 parameters), 20× `.exp3.json`, 5× `.motion3.json`, and compressed MIT `.p2lrt` WebGL rigs. Executed visual parameter sweeps and fixed neutral expression-overlay visibility, neck collar clipping, green tip despill, and SERN white-coat alpha integrity.
- **Colab Kurisu TTS**: Synthesized, loudness-normalized (-16 LUFS), and RMS-indexed 32 Makise Kurisu voice clips (`kurisu`, `amadeus`, `phone`; Chinese & Japanese) directly from the user's running Colab `starrydark/Makise_Kurisu_Qwen3_TTS` GPU session.
- **Stage F, G, H**: Built Electron + React + TypeScript + MIT WebGL `P2LPlayer` desktop pet with transparent click-through window, global cursor gaze tracking, 8-skin hot-swap with GPU cleanup, 20+ blendable expressions, 19 motions, 7 props, hierarchical state machine, real-time Web Audio lip-sync, optional live Colab TTS bridge, and authenticated `127.0.0.1` HTTP + WebSocket Agent API.
- **Stage I & J**: Passed 100% asset integrity audit, Vitest engine & API suites, live Electron Playwright visual/API/100× skin-swap/1000× expression-motion stress tests, and packaged macOS Apple Silicon deliverables + full archive.
