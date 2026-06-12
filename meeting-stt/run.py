#!/usr/bin/env python3
"""voice-memos/ 폴더의 미처리 오디오를 전사하고 회의록을 생성.

사용법:
    python run.py               # 미처리 파일 전체 처리
    python run.py --reset       # 처리 이력 초기화 후 전체 재처리
    python run.py --list        # 처리 상태 목록 출력
"""
import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import stt
import notes
import notion
from config import VOICE_MEMOS_DIR, OUTPUT_DIR, PROCESSED_FILE, AUDIO_EXTS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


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
    logger.info(f"{'─' * 50}")
    logger.info(f"처리 시작: {filename}")

    result = {
        "filename": filename,
        "processed_at": datetime.now().isoformat(),
        "status": "error",
        "output": None,
        "notion_url": None,
        "error": None,
    }

    try:
        # 1. STT
        text = stt.transcribe(audio_path)

        # 2. 전사 텍스트 저장
        stt_path = OUTPUT_DIR / f"{audio_path.stem}_transcription.txt"
        stt_path.write_text(text, encoding="utf-8")
        logger.info(f"전사 저장: {stt_path.name}")

        # 3. 회의록 생성
        title = _make_title(filename)
        markdown = notes.generate(text, title)

        if markdown:
            md_path = OUTPUT_DIR / f"{audio_path.stem}_meeting_notes.md"
            md_path.write_text(markdown, encoding="utf-8")
            logger.info(f"회의록 저장: {md_path.name}")
            result["output"] = str(md_path)

            # 4. Notion 업로드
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="처리 이력 초기화 후 전체 재처리")
    parser.add_argument("--list", action="store_true", help="처리 상태 목록 출력")
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(exist_ok=True)
    VOICE_MEMOS_DIR.mkdir(exist_ok=True)

    processed = {} if args.reset else load_processed()

    if args.list:
        if not processed:
            print("처리된 파일 없음")
            return
        for name, info in processed.items():
            icon = "✅" if info["status"] == "done" else "❌"
            notion_url = info.get("notion_url") or ""
            notion_str = f"  → {notion_url}" if notion_url else ""
            print(f"{icon} {name}  ({info.get('processed_at', '')[:10]}){notion_str}")
        return

    # 미처리 + 오류 파일 탐색
    audio_files = sorted(
        [
            f for f in VOICE_MEMOS_DIR.iterdir()
            if f.is_file()
            and f.suffix.lower() in AUDIO_EXTS
            and not f.name.startswith(".")
            and (
                f.name not in processed
                or processed[f.name]["status"] == "error"
            )
        ],
        key=lambda x: x.stat().st_mtime,
    )

    if not audio_files:
        logger.info("처리할 파일 없음. voice-memos/ 폴더에 오디오 파일을 넣고 다시 실행하세요.")
        return

    logger.info(f"처리 대상: {len(audio_files)}개")
    results = [process_file(f, processed) for f in audio_files]

    done = sum(1 for r in results if r["status"] == "done")
    failed = len(results) - done
    logger.info(f"{'─' * 50}")
    logger.info(f"완료 {done}개 / 실패 {failed}개 — 결과: output/")


if __name__ == "__main__":
    main()
