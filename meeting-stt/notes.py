"""전사 텍스트 → 마크다운 회의록 (Claude API).

ANTHROPIC_API_KEY 없으면 빈 문자열 반환 — 호출부에서 전사 텍스트만 저장.
"""
import logging

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)


def generate(transcription: str, title: str, attendees: str = "") -> str:
    """전사 텍스트 → 마크다운 회의록.

    Returns:
        마크다운 문자열. API 키 없거나 실패 시 빈 문자열.
    """
    if not ANTHROPIC_API_KEY:
        logger.info("ANTHROPIC_API_KEY 없음 — 회의록 생성 건너뜀")
        return ""

    try:
        import anthropic
    except ImportError:
        logger.warning("anthropic 패키지 없음 — pip install anthropic")
        return ""

    attendees_line = f"- 참석자: {attendees}\n" if attendees else "- 참석자: (전사 내용에서 추출해줘)\n"

    prompt = (
        f"아래 회의 전사 내용을 마크다운 회의록으로 정리해줘.\n\n"
        f"형식:\n"
        f"## {title}\n"
        f"{attendees_line}"
        f"- 주요 안건 (번호 매기기)\n"
        f"- 각 안건별 논의 내용 요약\n"
        f"- 결정 사항 (체크박스: - [ ])\n"
        f"- Action Items (담당자 + 기한)\n\n"
        f"헤딩은 ## 와 ### 만 사용. #### 이하 절대 금지.\n\n"
        f"전사 내용:\n{transcription}"
    )

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        logger.info("회의록 생성 완료")
        return message.content[0].text
    except Exception as e:
        logger.error(f"Claude API 호출 실패: {e}")
        return ""
