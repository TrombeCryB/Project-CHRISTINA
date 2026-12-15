<p align="center">
  <a href="../README.md">English</a> |
  <strong>简体中文</strong> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.ko.md">한국어</a>
</p>

# Project CHRISTINA — 牧濑红莉栖多服装 Live2D 桌面伙伴

> **STEINS;GATE · 牧瀬紅莉栖 / Makise Kurisu (Amadeus · 世界线变动率 1.048596)**  
> 一款支持 **Windows x64 与 macOS Apple Silicon（M1 / M2 / M3 / M4 Max）** 的高精度 **Live2D 桌面宠物**。全 10 套可热切换服装均统一采用 **《命运石之门 Re:Boot》官方原生高清头部与 E-mote 拆件逻辑**，配备 **0 遮挡独立悬浮对话气泡（可调底图透明度、语音结束同步消失）**、**130+ 条离线语音**（120 条 2009 原版今井麻美语音 + 10 条 Amadeus/Agent 专属语音 + **免重打包自定义合成语音包导入**），以及完全可选的 **Amadeus AI 大脑**（支持 **多套模型配置管理与一键切换**、**优先原声点选实现 100% 音字一致**、**本地台词历史留存与 TTS 语料批量合成飞轮**）。

---

## 视觉展示

### 全部 10 套服装（统一 Re:Boot 官方高清头部 + E-mote 绑定 · WebGL 实时渲染）
![全部 10 套 Live2D 服装](../09_QA_Report/live_10_skins_montage.png)

### Steins;Gate Re:Boot 原生全身立绘与官方双手臂差分（自然垂手 / 经典抱臂）
![Re:Boot 全身与双姿势差分](../09_QA_Report/e2e_reboot/reboot_fullbody_montage.png)

### Steins;Gate Re:Boot 原生高清面部表情（GPU 面部蒙版正片叠底脸红/阴沉，绝不溢出）
![Re:Boot 12 种面部表情](../09_QA_Report/e2e_reboot/reboot_12_expressions_montage.png)

---

## 核心特性

1. **全 10 套服装统一官方 Re:Boot 高清头部与 E-mote 绑定逻辑**
   - 全部 **10 套服装**均直接沿用 **Re:Boot 官方 1024×1024 高清头部与三段式后发**，并完成肩领无痕补图与统一 E-mote 2.5D 拆件绑定（彻底消除肢体错位与不协调动作）。
   - **WebGL GPU 真面部蒙版**：脸红（`facedetail blush`）、阴沉阴影（`facedetail gloom`）、刘海投影（`front hair shadow`）与泪水（`facedetail tears`）均硬裁切于脸部网格（`masked_by=[ArtMeshFace]`）并使用 `Multiply` 混合，任意角度转头都不会脸红溢出。
   - **官方双手臂姿势差分**：`Skin_08_Reboot_Default` 与 `Skin_09_Reboot_LabCoat` 原生支持游戏内**自然垂手 ↔ 官方抱臂**平滑切换。
   - **10 套内置可热切换服装**：
     - `Skin_08_Reboot_Default` — **Re:Boot 官方常服**（默认，含官方双手臂差分）
     - `Skin_09_Reboot_LabCoat` — **Re:Boot 官方白大褂**（含官方双手臂差分）
     - `Skin_00_Default` — 经典默认常服（白衬衫、红领带、卡其外套、短裤与短靴）
     - `Skin_01_LabCoat` — 未来道具研究所白大褂
     - `Skin_02_Maid` — 黑白蕾丝女仆装（含对齐发箍）
     - `Skin_03_Swimsuit` — 黑红运动连体泳装
     - `Skin_04_Winter` — 秋叶原冬季外套与酒红针织围巾
     - `Skin_05_SERN` — SERN 未来科技机能外套与工牌
     - `Skin_06_Pajamas` — 米白居家睡衣
     - `Skin_07_EveningDress` — 酒红色高开叉晚礼服

2. **130+ 条离线语音库、音画同步与实时 FFT 元音口型**
   - 内置 **120 条 2009 原版今井麻美牧濑红莉栖原声语音**（称呼反击、傲娇吐槽、害羞心动、日常关心、科学名台词等）+ **10 条 Amadeus / Agent 专属语音** + **支持无限扩充的自定义合成语音包**。
   - 全部音频统一响度标准化（`-16 LUFS`），附带预计算 30fps RMS 包络与中日双语字幕，并按 **12 大桌面情景**（`coding`、`error`、`late_night`、`tired`、`praise`、`scold`、`gaming`、`idle`、`curious`、`greeting`、`shy`、`science`）完成标签化。
   - **气泡与语音 1:1 精确同步**：说话气泡全程跟随音频播放长度，语音播完（或点击气泡停止）瞬间同步消失，绝不会提前截断长台词。

3. **0 遮挡独立悬浮对话气泡 & Apple 级桌面质感打磨**
   - **独立无焦点悬浮气泡窗**：弹出时不抢占当前编辑器/浏览器焦点（`focusable: false` + `showInactive`）；按实际发冠坐标紧贴红莉栖头顶上方约 8px 悬浮（全身/半身特写均 0 遮挡脸部与头发），靠屏幕顶端时自动翻转到头部左/右侧，拖动和缩放时实时跟随。
   - **气泡底图不透明度可调（15%–100%）**：在「设置」中拖动滑块即可实时预览透明棋盘格底图效果，尾标采用 `clip-path` 零叠色设计，低透明度下无暗缝且文字带高可读性阴影。
   - **官方游戏应用图标 & Apple 原生白色剪影菜单栏图标**：
     - 应用图标采用 MAGES. 官方 1024×1024《STEINS;GATE》牧濑红莉栖原版图标，按 Apple macOS HIG 连续曲率圆角规范封装（`build/icon.icns` / `build/icon.ico` / `build/icon.png`）。
     - macOS 顶部菜单栏采用原版**未来道具研究所 Lab Mem 徽章**极简 Apple Template 单色剪影（`@1x / @2x / @3x` Retina 清晰渲染，深色菜单栏自动纯白、浅色菜单栏自动纯黑）；Windows 托盘使用全彩原版红莉栖图标。
   - **顺滑交互细节**：
     - **控制面板顶部标题栏可拖动**（`⋮⋮` 拖拽抓手），打开设置也能随意挪动窗口位置。
     - **无抖动缩放控制**：缩放滑块拖动时仅实时预览、松手一次性生效，并附带 **`− / 75% / 100% / 125% / 150% / +`** 一键缩放按钮、等比构图适配、WebGL FBO 清零与窄窗口响应式排版。
     - **界面元素自由隐藏**：左下角状态条（默认隐藏）与**右侧 5 个悬浮快捷按钮**均可在「设置」或系统托盘一键开关；支持像素级点击穿透、全局目光跟随、60/30/15 帧率与快捷键（`Cmd/Ctrl+Shift+H`、`Cmd/Ctrl+Shift+L`）。

---

## 快速开始

### Windows PC / macOS 源码启动

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

> **Windows 静默启动**：双击 `07_Desktop_App/Launch_CHRISTINA.vbs` 即可无黑框静默启动桌宠（应用图标位于 `07_Desktop_App/build/icon.ico`）。

### macOS Apple Silicon（M1 / M2 / M3 / M4 Max）一键打包 `.dmg` / `.zip`

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:mac
```

全部 10 套 `.p2lrt` 模型、130 条 `.mp3` 语音、WASM 运行时、官方图标与 `local_tts_server.py` 均已预置在工程内且无原生 C++ Node 扩展依赖，可直接产出独立运行的 ARM64 安装包（输出位于 `10_Deliverables/electron-dist/`）。

### Windows 安装包打包与单元测试

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm package:win   # 生成带官方红莉栖图标的 Windows x64 安装包
pnpm test          # 运行 24 项自动化单测（引擎、API、多模型配置、语音同步、气泡布局、语料库）
```

---

## 可选进阶功能：Amadeus AI 大脑、多套模型管理与自进化语音语料闭环

> **完全可选 · 隐私优先**：基础桌宠 **100% 离线可用，零显存、零 API 依赖**。AI 联网、观看屏幕、读取电脑状态与本地红莉栖 AI 语音合成**默认全部关闭**，仅当你在面板的 **`AI大脑&TTS`** 标签页中主动开启并勾选授权后才会运行。

### 1. 多套 AI 模型配置管理与一键切换

右键打开控制面板 → 进入 **`AI大脑&TTS`** 标签页：

- **保存多套配置、一键切换不覆盖**：
  - 可同时保存多套命名配置（如公司内网兼容网关、DeepSeek、Gemini、OpenAI、Ollama 本地、LM Studio、本地 `.gguf`），支持 **`+ 新增配置`**、**`复制当前`**（保留接口地址与 API Key 快速切换同网关下的不同模型）、**`测试连接`**（实测延迟 + 校验红莉栖 JSON 回复）与删除管理。
  - 原生兼容带思考过程的推理模型（`max_tokens: 1536`、`reasoning_content` 回退解析、裸域名 `/v1` 自动补全）。
- **本地 `.gguf` 模型直接导入（内置 `llama-server` 管理）**：
  1. 安装 [`llama.cpp`](https://github.com/ggml-org/llama.cpp)（Mac 运行 `brew install llama.cpp`，Windows 下载带 `llama-server.exe` 的发行版）。
  2. 点击 **「导入模型 (.gguf)」** 选择主模型，如需离线看屏幕则再点击 **「导入视觉 (.mmproj)」**。
  3. 点击 **「启动本地模型」**，在本地 `127.0.0.1:8081` 启动推理服务（默认 `-ngl 99` 开启 Apple Silicon Metal / NVIDIA CUDA 加速）。

### 2. 显式隐私授权控制（默认全部关闭）

- **授权观看屏幕画面**：勾选后，仅在点击「看一眼屏幕/状态」或定时观察触发时截取一张本地低分辨率 JPEG 画面，只发往当前启用的模型接口（**绝不向本地硬盘保存截图**）。
- **授权读取电脑状态**：仅以只读方式读取前台应用名、CPU/内存占用、空闲时长与本地时间；随时可点击 **「预览当前读取到的电脑状态」** 查看实际发送字段。
- **定时自动观察**：勾选后每 `15s–300s` 自动根据你当前的操作（写代码、高内存编译、深夜加班、打游戏等）触发对应表情、动作和红莉栖吐槽/鼓励。

### 3. 语音语料沉淀飞轮 & 100% 音字一致播放

针对「实时 TTS 吃算力、但每次大模型临时生成的句子措辞不同导致对不上离线原声」的痛点，内置了完整的**离线台词沉淀与复用闭环**：

1. **大模型选词策略一键切换（`优先选已配音台词` vs `自由创作新台词`）**：
   - **优先选已配音台词（音字一致，默认）**：每次观察屏幕前，按时间/前台应用/内存状态从「**您自训语音包（最高优先级）+ 120 条 2009 原版**」中挑出最贴合的 Top-24 候选（自动避开最近说过的 10 条防止复读）交给大模型点选；命中即返回 `selectedVoiceId`，实现 **气泡文字与红莉栖真实原声 100% 逐字一致、0 延迟、0 显存**；遇到特定提问或全新画面仍会自由创作并自动记入历史。
   - **自由创作新台词（沉淀语料）**：想专门攒一批新鲜看屏幕文案去批量配音时，一键切到此模式即可。
2. **本地台词历史留存 & 原地泛化编辑（`ai-dialogue-history.jsonl`）**：
   - 每次看屏幕观察和对话自动按去重次数（`×hitCount`）留存在用户数据目录（**只存文本与轻量标签，不存截图**）。
   - 在 **`AI大脑&TTS` 第 4 节**可直接按 `全部 / 看屏幕 / ⭐待配音 / 未配音` 筛选、点 **`☆`** 收藏好台词、点 **`✎`** **原地泛化改写**（如去掉具体软件/项目名让台词可长期复用），并一键 **导出待配音语料（`.json`）**。
3. **批量合成 & 免重打包导入自定义语音包**：
   - 使用内置脚本 `08_Automation/batch_synthesize_corpus.py` 对接 Colab Gradio 或本地 Qwen3-TTS 权重批量生成音频（自动计算时长、30fps `rms_30fps` 口型包络，支持断点续传）：
     ```bash
     python3 08_Automation/batch_synthesize_corpus.py \
       --jobs ~/Desktop/christina_tts_corpus_YYYY-MM-DD.json \
       --out ~/Desktop/kurisu_custom_voice_pack \
       --gradio-url https://你的Colab地址.gradio.live
     ```
   - 合成完毕后在桌宠里点击 **「导入已合成语音包」** 选中该目录即可——**无需重新打包 `.app`**，新语音立刻加入大模型的最高优先级台词库！

### 4. 三档实时语音回退

| 档位 | 语音模式 | 说明 |
| :--- | :--- | :--- |
| **第 1 档（默认）** | **精确原声台词库 + 离线 2009 原版** | **零配置、零显存**。命中自训语音包或 2009 原版时 100% 音字一致播原声；新台词自动按情景匹配原声并记入待配音语料库。 |
| **第 2 档（可选）** | **本地红莉栖 AI 语音权重** | 通过 `08_Automation/local_tts_server.py`（`127.0.0.1:38275`）实时合成任意台词，支持 **`starrydark/Makise_Kurisu_Qwen3_TTS`**（CUDA / Apple Silicon MPS）或本地 **GPT-SoVITS**，未启动时自动回退第 1 档。 |
| **第 3 档（可选）** | **Colab Gradio 云端 TTS** | 对接远程 Gradio 语音合成接口（`kurisu` / `amadeus` / `phone`），离线自动回退第 1 档。 |

### 硬件与环境配置要求一览

| 使用模式 | 硬件要求（最低 / 推荐） | 软件依赖 |
| :--- | :--- | :--- |
| **基础桌宠 + 130+ 条离线语音** | 任意 Windows 10/11 x64 或 Apple Silicon Mac（4 GB 内存、核显即可） | 打包版零依赖；源码运行需 Node 20 + pnpm |
| **云端大模型 API + 精确语音库 / 自训语音包** | 与基础模式相同（0 GB 本地显存） | 云端模型 API Key（OpenAI / DeepSeek / Gemini / 自定义网关） |
| **本地 7B 文本/视觉模型（GGUF + mmproj）** | **Windows**：NVIDIA 显卡 ≥ 8 GB 显存（RTX 3060/4060+）<br>**Mac**：Apple Silicon ≥ 16 GB 统一内存（推荐 M1/M2/M3/M4 Pro/Max） | `llama.cpp`（`llama-server`）或 Ollama / LM Studio |
| **本地红莉栖 AI 语音权重（Qwen3-TTS / GPT-SoVITS）** | **Windows**：NVIDIA RTX ≥ 8 GB 显存（CUDA）<br>**Mac**：Apple Silicon ≥ 16 GB 统一内存（MPS 加速）<br>*（纯 CPU 也可运行，单句约 8–20 秒）* | Python 3.10+、PyTorch、Transformers / GPT-SoVITS 及语音权重 |
| **本地视觉模型 + 本地红莉栖 AI 语音全开** | **Windows**：≥ 16 GB 显存（RTX 4080/4090）或 32 GB 内存<br>**Mac**：**M1/M2/M3/M4 Max ≥ 32 GB 统一内存**（体验最佳） | `llama.cpp` + Python 3.10+ PyTorch |

---

## 本地外部 Agent 控制 API（`127.0.0.1:38274`）

```bash
TOKEN=$(cat ~/.christina/api_token)

# 查询实时状态
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:38274/api/status

# 触发表情 + 2009 原版语音
curl -X POST http://127.0.0.1:38274/api/expression \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"expression":"Tsundere","playVoice":true}'

# 热切换皮肤
curl -X POST http://127.0.0.1:38274/api/skin \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"skinId":"Skin_09_Reboot_LabCoat"}'
```

---

## 目录结构

| 目录 | 内容说明 |
| :--- | :--- |
| `01_Master_Artwork/` | 角色主设定与三视图参考 |
| `02_Skins/` | 10 套服装原画与 256×256 缩略图 |
| `03_RGBA_Layers/` | 官方 Re:Boot 高清头部（`head_reboot/`）、三段后发、10 套 E-mote 拆件与 7 种道具 |
| `04_Master_PSD/` | 10 份可编辑分层 sRGB `.psd` 工程文件 |
| `05_Live2D_Models/` | 导出的 Cubism `.moc3`、`.cmo3`、`.physics3.json`、`.model3.json` |
| `06_Runtime_Models/` | 压缩 `.p2lrt` 运行时模型 + 130 条标准化 `.mp3` 离线语音库 |
| `07_Desktop_App/` | Electron 35 + React 19 + TypeScript 5.8 桌面端、独立悬浮气泡窗、多模型 AI 大脑、台词历史与自定义语音包加载器、官方图标与 24 项单测 |
| `08_Automation/` | E-mote 拆件、PSD 构建、PSD2Live 绑定、2009 语音打包、`local_tts_server.py`、`batch_synthesize_corpus.py` |
| `09_QA_Report/` | GPU 实时渲染拼接验收图与 QA 指标报告 |
| `docs/` | 多语言文档（中文 / 日语 / 韩语） |

> **同人项目声明**：《命运石之门（STEINS;GATE）》与牧濑红莉栖版权归 MAGES. / 5pb. / Nitroplus 所有，本项目为非商业学习研究与个人桌面陪伴用途。
