<p align="center">
  <a href="../README.md">English</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <strong>한국어</strong>
</p>

# Project CHRISTINA — 마키세 크리스 멀티 스킨 Live2D 데스크톱 펫

> **STEINS;GATE · 마키세 크리스 / 牧瀬紅莉栖 (Amadeus · 세계선 변동률 1.048596)**  
> Windows x64 및 Apple Silicon macOS(M1 / M2 / M3 / M4 Max)를 지원하는 고정밀 **Live2D 데스크톱 컴패니언**입니다. 10종 스킨 전체에 **『STEINS;GATE RE:BOOT』 공식 E-mote 고해상도 헤드 및 리깅 로직**을 통합 적용했고, **머리를 가리지 않는 독립 플로팅 말풍선(배경 투명도 조절·음성 종료 완전 동기화)**, **130개 이상의 오프라인 보이스**(2009년 원작 120개 + Amadeus 전용 10개 + **재빌드 없는 커스텀 합성 보이스팩 불러오기**), 그리고 선택형 **Amadeus AI 브레인**(**멀티 모델 프로필 전환**, **보이스 뱅크 기반 100% 음자 일치 선택**, **로컬 대사 히스토리 & 일괄 TTS 합성 파이프라인**)을 제공합니다.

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
   - 10종 스킨 모두 **Re:Boot 공식 1024×1024 고해상도 헤드 & 3분할 뒷머리**를 공유하며, GPU 얼굴 마스크 클리핑(`Multiply` 홍조/음영)과 `Skin_08`·`Skin_09`의 공식 듀얼 팔 포즈(자연 팔 내림 ↔ 팔짱 끼기)를 지원합니다.

2. **130+ 오프라인 보이스 · 음성 길이 완전 동기화 · 실시간 FFT 립싱크**
   - **2009년 원작 이마이 아사미 보이스 120개** + **Amadeus/Agent 전용 10개** + **무제한 확장 가능한 커스텀 합성 보이스팩** 지원.
   - **1:1 오디오-말풍선 동기화**: 말풍선이 음성 전체 재생 시간 동안 유지되며 재생이 끝나거나 클릭할 때 정확히 동시에 닫힙니다.

3. **머리를 가리지 않는 플로팅 말풍선 & 네이티브 macOS / Windows 마감**
   - **독립 무포커스 플로팅 말풍선**: 전신·반신 모드 모두 크리스 머리 바로 위(~8px)에 포커스를 빼앗지 않고 자연스럽게 뜨며, 화면 상단 근처에서는 자동으로 좌/우로 회전 배치됩니다.
   - **말풍선 배경 불투명도 조절(15%–100%)**: 설정 탭에서 실시간 체크무늬 미리보기와 함께 조절 가능하며, 겹침 없는 클리핑 꼬리 디자인을 적용했습니다.
   - **공식 게임 앱 아이콘 & Apple 스타일 메뉴바 화이트 실루엣**:
     - MAGES. 공식 1024×1024 *STEINS;GATE* 마키세 크리스 macOS HIG 스쿼클 아이콘(`.icns` / `.ico` / `.png`) 적용.
     - macOS 상단 메뉴바에 **미래 가젯 연구소 라보멘 핀 배지** Apple Template 단색 실루엣(`@1x/@2x/@3x`, 다크 모드 자동 순백 / 라이트 모드 자동 순흑) 적용.
   - **편의 UX**: 제어판 상단 타이틀바 드래그 이동, 드래그 떨림을 제거한 스케일 슬라이더 & 원클릭 프리셋(`75% / 100% / 125% / 150%`), 퀵 버튼/상태바 숨김 토글, 글로벌 단축키(`Cmd/Ctrl+Shift+H` / `L`).

---

## 빠른 시작

```bash
git clone https://github.com/TrombeCryB/Project-CHRISTINA.git
cd Project-CHRISTINA/07_Desktop_App
pnpm install
pnpm start         # 소스 실행 (Windows 무창 실행: Launch_CHRISTINA.vbs)
pnpm package:mac   # Apple Silicon Mac (.dmg / .zip) 패키징
pnpm package:win   # Windows x64 인스톨러 패키징
pnpm test          # 24개 자동화 단위 테스트 실행
```

---

## 선택 기능: Amadeus AI 브레인 · 멀티 프로필 & 자가 성장 보이스 코퍼스

> **완전 선택 사항 · 프라이버시 우선**: 기본 데스크톱 펫은 **100% 오프라인, GPU/API 불필요**로 동작하며, 모든 AI·화면 보기·PC 상태 읽기·로컬 음성 합성은 **기본 OFF**입니다.

1. **멀티 프로필 AI 모델 관리**: 여러 API/커스텀 게이트웨이/Ollama/LM Studio/로컬 `.gguf` 설정을 이름별로 저장·복제·**연결 테스트**·원클릭 전환할 수 있으며 추론 모델(`reasoning_content`) 및 `/v1` 자동 보정을 지원합니다.
2. **보이스 뱅크 기반 선택(100% 음자 일치)**:
   - **보이스 우선 모드(기본)**: 현재 시각·실행 앱·메모리 상태에 맞는 상위 24개 후보 대사(**사용자 커스텀 보이스팩 최우선** + 2009 원작 120개, 최근 10개 반복 방지)를 모델에 제공해, 일치하는 대사를 직접 선택하게 함으로써 **0 VRAM·0 지연으로 자막과 음성이 100% 일치**합니다.
   - **자유 창작 모드**: 새로운 화면 관찰 대사를 수집하고 싶을 때 원클릭 전환.
3. **로컬 대사 히스토리 · 일반화 편집 · 일괄 TTS 합성 및 임포트**:
   - 모든 AI 대사는 로컬 `ai-dialogue-history.jsonl`에 텍스트·메타데이터만 자동 누적·중복 제거됩니다(**스크린샷은 저장하지 않음**).
   - 패널에서 **☆ 즐겨찾기**, **✎ 프로젝트명 일반화 편집**, **TTS 코퍼스 JSON 내보내기** 후 `08_Automation/batch_synthesize_corpus.py`로 Colab/로컬 Qwen3-TTS 일괄 합성 → 앱에서 폴더를 바로 불러오면 재빌드 없이 즉시 반영됩니다.

### 하드웨어 권장 사양

| 사용 모드 | 권장 하드웨어 | 필수 소프트웨어 |
| :--- | :--- | :--- |
| **기본 펫 + 130 보이스 / 클라우드 API + 커스텀 보이스팩** | Windows 10/11 x64 또는 Apple Silicon Mac (RAM 4GB+, 로컬 VRAM 불필요) | 패키지판 별도 설치 불필요 (소스 실행: Node 20 + pnpm) |
| **로컬 7B VLM (`GGUF` + `mmproj`)** | **Windows**: NVIDIA VRAM 8GB+ / **Mac**: Apple Silicon 16GB+ | `llama.cpp`(`llama-server`) 또는 Ollama / LM Studio |
| **로컬 크리스 AI 음성 (`Qwen3-TTS` / `GPT-SoVITS`)** | **Windows**: NVIDIA RTX VRAM 8GB+ / **Mac**: Apple Silicon 16GB+ (MPS) | Python 3.10+, PyTorch, 음성 가중치 |

> **팬 프로젝트 안내**: *STEINS;GATE* 및 *마키세 크리스*의 저작권은 MAGES. / 5pb. / Nitroplus에 있습니다. 본 프로젝트는 연구 및 개인용 비영리 팬 메이드 데스크톱 컴패니언입니다.
