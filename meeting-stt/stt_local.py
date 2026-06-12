"""로컬 Whisper STT — faster-whisper 기반"""
import logging
from pathlib import Path

from config import WHISPER_MODEL, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE

logger = logging.getLogger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        logger.info(f"Whisper 모델 로딩: {WHISPER_MODEL} (device={WHISPER_DEVICE})")
        _model = WhisperModel(WHISPER_MODEL, device=WHISPER_DEVICE, compute_type=WHISPER_COMPUTE_TYPE)
        logger.info("모델 로딩 완료")
    return _model


def transcribe(audio_path: Path) -> str:
    """오디오 파일 → 한국어 텍스트.

    Raises:
        RuntimeError: 전사 실패
    """
    model = _get_model()
    logger.info(f"전사 시작: {audio_path.name} ({audio_path.stat().st_size / 1024 / 1024:.1f}MB)")

    segments, info = model.transcribe(
        str(audio_path),
        language="ko",
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
    )

    logger.info(f"언어 감지: {info.language} ({info.language_probability:.0%})")
    text = " ".join(seg.text.strip() for seg in segments)
    logger.info(f"전사 완료: {len(text)}자")
    return text
