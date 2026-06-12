#!/usr/bin/env python3
"""폴더 감시 데몬 — 새 오디오 파일을 감지하면 자동으로 전사 + 회의록 생성.

WATCH_PATH 설정 시 해당 경로를 감시 (iCloud Drive, Google Drive 등).
WATCH_PATH 없으면 voice-memos/ 폴더를 감시.

사용법:
    python watch.py          # 포그라운드 실행
    python watch.py &        # 백그라운드 실행

iCloud Drive 예시 (.env):
    WATCH_PATH=~/Library/Mobile Documents/com~apple~CloudDocs/voicememos

Google Drive 예시 (.env):
    WATCH_PATH=~/Library/CloudStorage/GoogleDrive-you@example.com/My Drive/voicememos
"""
import asyncio
import json
import logging
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import stt
import notes
import notion
from config import VOICE_MEMOS_DIR, OUTPUT_DIR, PROCESSED_FILE, AUDIO_EXTS, WATCH_PATH, POLL_INTERVAL

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def _watch_dir() -> Path:
    """감시할 디렉토리 결정 — WATCH_PATH 우선, 없으면 voice-memos/."""
    if WATCH_PATH and WATCH_PATH.exists():
        return WATCH_PATH
    if WATCH_PATH and not WATCH_PATH.exists():
        logger.warning(f"WATCH_PATH 없음: {WATCH_PATH} — voice-memos/ 로 폴백")
    return VOICE_MEMOS_DIR


def _trigger_icloud_download(path: Path) -> None:
    """iCloud 미동기화 파일 다운로드 트리거 (macOS 전용)."""
    try:
        subprocess.run(["brctl", "download", str(path)], capture_output=True, timeout=10)
    except Exception:
        pass


def load_processed() -> dict:
    if PROCESSED_FILE.exists():
        try:
            return json.loads(PROCESSED_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def save_processed(data: dict) -> None:
    PROCESSED_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _make_title(filename: str) -> str:
    return f"{Path(filename).stem} 회의록 — {datetime.now().strftime('%Y-%m-%d')}"


def process_file(audio_path: Path, processed: dict) -> dict:
    filename = audio_path.name
    logger.info(f"새 파일 처리: {filename}")

    result = {
        "filename": filename,
        "processed_at": datetime.now().isoformat(),
        "status": "error",
        "output": None,
        "notion_url": None,
        "error": None,
    }

    try:
        OUTPUT_DIR.mkdir(exist_ok=True)

        text = stt.transcribe(audio_path)
        stt_path = OUTPUT_DIR / f"{audio_path.stem}_transcription.txt"
        stt_path.write_text(text, encoding="utf-8")

        title = _make_title(filename)
        markdown = notes.generate(text, title)

        if markdown:
            md_path = OUTPUT_DIR / f"{audio_path.stem}_meeting_notes.md"
            md_path.write_text(markdown, encoding="utf-8")
            result["output"] = str(md_path)
            notion_url = notion.upload(title, markdown)
            if notion_url:
                result["notion_url"] = notion_url
                logger.info(f"Notion: {notion_url}")
        else:
            result["output"] = str(stt_path)

        result["status"] = "done"
        logger.info(f"완료: {filename}")

    except Exception as e:
        result["error"] = str(e)
        logger.error(f"실패: {filename} — {e}")

    processed[filename] = result
    save_processed(processed)
    return result


async def watch_loop() -> None:
    watch_dir = _watch_dir()
    processed = load_processed()
    in_progress: set[str] = set()

    logger.info(f"감시 시작: {watch_dir}")
    logger.info(f"폴링 간격: {POLL_INTERVAL}초 / 기존 처리 파일: {len(processed)}개")

    if not watch_dir.exists():
        logger.error(f"감시 폴더 없음: {watch_dir}")
        logger.error("WATCH_PATH를 확인하거나 voice-memos/ 폴더를 생성하세요.")
        return

    while True:
        try:
            new_files = sorted(
                [
                    f for f in watch_dir.iterdir()
                    if f.is_file()
                    and f.suffix.lower() in AUDIO_EXTS
                    and not f.name.startswith(".")
                    and not f.name.endswith(".icloud")   # iCloud 미동기화 플레이스홀더
                    and f.name not in processed
                    and f.name not in in_progress
                ],
                key=lambda x: x.stat().st_mtime,
            )

            for audio_path in new_files:
                # 파일 읽기 가능 여부 확인 (iCloud 동기화 중이면 OSError)
                try:
                    with open(audio_path, "rb") as f:
                        f.read(1024)
                except OSError:
                    logger.info(f"iCloud 동기화 중 — 다운로드 트리거: {audio_path.name}")
                    _trigger_icloud_download(audio_path)
                    continue

                in_progress.add(audio_path.name)
                await asyncio.to_thread(process_file, audio_path, processed)
                in_progress.discard(audio_path.name)

        except Exception as e:
            logger.error(f"감시 루프 오류: {e}", exc_info=True)

        await asyncio.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    asyncio.run(watch_loop())
