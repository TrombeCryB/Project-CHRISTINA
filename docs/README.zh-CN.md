<p align="center">
  <a href="../README.md">English</a> |
  <strong>简体中文</strong> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.ko.md">한국어</a>
</p>

# Project CHRISTINA — 牧濑红莉栖多服装 Live2D 桌面伙伴

> **STEINS;GATE · 牧瀬紅莉栖 / Makise Kurisu (Amadeus · 世界线变动率 1.048596)**  
> 一款支持 **Windows x64 与 macOS Apple Silicon（M1 / M2 / M3 / M4 Max）** 的高精度 **Live2D 桌面宠物**。全 10 套可热切换服装均统一采用 **《命运石之门 Re:Boot》官方原生高清头部与 E-mote 拆件逻辑**，搭载 GPU 面部蒙版脸红/阴沉特效、**130 条离线语音**（120 条 2009 原版今井麻美语音 + 10 条 Amadeus/Agent 专属语音）与实时口型同步，并内置**完全可选的 Amadeus AI 大脑**（支持云端 API / 本地 `.gguf` 视觉模型导入 / 授权屏幕与电脑状态感知 / 本地红莉栖 AI 语音权重合成）。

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
   - 全部 **10 套服装**均直接沿用 **Re:Boot 官方 1024×1024 高清头部与三段式后发**，并结合 Nano Banana 3 对经典服装肩领部位进行无痕补图与 E-mote 统一 2.5D 拆件绑定（彻底消除肢体错位与不协调动作）。
   - **WebGL GPU 真面部蒙版**：脸红（`facedetail blush`）、阴沉阴影（`facedetail gloom`）、刘海投影（`front hair shadow`）与泪水（`facedetail tears`）均硬裁切于脸部网格（`masked_by=[ArtMeshFace]`）并使用 `Multiply` 混合，任意角度转头都不会出现脸红溢出。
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

2. **130 条离线语音库 + 实时 FFT 元音口型同步**
   - 内置 **120 条 2009 原版今井麻美牧濑红莉栖原声语音**（覆盖称呼反击、傲娇吐槽、害羞心动、日常关心、科学名台词等）+ **10 条非重复 Amadeus / Agent 事件语音**。
   - 全部音频统一响度标准化（`-16 LUFS`），附带预计算 30fps RMS 包络与中日双语字幕，并按 **12 大桌面情景**（`coding` 写代码、`error` 报错、`late_night` 熬夜、`tired` 疲惫、`praise` 夸奖、`scold` 吐槽、`gaming` 游戏、`idle` 待机、`curious` 好奇、`greeting` 问候、`shy` 害羞、`science` 科学）完成标签化，作为 AI 模式的零配置离线兜底语音。

3. **纯净极简桌面交互**
   - **全身 / 半身特写（游戏立绘视角）** 一键切换。
   - **界面元素自由隐藏**：左下角状态条默认隐藏，**右侧 5 个悬浮快捷按钮**也可在「设置」或系统托盘中一键隐藏（隐藏后随时可右键点击红莉栖或通过系统托盘打开控制面板）。
   - 支持透明像素级点击穿透、高分屏无放大顺滑拖拽、全局鼠标目光跟随、60/30/15 帧率切换、全局快捷键（`Cmd/Ctrl + Shift + H` 隐藏/显示，`Cmd/Ctrl + Shift + L` 穿透锁定）。

---

## 快速开始

### Windows PC / macOS 源码启动

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

> **Windows 静默启动**：双击 `07_Desktop_App/Launch_CHRISTINA.vbs` 即可无黑框静默启动桌宠（也可为其创建桌面快捷方式，图标位于 `07_Desktop_App/public/christina.ico`）。

### macOS Apple Silicon（M1 / M2 / M3 / M4 Max）一键打包 `.dmg` / `.zip`

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:mac
```

全部 10 套 `.p2lrt` 模型、130 条 `.mp3` 语音、WASM 运行时与 `local_tts_server.py` 均已预置在工程内且无任何原生 C++ Node 扩展依赖，Apple Silicon Mac 可直接产出独立运行的 ARM64 安装包（输出位于 `10_Deliverables/electron-dist/`）。

### Windows 安装包打包与单元测试

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm package:win   # 生成 Windows x64 安装包
pnpm test          # 运行核心引擎与 API 自动化测试
```

---

## 可选进阶功能：Amadeus AI 大脑与本地模型 / 红莉栖语音权重

> **完全可选 · 隐私优先**：基础桌宠 **100% 离线可用，零显存、零 API 依赖**。AI 联网、观看屏幕、读取电脑状态与本地红莉栖 AI 语音合成**默认全部关闭**，仅当你在面板的 **`AI大脑&TTS`** 标签页中主动开启并勾选授权后才会运行。

### 1. 接入大语言模型或本地视觉模型（LLM / VLM）

右键打开控制面板 → 进入 **`AI大脑&TTS`** 标签页：

- **方式 A — OpenAI 兼容 API（云端或本地推理服务）**：
  - 一键预设：**Ollama 本地**（`http://127.0.0.1:11434/v1`）、**LM Studio**（`http://127.0.0.1:1234/v1`）、**OpenAI**、**DeepSeek**、**Gemini**。
  - 选择支持视觉的模型（如 `qwen2.5-vl:7b`、`gpt-4o-mini`、`gemini-2.5-flash`）即可在授权后看懂你的屏幕画面。
- **方式 B — 本地 `.gguf` 模型直接导入入口（内置 `llama-server` 管理）**：
  1. 安装 [`llama.cpp`](https://github.com/ggml-org/llama.cpp)（Mac 可运行 `brew install llama.cpp`，Windows 下载带 `llama-server.exe` 的发行版）。
  2. 点击 **「导入模型 (.gguf)」** 选择主模型，如需看屏幕则再点击 **「导入视觉 (.mmproj)」** 选择配套视觉投影文件。
  3. 点击 **「启动本地模型」**，程序会在本地回环地址 `127.0.0.1:38276` 启动推理服务（默认 `-ngl 99` 开启 Apple Silicon Metal / NVIDIA CUDA 加速）。

### 2. 显式隐私授权控制（默认全部关闭）

- **授权观看屏幕画面**：勾选后，仅在你点击「看一眼屏幕/状态」或定时观察触发时截取一张本地低分辨率 JPEG 画面，只发往你自己配置的模型接口（纯本地模型下数据不离本机）。
- **授权读取电脑状态**：仅以只读方式读取前台应用名、CPU/内存占用、空闲时长与本地时间。随时可点击 **「预览当前读取到的电脑状态」** 查看实际内容。
- **定时自动观察**：勾选后每 `15s–300s` 自动根据你当前的操作（写代码、排查报错、深夜加班、打游戏等）触发对应表情、动作和红莉栖吐槽/鼓励。

### 3. 三档语音输出（含可选本地牧濑红莉栖 AI 语音权重）

实现原理：大模型先输出结构化 JSON（包含表情 `expression`、动作 `motion`、日语台词 `replyJp`、中文翻译 `replyCn`、情景标签 `fallbackVoiceTag`），随后进入你选择的语音合成档位：

| 档位 | 语音模式 | 说明 |
| :--- | :--- | :--- |
| **第 1 档（默认）** | **离线 2009 原版情景匹配（120 条）** | **零配置、零显存**。AI 生成自定义台词并展示中日双语字幕，同时按情景实时匹配最贴合的 2009 原版今井麻美语音与口型同步。 |
| **第 2 档（可选）** | **本地红莉栖 AI 语音权重** | 通过内置的 `08_Automation/local_tts_server.py`（`127.0.0.1:38275`）实时把 AI 输出的任意台词合成为红莉栖声音。支持导入 **`starrydark/Makise_Kurisu_Qwen3_TTS`** 本地权重目录（PyTorch CUDA / Apple Silicon MPS），也支持对接本地 **GPT-SoVITS** 服务。服务未启动或异常时自动回退第 1 档离线原版语音。 |
| **第 3 档（可选）** | **Colab Gradio 云端 TTS** | 对接远程 Gradio 语音合成接口（支持 `kurisu` 原声 / `amadeus` 电子音 / `phone` 通话音质），离线自动回退第 1 档。 |

#### 可选本地红莉栖 AI 语音权重部署步骤

```bash
# 1. 准备 Python 3.10+ 与 PyTorch（Windows NVIDIA 安装 CUDA 版，Mac Apple Silicon 自动支持 MPS）
pip install torch torchaudio transformers accelerate soundfile

# 2. 下载牧濑红莉栖语音权重目录（例如 Hugging Face 上的 starrydark/Makise_Kurisu_Qwen3_TTS，或自备 GPT-SoVITS）
#    解压至本地任意文件夹

# 3. 打开桌宠面板 -> AI大脑&TTS -> 选择「本地AI权重」-> 点击「导入语音权重目录」-> 点击「启动语音服务」
#    （也可手动命令行启动：python 08_Automation/local_tts_server.py --weights 你的权重目录路径）
```

### 硬件与环境配置要求一览

| 使用模式 | 硬件要求（最低 / 推荐） | 软件依赖 |
| :--- | :--- | :--- |
| **基础桌宠 + 130 条离线语音** | 任意 Windows 10/11 x64 或 Apple Silicon Mac（4 GB 内存、核显即可） | 打包版零依赖；源码运行需 Node 20 + pnpm |
| **云端大模型 API + 2009 离线语音** | 与基础模式相同（0 GB 本地显存） | 云端模型 API Key（OpenAI / DeepSeek / Gemini 等） |
| **本地 7B 文本/视觉模型（GGUF + mmproj）** | **Windows**：NVIDIA 显卡 ≥ 8 GB 显存（RTX 3060/4060 及以上）<br>**Mac**：Apple Silicon ≥ 16 GB 统一内存（推荐 M1/M2/M3/M4 Pro/Max） | `llama.cpp`（`llama-server`）或 Ollama / LM Studio |
| **本地红莉栖 AI 语音权重（Qwen3-TTS / GPT-SoVITS）** | **Windows**：NVIDIA RTX ≥ 8 GB 显存（CUDA）<br>**Mac**：Apple Silicon ≥ 16 GB 统一内存（M1/M2/M3/M4 Max MPS 加速）<br>*（纯 CPU 也可运行，但单句耗时约 8–20 秒）* | Python 3.10+、PyTorch、Transformers / GPT-SoVITS 及下载的语音权重 |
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
| `07_Desktop_App/` | Electron 35 + React 19 + TypeScript 5.8 + WebGL/WASM 桌面端应用与 Amadeus AI 大脑 |
| `08_Automation/` | E-mote 拆件脚本、PSD 构建器、PSD2Live MCP 自动绑定、2009 语音打包脚本、`local_tts_server.py` |
| `09_QA_Report/` | GPU 实时渲染拼接验收图与 QA 指标报告 |
| `docs/` | 多语言文档（中文 / 日语 / 韩语） |

> **同人项目声明**：《命运石之门（STEINS;GATE）》与牧濑红莉栖版权归 MAGES. / 5pb. / Nitroplus 所有，本项目为非商业学习研究与个人桌面陪伴用途。
