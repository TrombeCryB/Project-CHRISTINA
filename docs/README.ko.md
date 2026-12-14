<p align="center">
  <a href="../README.md">English</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <strong>한국어</strong>
</p>

# Project CHRISTINA — 마키세 크리스 멀티 스킨 Live2D 데스크톱 펫

> **STEINS;GATE · 마키세 크리스 / 牧瀬紅莉栖 (Amadeus · 세계선 변동률 1.048596)**  
> Windows x64 및 Apple Silicon macOS(M1 / M2 / M3 / M4 Max)를 모두 지원하는 **Live2D 데스크톱 컴패니언**입니다. 10종의 모든 핫스왑 스킨에 **『STEINS;GATE RE:BOOT』 공식 E-mote 고해상도 헤드 및 리깅 로직**을 통합 적용했으며, GPU 얼굴 마스크 기반 홍조/음영 효과, **130개 오프라인 음성**(2009년 원작 이마이 아사미 보이스 120개 + Amadeus/Agent 전용 10개), 그리고 **선택형 Amadeus AI 브레인**(클라우드 API / 로컬 `.gguf` 비전 모델 불러오기 / 명시적 권한 기반 화면·PC 상태 인식 / 로컬 크리스 AI 음성 가중치 합성)을 제공합니다.

---

## 비주얼 쇼케이스

### 10종 통합 Re:Boot 고해상도 헤드 Live2D 스킨 (WebGL GPU 실시간 렌더링)
![10종 Live2D 스킨](../09_QA_Report/live_10_skins_montage.png)

### Re:Boot 공식 전신 스킨 & 공식 듀얼 팔 포즈 (자연 자세 / 팔짱 끼기)
![Re:Boot 전신 및 팔 포즈](../09_QA_Report/e2e_reboot/reboot_fullbody_montage.png)

### Re:Boot 공식 고해상도 표정 12종 (GPU 얼굴 클리핑 Multiply 홍조 & 음영)
![Re:Boot 12종 표정](../09_QA_Report/e2e_reboot/reboot_12_expressions_montage.png)

---

## 주요 기능

1. **10종 전 스킨에 통합된 Re:Boot 공식 E-mote 고해상도 리깅**
   - 10종 스킨 모두 **Re:Boot 공식 1024×1024 고해상도 헤드 & 3분할 뒷머리**를 공유하며, Nano Banana 3 어깨/칼라 복원 및 통합 E-mote 2.5D 리깅으로 부자연스러운 관절 왜곡을 원천 제거했습니다.
   - **GPU 얼굴 마스크 클리핑**: 홍조(`Multiply`), 음영(`Multiply`), 앞머리 그림자, 눈물이 WebGL 얼굴 메시(`ArtMeshFace`) 내부로 정밀 클리핑되어 고개를 돌려도 홍조가 얼굴 밖으로 넘치지 않습니다.
   - **공식 듀얼 팔 포즈 전환**: `Skin_08_Reboot_Default`, `Skin_09_Reboot_LabCoat`는 공식 스탠딩의 **자연 팔 내림 ↔ 팔짱 끼기**를 실시간 전환합니다.
   - **수록 스킨 10종**: Re:Boot 공식 평상복(기본), Re:Boot 공식 흰 가운, 클래식 평상복, 라보멘 흰 가운, 메이드복, 스포티 수영복, 겨울 코트 & 빨간 목도리, SERN 테크웨어, 아이보리 파자마, 버건디 이브닝 드레스.

2. **130개 오프라인 보이스 + 실시간 FFT 립싱크**
   - **2009년 원작 이마이 아사미(今井麻美) 오리지널 보이스 120개** + **Amadeus/Agent 전용 이벤트 보이스 10개**를 오프라인 내장했습니다.
   - 12개 상황 태그(`coding`, `error`, `late_night`, `tired`, `praise`, `scold`, `gaming`, `idle`, `curious`, `greeting`, `shy`, `science`)로 분류되어 AI 모드에서도 GPU 없이 오프라인 음성 반응이 가능합니다.

3. **깔끔한 데스크톱 UX**
   - **전신 / 반신 클로즈업(비주얼 노벨 시점)** 원클릭 전환.
   - **UI 숨김 설정**: 좌측 하단 상태 표시줄(기본 숨김)과 **우측 5개 플로팅 퀵 버튼** 모두 설정창 또는 시스템 트레이에서 언제든 숨기거나 다시 표시할 수 있습니다(숨긴 상태에서도 크리스 우클릭 또는 트레이 아이콘으로 패널 열기 가능).
   - 알파 픽셀 클릭 투과, Windows 고해상도(High-DPI) 드래그 창 크기 왜곡 방지, 전역 마우스 시선 추적, `60 / 30 / 15 FPS` 절전 모드, 전역 단축키(`Cmd/Ctrl+Shift+H`, `Cmd/Ctrl+Shift+L`).

---

## 빠른 시작

### Windows / macOS 소스 실행

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start
```

> **Windows 무창(사일런트) 실행**: `07_Desktop_App/Launch_CHRISTINA.vbs`를 더블 클릭하면 콘솔 창 없이 바로 실행됩니다.

### Apple Silicon Mac(M1 / M2 / M3 / M4 Max) 패키지 빌드 (`.dmg` / `.zip`)

```bash
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm package:mac
```

10종의 `.p2lrt` 모델, 130개 음성, WebAssembly 런타임, `local_tts_server.py`가 네이티브 C++ 애드온 없이 번들링되므로 Apple Silicon Mac에서 바로 ARM64 앱을 패키징할 수 있습니다(출력: `10_Deliverables/electron-dist/`).

---

## 선택 기능: Amadeus AI 브레인 & 로컬 모델 / 크리스 AI 음성 가중치

> **완전 선택 사항 · 프라이버시 우선**: 기본 데스크톱 펫은 **100% 오프라인, GPU/API 불필요** 상태로 작동합니다. AI 연결, 화면 캡처, PC 상태 읽기, 로컬 AI 음성 합성은 **기본적으로 모두 OFF**이며 **`AI大脑&TTS`** 탭에서 직접 허용한 경우에만 동작합니다.

### 1. LLM / 로컬 비전 모델(VLM) 연결

- **방식 A — OpenAI 호환 API**: Ollama(`127.0.0.1:11434/v1`), LM Studio(`127.0.0.1:1234/v1`), OpenAI, DeepSeek, Gemini 원클릭 프리셋 지원.
- **방식 B — 로컬 `.gguf` 직접 불러오기**: [`llama.cpp`](https://github.com/ggml-org/llama.cpp)(`llama-server`)와 연동하여 `.gguf` 모델 및 선택형 비전 프로젝터(`.mmproj.gguf`)를 UI에서 직접 선택해 로컬 서버(`127.0.0.1:38276`)로 구동할 수 있습니다.

### 2. 명시적 권한 설정 (기본값: 모두 OFF)

- **화면 보기 권한**: 허용 시에만 수동 버튼 클릭 또는 주기적 관찰 시점에 압축된 로컬 화면 캡처를 선택한 모델로 전송합니다(로컬 GGUF 사용 시 외부 전송 없음).
- **PC 상태 읽기 권한**: 활성 창 이름, CPU/메모리 사용률, 유휴 시간, 현재 시각만 읽기 전용으로 확인하며, 미리보기 버튼으로 전송 내용을 직접 검증할 수 있습니다.

### 3. 3단계 음성 출력 (선택형 로컬 마키세 크리스 AI 음성 가중치 지원)

AI 브레인이 JSON(표정, 모션, 일본어 대사, 번역, 상황 태그)을 반환하면 선택한 음성 모드로 출력합니다:

1. **오프라인 2009 원작 상황 매칭(기본 · 설정 불필요)**: VRAM 0GB로 120개 원작 보이스 중 상황에 맞는 음성을 즉시 재생하고 AI 자막을 함께 표시합니다.
2. **로컬 크리스 AI 음성 가중치(선택)**: 내장 `08_Automation/local_tts_server.py`(`127.0.0.1:38275`)를 통해 다운로드한 **`starrydark/Makise_Kurisu_Qwen3_TTS`** 가중치 폴더(PyTorch CUDA / Apple Silicon MPS) 또는 로컬 **GPT-SoVITS** 서버로 AI가 생성한 모든 문장을 실시간 합성합니다. 서버 미실행 시 자동으로 1단계 오프라인 보이스로 폴백됩니다.
3. **Colab Gradio 클라우드 TTS(선택)**: 원격 Gradio 엔드포인트 연동(오프라인 시 자동 폴백).

```bash
# 선택형 로컬 크리스 AI 음성 가중치 환경 설정 예시
pip install torch torchaudio transformers accelerate soundfile
# 다운로드한 가중치 폴더를 제어판 -> AI大脑&TTS 에서 불러온 뒤 로컬 음성 서버 시작
```

### 하드웨어 및 환경 요구 사양

| 사용 모드 | 권장 하드웨어 사양 | 필수 소프트웨어 |
| :--- | :--- | :--- |
| **기본 데스크톱 펫 + 130 오프라인 음성** | Windows 10/11 x64 또는 Apple Silicon Mac (RAM 4GB+, 내장 그래픽 가능) | 패키지판 별도 설치 불필요 (소스 실행 시 Node 20 + pnpm) |
| **클라우드 LLM/VLM API + 2009 오프라인 음성** | 기본 모드와 동일 (로컬 VRAM 불필요) | 클라우드 API 키 |
| **로컬 7B LLM/VLM (`GGUF` + `mmproj`)** | **Windows**: NVIDIA GPU VRAM 8GB 이상<br>**Mac**: Apple Silicon 통합 메모리 16GB 이상 (M1/M2/M3/M4 Pro/Max 권장) | `llama.cpp`(`llama-server`) 또는 Ollama / LM Studio |
| **로컬 크리스 AI 음성 가중치 (`Qwen3-TTS` / `GPT-SoVITS`)** | **Windows**: NVIDIA RTX VRAM 8GB 이상 (CUDA)<br>**Mac**: Apple Silicon 16GB 이상 (M1/M2/M3/M4 Max MPS 가속)<br>*(CPU 실행 시 문장당 약 8~20초 소요)* | Python 3.10+, PyTorch, Transformers / GPT-SoVITS, 음성 가중치 |
| **로컬 VLM + 로컬 크리스 AI 음성 동시 구동** | **Windows**: VRAM 16GB 이상 또는 RAM 32GB<br>**Mac**: **M1/M2/M3/M4 Max 32GB 이상** (최적) | `llama.cpp` + Python 3.10+ PyTorch |

---

> **팬 프로젝트 안내**: *STEINS;GATE* 및 *마키세 크리스*의 저작권은 MAGES. / 5pb. / Nitroplus에 있습니다. 본 프로젝트는 연구 및 개인용 비영리 팬 메이드 데스크톱 컴패니언입니다.
