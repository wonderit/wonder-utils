# wonder-utils

개인 개발 유틸리티 모음. 어느 레포에서든 바로 쓸 수 있게 설계.

| 도구 | 설명 |
|---|---|
| [md2html](#md2html) | `docs/*.md` → 테마 입힌 HTML. 크롬으로 문서 보기 (IDE 불필요) |
| [meeting-stt](meeting-stt/) | 음성 메모 → STT → Claude 회의록 → Notion 업로드 파이프라인 |

## 설치

```bash
git clone https://github.com/wonderit/wonder-utils ~/workplace/wonderx/wonder-utils
echo 'export PATH="$HOME/workplace/wonderx/wonder-utils/bin:$PATH"' >> ~/.zshrc
pip3 install markdown   # md2html 의존성 (이것 하나뿐)
```

## md2html

MD가 source of truth, HTML은 열람용 빌드 산출물이라는 철학.
git에는 `.md`만 올리고(GitHub이 알아서 렌더), 로컬에서는 HTML로 본다.

```bash
cd your-repo
md2html                    # ./docs 전체 변환 → docs/index.html 생성
md2html --theme notion     # 테마 선택
md2html --list-themes      # default | linear | notion | stripe
md2html path/to/docs       # 대상 디렉토리 지정
```

- `.md` 간 상대 링크는 `.html`로 자동 변환 — 브라우저에서 그대로 클릭 탐색
- `docs/index.html`에 전체 문서 트리 인덱스 자동 생성
- 한글 어절 단위 줄바꿈(`keep-all`), 라이트/다크 모드, 표/코드/체크리스트/콜아웃 스타일링

대상 레포 `.gitignore`에 추가 권장:

```gitignore
docs/**/*.html
docs/_design/style.css
```

### 테마

선택한 테마는 `<docs>/_design/style.css`로 생성된다.
이미 손으로 만든 `style.css`가 있으면(생성 마커 없음) 건드리지 않는다 —
레포 전용 커스텀 디자인은 그 파일을 직접 수정하면 됨.

| 테마 | 느낌 |
|---|---|
| `default` | GitHub 풍 클린 문서. 라이트/다크 자동 |
| `linear` | 초저휘도 다크 + 라벤더 악센트. 항상 다크 |
| `notion` | 따뜻한 그레이 + 차콜 잉크. 문서 가독성 중심 |
| `stripe` | 딥 네이비 + 인디고. 에디토리얼 밀도 |

테마 디자인 토큰 출처: [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md)

## meeting-stt

음성 메모 폴더를 감시해서 STT(faster-whisper 로컬 / Gemini API 선택) → Claude 회의록 생성 → Notion 업로드까지 자동 처리. 설정은 전부 `.env`로 — [meeting-stt/README.md](meeting-stt/README.md) 참고.

## License

MIT
