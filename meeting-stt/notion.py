"""Notion 데이터베이스에 회의록 업로드.

NOTION_API_KEY + NOTION_DATABASE_ID 없으면 건너뜀.
"""
import logging
import re
from datetime import datetime

import requests

from config import NOTION_API_KEY, NOTION_DATABASE_ID

logger = logging.getLogger(__name__)

NOTION_API_URL = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
MAX_TEXT_LEN = 2000   # Notion rich_text 한 덩어리 최대 길이
MAX_BLOCKS = 95       # 한 요청당 최대 블록 수 (여유분 포함)
NUMBERED_RE = re.compile(r"^\d+\.\s+(.+)")


def _rich(text: str) -> list[dict]:
    """텍스트를 rich_text 리스트로 변환. 2000자 넘으면 잘라냄."""
    return [{"type": "text", "text": {"content": text[:MAX_TEXT_LEN]}}]


def _md_to_blocks(markdown: str) -> list[dict]:
    """마크다운 → Notion 블록 리스트 (기본 포맷 지원)."""
    blocks = []
    for line in markdown.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            blocks.append({"type": "heading_2", "heading_2": {"rich_text": _rich(s[3:])}})
        elif s.startswith("### "):
            blocks.append({"type": "heading_3", "heading_3": {"rich_text": _rich(s[4:])}})
        elif s.startswith("- [x] ") or s.startswith("- [X] "):
            blocks.append({"type": "to_do", "to_do": {"rich_text": _rich(s[6:]), "checked": True}})
        elif s.startswith("- [ ] "):
            blocks.append({"type": "to_do", "to_do": {"rich_text": _rich(s[6:]), "checked": False}})
        elif s.startswith("- "):
            blocks.append({"type": "bulleted_list_item", "bulleted_list_item": {"rich_text": _rich(s[2:])}})
        elif m := NUMBERED_RE.match(s):
            blocks.append({"type": "numbered_list_item", "numbered_list_item": {"rich_text": _rich(m.group(1))}})
        else:
            blocks.append({"type": "paragraph", "paragraph": {"rich_text": _rich(s)}})
    return blocks


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {NOTION_API_KEY}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


def upload(title: str, markdown: str) -> str | None:
    """Notion 데이터베이스에 페이지 생성.

    Returns:
        생성된 페이지 URL, 또는 None (설정 없거나 실패 시)
    """
    if not NOTION_API_KEY or not NOTION_DATABASE_ID:
        logger.info("Notion 설정 없음 — 업로드 건너뜀")
        return None

    today = datetime.now().strftime("%Y-%m-%d")
    page_title = title if title else f"회의록 — {today}"

    # 페이지 생성
    payload = {
        "parent": {"database_id": NOTION_DATABASE_ID},
        "properties": {
            "Name": {"title": [{"type": "text", "text": {"content": page_title}}]},
        },
    }
    try:
        resp = requests.post(f"{NOTION_API_URL}/pages", headers=_headers(), json=payload, timeout=30)
        resp.raise_for_status()
        page = resp.json()
        page_id = page["id"]
        page_url = page["url"]
    except Exception as e:
        logger.error(f"Notion 페이지 생성 실패: {e}")
        return None

    # 블록 추가 (100블록 단위 청크)
    blocks = _md_to_blocks(markdown)
    for i in range(0, len(blocks), MAX_BLOCKS):
        chunk = blocks[i:i + MAX_BLOCKS]
        try:
            resp = requests.patch(
                f"{NOTION_API_URL}/blocks/{page_id}/children",
                headers=_headers(),
                json={"children": chunk},
                timeout=30,
            )
            resp.raise_for_status()
        except Exception as e:
            logger.error(f"Notion 블록 추가 실패 (청크 {i}~{i+MAX_BLOCKS}): {e}")
            return page_url  # 페이지는 생성됐으니 URL 반환

    logger.info(f"Notion 업로드 완료: {page_url}")
    return page_url
