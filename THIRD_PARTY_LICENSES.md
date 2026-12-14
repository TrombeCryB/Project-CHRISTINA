# Third-Party Licenses & Notices — Project CHRISTINA

1. **PSD2Live** (`tsunehimatoi/psd2live`, v3.13.2)
   - Desktop editor, CLI, and Cubism export targets (`targets/cubism`, `targets/psd`): **GNU GPL-3.0**. Used as a build-time authoring & rigging tool; exported model assets are independent deliverables.
   - Neutral Rig IR (`format-model`), Rust Runtime (`p2lrt` / `p2l_runtime.wasm`), and WebGL Player (`targets/web/p2l.js`): **MIT License**. Embedded in `07_Desktop_App` under MIT terms.
2. **Live2D Cubism Core**
   - Project CHRISTINA does **NOT** redistribute proprietary Live2D Cubism Core binaries (`live2dcubismcore.min.js`). The desktop app ships with the MIT-licensed `p2l_runtime.wasm` WebGL runtime out of the box, while exporting standard Cubism `.moc3` / `.model3.json` / `.cmo3` files for official Cubism Editor / VTube Studio / user-supplied Cubism SDK usage.
3. **Reference Repositories Audited (Not Copied Verbatim)**
   - `ayangweb/BongoCat`: Apache-2.0
   - `moeru-ai/airi`: MIT
   - `Open-LLM-VTuber/Open-LLM-VTuber`: MIT
   - `OnionStu/hermes-live2d`: MIT
4. **Electron, React, Vite, TypeScript, Vitest, Playwright, ag-psd, Express/Fastify**
   - Standard npm open-source packages (MIT / Apache-2.0 / BSD-3-Clause). Exact resolved versions recorded in `07_Desktop_App/pnpm-lock.yaml`.
5. **Voice Synthesis Model**
   - `starrydark/Makise_Kurisu_Qwen3_TTS` (Qwen3-TTS fine-tune, executed via user's own authorized Google Colab session). Character voice audio is intended strictly for personal/non-commercial desktop companion use in accordance with model and IP terms.
6. **Character IP Notice**
   - Makise Kurisu / STEINS;GATE © MAGES. / NITRO PLUS. This is a personal fan-made desktop companion built from user-provided reference sheets.
