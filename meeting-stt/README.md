# meeting-stt

음성 파일을 한국어로 전사하고 마크다운 회의록을 자동 생성.

| 기능 | 필수 여부 |
|------|----------|
| STT (로컬 Whisper) | 선택 (기본값) |
| STT (Gemini API) | 선택 |
| 회의록 생성 (Claude) | 선택 |
| Notion 업로드 | 선택 |
| 폴더 자동 감시 (iCloud/GDrive) | 선택 |

---

## 빠른 시작

```bash
# 1. 의존성 설치
pip install -r requirements.txt

# 2. 환경변수 설정
cp .env.example .env
# .env 편집 (최소한 STT_BACKEND만 확인해도 됨)

# 3. 오디오 파일을 voice-memos/ 폴더에 넣기

# 4. 실행
python run.py
```

결과물은 `output/` 폴더에 저장됨:
- `파일명_transcription.txt` — 전사 텍스트 (항상 생성)
- `파일명_meeting_notes.md` — 마크다운 회의록 (ANTHROPIC_API_KEY 있을 때)

---

## STT 백엔드 선택

`.env`에서 `STT_BACKEND`로 선택.

### 로컬 Whisper (기본값, 무료)

```env
STT_BACKEND=local
```

API 없이 로컬에서 실행. 첫 실행 시 모델 파일 자동 다운로드.

**모델 선택** — `stt.py` 또는 `.env`에서 변경:

```env
WHISPER_MODEL=large-v3-turbo   # 기본값
```

| 모델 | 크기 | VRAM | 한국어 품질 | 속도 (1시간 기준) |
|------|------|------|------------|-----------------|
| `medium` | 1.5GB | 5GB | 충분 (최소선) | CPU ~10분, GPU ~2분 |
| `large-v3-turbo` | 1.6GB | 6GB | **매우 좋음** ← 기본값 | CPU ~25분, GPU ~3분 |
| `large-v3` | 6.2GB | 10GB | 최상 | CPU ~40분, GPU ~5분 |

- **GPU 없는 경우**: `medium` 권장
- **M시리즈 맥**: `large-v3-turbo` — MPS 가속 자동 사용
- **CUDA GPU 8GB+**: `large-v3-turbo` 또는 `large-v3`

### Gemini API

```env
STT_BACKEND=gemini
GEMINI_API_KEY=your_key_here
GEMINI_STT_MODEL=gemini-2.5-flash   # 기본값
```

로컬 GPU 없을 때 유용. 모델 폴백: `gemini-2.5-flash` → `gemini-2.5-pro` → `gemini-2.5-flash-lite`.

---

## 회의록 자동 생성 (선택)

```env
ANTHROPIC_API_KEY=your_key_here
```

Claude가 전사 텍스트를 안건/결정사항/Action Items 포함 마크다운 회의록으로 정리.
API 키 없으면 전사 텍스트만 저장되고 오류 없이 계속 진행.

---

## Notion 업로드 (선택)

```env
NOTION_API_KEY=your_integration_token
NOTION_DATABASE_ID=your_database_id
```

회의록이 생성된 경우 자동으로 Notion 데이터베이스에 페이지 생성.
Notion Integration 설정은 [공식 문서](https://developers.notion.com/docs/create-a-notion-integration) 참고.

---

## 폴더 자동 감시 (watch.py)

`run.py`는 한 번 실행하고 끝. `watch.py`는 폴더를 계속 감시하며 새 파일이 생기면 자동 처리.

```bash
python watch.py
```

기본값은 `voice-memos/` 감시. iCloud Drive나 Google Drive 폴더를 감시하려면:

```env
# iCloud Drive
WATCH_PATH=~/Library/Mobile Documents/com~apple~CloudDocs/voicememos

# Google Drive (macOS)
WATCH_PATH=~/Library/CloudStorage/GoogleDrive-you@example.com/My Drive/voicememos

# 폴링 간격 (초, 기본 30)
POLL_INTERVAL=30
```

iCloud 미동기화 파일(`.icloud` 플레이스홀더)은 자동으로 다운로드 트리거 후 재시도.

---

## CLI 옵션 (run.py)

```bash
python run.py           # 미처리 파일만 처리 (오류 파일은 재시도)
python run.py --reset   # 처리 이력 초기화 후 전체 재처리
python run.py --list    # 처리 상태 목록 확인
```

처리 이력은 `.processed.json`에 기록됨.

---

## 지원 형식

`.m4a` `.mp3` `.wav` `.ogg` `.aac` `.opus` `.webm` `.flac`

---

## 요구사항

- Python 3.10+
- ffmpeg (긴 오디오 청크 분할용, 선택)

```bash
brew install ffmpeg        # macOS
apt install ffmpeg         # Ubuntu/Debian
```
