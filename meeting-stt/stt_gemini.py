"""Gemini API STT — google-genai 기반"""
import asyncio
import logging
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from config import GEMINI_API_KEY, GEMINI_STT_MODEL

logger = logging.getLogger(__name__)

# 주어진 모델 실패 시 순서대로 폴백
_FALLBACK_MODELS = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite"]

CHUNK_SECONDS = 600  # 10분


def _model_priority(primary: str) -> list[str]:
    return [primary] + [m for m in _FALLBACK_MODELS if m != primary]


def _is_hallucination(text: str) -> bool:
    """반복 루프 환각 감지."""
    if not text or len(text) < 50:
        return False

    # 한글 비율 체크 — 500자 이상인데 한글이 20% 미만이면 이상
    compact = [ch for ch in text if not ch.isspace()]
    if len(compact) > 500:
        hangul_ratio = sum("가" <= ch <= "힣" for ch in compact) / len(compact)
        if hangul_ratio < 0.2:
            logger.warning(f"STT 환각 의심 (한글 비율 {hangul_ratio:.0%})")
            return True

    tokens = text.split()
    if not tokens:
        return False
    top_word, top_count = Counter(tokens).most_common(1)[0]
    if top_count / len(tokens) >= 0.4:
        logger.warning(f"STT 환각 감지: '{top_word}' {top_count}/{len(tokens)}회")
        return True

    return False


def _get_client():
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY가 설정되지 않았다. .env를 확인해라.")
    from google import genai
    return genai.Client(api_key=GEMINI_API_KEY)


async def _transcribe_bytes(audio_data: bytes, mime_type: str) -> str:
    """바이트 데이터 전사 — 모델 폴백 포함."""
    from google.genai import types

    client = _get_client()
    audio_part = types.Part(inline_data=types.Blob(mime_type=mime_type, data=audio_data))
    prompt = (
        "이 오디오를 한국어로 정확하게 전사해줘. "
        "전사된 텍스트만 출력해. 다른 설명 없이. "
        "영어가 섞여 있으면 영어 그대로 유지해."
    )

    for model in _model_priority(GEMINI_STT_MODEL):
        try:
            logger.info(f"Gemini STT 시도: {model}")
            response = await asyncio.wait_for(
                asyncio.to_thread(
                    client.models.generate_content,
                    model=model,
                    contents=[audio_part, prompt],
                ),
                timeout=300,
            )
            if response.candidates and response.candidates[0].content:
                parts = response.candidates[0].content.parts
                text = "\n".join(p.text for p in parts if hasattr(p, "text") and p.text).strip()
                if text and not _is_hallucination(text):
                    logger.info(f"Gemini STT 성공 ({model}): {len(text)}자")
                    return text
                logger.warning(f"Gemini STT 환각 또는 빈 응답: {model}")
        except asyncio.TimeoutError:
            logger.warning(f"Gemini STT 타임아웃: {model}")
        except Exception as e:
            logger.warning(f"Gemini STT 실패 ({model}): {str(e)[:120]}")
        await asyncio.sleep(0.5)

    raise RuntimeError("모든 Gemini 모델 실패")


def _get_duration(path: Path) -> float:
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=30,
        )
        return float(out.stdout.strip())
    except Exception:
        return 0.0


async def transcribe_async(audio_path: Path, mime_type: str = "audio/mp4") -> str:
    """파일 경로 기반 비동기 전사. 15분 초과 시 10분 청크 분할."""
    duration = _get_duration(audio_path)

    if duration <= CHUNK_SECONDS * 1.5:
        return await _transcribe_bytes(audio_path.read_bytes(), mime_type)

    logger.info(f"긴 오디오 ({duration / 60:.0f}분) — {CHUNK_SECONDS // 60}분 청크 분할")
    with tempfile.TemporaryDirectory() as td:
        pattern = f"{td}/chunk_%03d.m4a"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-v", "quiet", "-i", str(audio_path),
                 "-f", "segment", "-segment_time", str(CHUNK_SECONDS),
                 "-reset_timestamps", "1", "-c", "copy", pattern],
                check=True, timeout=300,
            )
        except Exception as e:
            logger.warning(f"ffmpeg 분할 실패 ({e}) — 통째 전사로 폴백")
            return await _transcribe_bytes(audio_path.read_bytes(), mime_type)

        chunks = sorted(Path(td).glob("chunk_*.m4a"))
        texts = []
        for i, chunk in enumerate(chunks):
            logger.info(f"청크 전사 {i + 1}/{len(chunks)}")
            texts.append(await _transcribe_bytes(chunk.read_bytes(), "audio/mp4"))
        return "\n\n".join(texts)


def transcribe(audio_path: Path, mime_type: str = "audio/mp4") -> str:
    """동기 래퍼 — run.py에서 사용."""
    return asyncio.run(transcribe_async(audio_path, mime_type))
