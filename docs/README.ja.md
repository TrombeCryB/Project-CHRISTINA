<p align="center">
  <a href="../README.md">English</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <strong>日本語</strong> |
  <a href="README.ko.md">한국어</a>
</p>

# Project CHRISTINA — 牧瀬紅莉栖 マルチスキン Live2D デスクトップマスコット

> **STEINS;GATE · 牧瀬紅莉栖 / Makise Kurisu (Amadeus · 世界線変動率 1.048596)**  
> Windows x64 および Apple Silicon macOS（M1 / M2 / M3 / M4 Max）対応の高精細 **Live2D デスクトップコンパニオン**。全 10 種類の着せ替え衣装すべてに **『STEINS;GATE RE:BOOT』公式 E-mote 高解像度ヘッド＆リギング構造**を統一適用し、GPU フェイスマスクによる頬染め/陰り表現、**130 種類のオフライン音声**（2009 年原作・今井麻美氏ボイス 120 種類＋Amadeus/Agent 専用 10 種類）、さらに**オプション機能として Amadeus AI ブレイン**（クラウド API・ローカル GGUF 視覚モデルインポート・明示的許可制の画面/PC 状態認識・ローカル紅莉栖 AI 音声合成）を搭載しています。

---

## ビジュアルショーケース

### 全 10 衣装（公式 Re:Boot 高解像度ヘッド統一・WebGL GPU リアルタイム描画）
![全 10 種類の Live2D 衣装](../09_QA_Report/live_10_skins_montage.png)

### Re:Boot 公式全身モデル＆腕ポーズ差分（自然立ち / 公式腕組み）
![Re:Boot 全身と腕ポーズ差分](../09_QA_Report/e2e_reboot/reboot_fullbody_montage.png)

### Re:Boot 公式高解像度フェイス表情（GPU マスク乗算チーク＆陰り）
![Re:Boot 12 種類の表情](../09_QA_Report/e2e_reboot/reboot_12_expressions_montage.png)

---

## 主な機能

1. **全 10 衣装で統一された Re:Boot 公式 E-mote 高精細リグ**
   - 全 10 衣装が **Re:Boot 公式 1024×1024 高解像度ヘッド＆3 分割後ろ髪**を共有し、Nano Banana 3 による肩・襟の自然な補完と統一 E-mote 2.5D リグにより破綻のない自然な動きを実現。
   - **GPU フェイスクリッピング**：頬染め（`Multiply`）、陰り（`Multiply`）、前髪影、涙を WebGL 上で顔メッシュ（`ArtMeshFace`）に厳密マスク処理し、顔を大きく振ってもチークがはみ出しません。
   - **公式腕ポーズ切り替え**：`Skin_08_Reboot_Default`・`Skin_09_Reboot_LabCoat` は公式立ち絵の**自然垂らし ↔ 腕組み**をシームレスに切り替え可能。
   - **収録 10 衣装**：Re:Boot 公式私服（デフォルト）、Re:Boot 公式白衣、クラシック私服、ラボメン白衣、メイクイーン風メイド服、スポーティ水着、冬コート＆赤いマフラー、SERN テクニカルウェア、アイボリーパジャマ、バーガンディイブニングドレス。

2. **130 種類のオフライン音声＆リアルタイム FFT リップシンク**
   - **2009 年原作・今井麻美氏オリジナル音声 120 種**（呼び方ツッコミ、ツンデレ、照れ、日常気遣い、科学名言など）＋ **Amadeus / Agent イベント専用音声 10 種**を完全オフライン収録。
   - 12 種類の状況タグ（`coding`, `error`, `late_night`, `tired`, `praise`, `scold`, `gaming`, `idle`, `curious`, `greeting`, `shy`, `science`）により、AI ブレイン応答時のオフライン音声フォールバックとしても自然に機能します。

3. **シンプル＆快適なデスクトップ UX**
   - **全身表示 / バストアップ（ノベルゲーム風）** ワンクリック切替。
   - **UI 非表示オプション**：左下のステータス表示（初期 OFF）に加え、**右側の 5 つのクイックボタン**も「設定」またはシステムトレイからいつでも非表示にできます（非表示時も紅莉栖の右クリックまたはトレイからパネルを開けます）。
   - ピクセル単位のクリックスルー、Windows 高 DPI 環境でのウィンドウ拡大バグ対策済みドラッグ移動、カーソル追従視線、フレームレート切替（`60 / 30 / 15 FPS`）、グローバルショートカット（`Cmd/Ctrl+Shift+H`・`Cmd/Ctrl+Shift+L`）。

---

## クイックスタート

### ソースから起動（Windows / macOS）

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

> **Windows サイレント起動**：`07_Desktop_App/Launch_CHRISTINA.vbs` をダブルクリックするとコンソール画面なしで起動します。

### Apple Silicon Mac（M1 / M2 / M3 / M4 Max）アプリパッケージ作成（`.dmg` / `.zip`）

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:mac
```

全 10 体の `.p2lrt` モデル、130 音声、WASM ランタイム、`local_tts_server.py` がすべて同梱され、ネイティブ C++ アドオン不要で ARM64 インストーラを生成できます（出力先：`10_Deliverables/electron-dist/`）。

---

## オプション機能：Amadeus AI ブレイン＆ローカルモデル / 紅莉栖 AI 音声ウェイト

> **完全オプション・プライバシー最優先**：基本機能は **100% オフライン・GPU 不要**で動作します。LLM 接続、画面キャプチャ、PC 状態取得、ローカル AI 音声合成は**すべて初期状態 OFF** であり、パネルの **`AI大脑&TTS`** タブで明示的に許可した場合のみ有効になります。

### 1. LLM / ローカル視覚モデル（VLM）の接続

- **方式 A — OpenAI 互換 API**：Ollama（`127.0.0.1:11434/v1`）、LM Studio（`127.0.0.1:1234/v1`）、OpenAI、DeepSeek、Gemini のワンクリックプリセットに対応。
- **方式 B — ローカル `.gguf` 直接インポート**：[`llama.cpp`](https://github.com/ggml-org/llama.cpp) の `llama-server` と連携し、`.gguf` モデル本体と任意の視覚プロジェクタ（`.mmproj.gguf`）をファイル選択ダイアログから直接インポートしてローカル起動可能。

### 2. 明示的プライバシー許可（すべて初期 OFF）

- **画面認識の許可**：許可時のみ実行/定期観察のタイミングでローカル画面をキャプチャし、指定したモデル（ローカル GGUF なら完全オフライン）へ送信します。
- **PC 状態の読み取り許可**：アクティブウィンドウ名・CPU/メモリ使用率・アイドル時間・現在時刻のみを読み取り専用で取得。「プレビュー」ボタンで送信内容を事前確認できます。

### 3. 3 段階の音声出力（ローカル牧瀬紅莉栖 AI 音声ウェイト対応）

LLM が出力した JSON（表情・モーション・日本語セリフ・翻訳・状況タグ）に基づき、以下の 3 方式から選択できます：

1. **オフライン 2009 原作音声マッチング（デフォルト・設定不要）**：0 VRAM で 120 種の今井麻美氏ボイスから状況に合うセリフを即座に再生＋AI 生成字幕表示。
2. **ローカル紅莉栖 AI 音声ウェイト（オプション）**：`08_Automation/local_tts_server.py`（`127.0.0.1:38275`）経由で、ダウンロードした **`starrydark/Makise_Kurisu_Qwen3_TTS`** 重みディレクトリ（PyTorch CUDA / Apple Silicon MPS）またはローカル **GPT-SoVITS** サーバーから任意のテキストをリアルタイム音声合成。未起動時は自動的に 2009 オフライン音声へフォールバックします。
3. **Colab Gradio クラウド TTS（オプション）**：外部 Gradio エンドポイントと連携（オフライン時自動フォールバック）。

```bash
# ローカル紅莉栖 AI 音声ウェイトを使う場合の環境構築例（オプション）
pip install torch torchaudio transformers accelerate soundfile
# ダウンロードしたウェイトフォルダをアプリの「AI大脑&TTS」からインポートして起動
```

### 推奨動作環境・スペック目安

| 利用モード | 推奨ハードウェア | 必要なソフトウェア |
| :--- | :--- | :--- |
| **基本デスクトップマスコット＋130 音声** | Windows 10/11 x64 または Apple Silicon Mac（メモリ 4GB〜・内蔵 GPU 可） | パッケージ版は不要（ソース実行は Node 20 + pnpm） |
| **クラウド LLM/VLM API＋2009 オフライン音声** | 基本モードと同様（ローカル VRAM 不要） | 各社 API キー |
| **ローカル 7B テキスト/視覚モデル（GGUF）** | **Windows**: NVIDIA GPU VRAM 8GB 以上<br>**Mac**: Apple Silicon ユニファイドメモリ 16GB 以上（M1/M2/M3/M4 Pro/Max 推奨） | `llama.cpp`（`llama-server`）または Ollama / LM Studio |
| **ローカル紅莉栖 AI 音声（Qwen3-TTS / GPT-SoVITS）** | **Windows**: NVIDIA RTX VRAM 8GB 以上（CUDA）<br>**Mac**: Apple Silicon 16GB 以上（M1/M2/M3/M4 Max MPS 加速）<br>*（CPU のみでも動作可・1 文あたり約 8〜20 秒）* | Python 3.10+、PyTorch、Transformers / GPT-SoVITS、音声ウェイト |
| **ローカル VLM＋ローカル AI 音声の同時稼働** | **Windows**: VRAM 16GB 以上 または RAM 32GB<br>**Mac**: **M1/M2/M3/M4 Max 32GB 以上**（最適） | `llama.cpp` + Python 3.10+ PyTorch |

---

> **ファンプロジェクトに関する注記**：『STEINS;GATE』および「牧瀬紅莉栖」の権利は MAGES. / 5pb. / Nitroplus に帰属します。本プロジェクトは非営利の研究・個人利用を目的としたファンメイド作品です。
