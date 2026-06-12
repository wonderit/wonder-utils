"""STT 디스패처 — STT_BACKEND 설정에 따라 local/gemini 중 하나를 호출."""
import logging
from pathlib import Path

from config import STT_BACKEND, AUDIO_EXTS

logger = logging.getLogger(__name__)

MIME_MAP = {
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".aac": "audio/aac",
    ".opus": "audio/opus",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
}


def transcribe(audio_path: Path) -> str:
    """오디오 파일 → 전사 텍스트.

    STT_BACKEND 값에 따라 로컬 Whisper 또는 Gemini API 사용.

    Raises:
        RuntimeError: 전사 실패
        ValueError: 지원하지 않는 백엔드
    """
    if not audio_path.exists():
        raise RuntimeError(f"파일 없음: {audio_path}")
    if audio_path.suffix.lower() not in AUDIO_EXTS:
        raise RuntimeError(f"지원하지 않는 형식: {audio_path.suffix}")

    backend = STT_BACKEND.lower()
    logger.info(f"STT 백엔드: {backend}")

    if backend == "local":
        import stt_local
        return stt_local.transcribe(audio_path)
    elif backend == "gemini":
        import stt_gemini
        mime = MIME_MAP.get(audio_path.suffix.lower(), "audio/mp4")
        return stt_gemini.transcribe(audio_path, mime_type=mime)
    else:
        raise ValueError(f"알 수 없는 STT_BACKEND: '{backend}' (local | gemini 중 선택)")
