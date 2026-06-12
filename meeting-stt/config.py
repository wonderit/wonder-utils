"""설정 — .env 파일에서 로드. 하드코딩된 경로/키 없음."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── STT 백엔드 ─────────────────────────────────────────────────────────
# "local"  — faster-whisper (로컬 실행, API 불필요)
# "gemini" — Gemini API (GEMINI_API_KEY 필요)
STT_BACKEND = os.getenv("STT_BACKEND", "local")

# 로컬 Whisper 설정
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "large-v3-turbo")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "auto")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "auto")

# Gemini 설정
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_STT_MODEL = os.getenv("GEMINI_STT_MODEL", "gemini-2.5-flash")

# ── 폴더 감시 (watch.py 전용) ──────────────────────────────────────────
# 비워두면 voice-memos/ 폴더를 직접 감시
# iCloud 예시: ~/Library/Mobile Documents/com~apple~CloudDocs/voicememos
# GDrive 예시: ~/Library/CloudStorage/GoogleDrive-you@example.com/My Drive/voicememos
WATCH_PATH = Path(os.getenv("WATCH_PATH", "")).expanduser() if os.getenv("WATCH_PATH") else None
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))

# ── 회의록 생성 ────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

# ── Notion 업로드 ──────────────────────────────────────────────────────
NOTION_API_KEY = os.getenv("NOTION_API_KEY", "")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID", "")

# ── 경로 ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
VOICE_MEMOS_DIR = BASE_DIR / "voice-memos"
OUTPUT_DIR = BASE_DIR / "output"
PROCESSED_FILE = BASE_DIR / ".processed.json"

AUDIO_EXTS = {".m4a", ".ogg", ".mp3", ".wav", ".aac", ".opus", ".webm", ".flac"}
