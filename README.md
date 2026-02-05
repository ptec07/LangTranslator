# Lang Translator

PDF 번역 데스크톱 애플리케이션 - 로컬 LLM 기반 영한 번역기

## 개요

Lang Translator는 영어 PDF 문서를 한국어로 번역하는 데스크톱 애플리케이션입니다.
모든 번역이 로컬에서 수행되어 프라이버시를 보장합니다.

### 주요 기능

- PDF 텍스트 추출 및 번역
- 실시간 진행 상태 표시
- 번역된 PDF 생성 및 저장
- 번역 취소 기능

## 시스템 요구사항

- **운영체제**: Windows 10/11
- **Python**: 3.11 이상, 3.14 미만
- **RAM**: 8GB 이상 (32GB 권장)
- **Ollama**: 로컬 설치 필수

## 설치

### 1. Ollama 설치

[Ollama 공식 사이트](https://ollama.ai)에서 Ollama를 설치합니다.

```bash
# 번역 모델 다운로드
ollama pull qwen2.5:7b-instruct-q4_K_M
```

### 2. 프로젝트 설치

```bash
# 저장소 클론
git clone <repository-url>
cd lang-translator

# uv를 사용한 설치 (권장)
uv sync

# 또는 pip 사용
pip install -e .

# 개발 의존성 포함 설치
pip install -e ".[dev]"
```

## 사용법

### 애플리케이션 실행

```bash
# 방법 1: 모듈로 실행
python -m lang_translator

# 방법 2: 스크립트로 실행
lang-translator
```

### 기본 워크플로우

1. **파일 열기**: `파일 > 열기` 또는 `Ctrl+O`로 PDF 파일을 엽니다.
2. **번역 시작**: `번역 시작` 버튼 또는 `Ctrl+T`로 번역을 시작합니다.
3. **저장**: 번역 완료 후 `저장` 버튼 또는 `Ctrl+S`로 결과를 저장합니다.

### 키보드 단축키

| 단축키 | 기능 |
|--------|------|
| `Ctrl+O` | 파일 열기 |
| `Ctrl+T` | 번역 시작 |
| `Ctrl+S` | 저장 |
| `ESC` | 번역 취소 |
| `Alt+F4` | 종료 |

## 설정

환경 변수 또는 `.env` 파일을 통해 설정을 변경할 수 있습니다.

```bash
# .env 파일 예시
LANG_TRANSLATOR_OLLAMA_HOST=http://localhost:11434
LANG_TRANSLATOR_MODEL_NAME=qwen2.5:7b-instruct-q4_K_M
LANG_TRANSLATOR_CHUNK_SIZE=2000
LANG_TRANSLATOR_TEMPERATURE=0.3
LANG_TRANSLATOR_MAX_FILE_SIZE_MB=100
LANG_TRANSLATOR_MAX_PAGES=500
LANG_TRANSLATOR_LOG_LEVEL=INFO
```

### 설정 항목

| 환경 변수 | 기본값 | 설명 |
|-----------|--------|------|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama 서버 주소 |
| `MODEL_NAME` | `qwen2.5:7b-instruct-q4_K_M` | 번역 모델명 |
| `CHUNK_SIZE` | `2000` | 텍스트 청크 크기 |
| `TEMPERATURE` | `0.3` | LLM 온도 (낮을수록 일관성 높음) |
| `MAX_FILE_SIZE_MB` | `100` | 최대 파일 크기 (MB) |
| `MAX_PAGES` | `500` | 최대 페이지 수 |

## 개발

### 테스트 실행

```bash
# 전체 테스트
pytest

# 커버리지 포함
pytest --cov=lang_translator --cov-report=html

# 특정 테스트만
pytest tests/test_chunker.py -v
```

### 코드 품질

```bash
# 린팅
ruff check .

# 포맷팅
ruff format .

# 타입 체크
mypy lang_translator
```

### 프로젝트 구조

```
lang_translator/
├── __init__.py          # 패키지 초기화
├── __main__.py          # 진입점
├── config/
│   ├── __init__.py
│   └── settings.py      # pydantic-settings 기반 설정
├── core/
│   ├── __init__.py
│   ├── chunker.py       # 텍스트 청킹
│   └── translator.py    # 번역 파이프라인
├── llm/
│   ├── __init__.py
│   └── ollama_client.py # Ollama API 클라이언트
├── pdf/
│   ├── __init__.py
│   ├── extractor.py     # PDF 텍스트 추출
│   └── generator.py     # PDF 생성
├── ui/
│   ├── __init__.py
│   ├── main_window.py   # 메인 윈도우
│   ├── preview_widget.py # 미리보기
│   └── progress_widget.py # 진행률
└── resources/
    └── fonts/           # 한글 폰트
tests/
├── conftest.py          # pytest 픽스처
├── test_*.py            # 테스트 모듈
```

## 제한사항

- **지원 언어**: 영어 → 한국어 단방향 번역만 지원
- **PDF 형식**: 텍스트 기반 PDF만 지원 (스캔 이미지 PDF 미지원)
- **파일 크기**: 최대 100MB, 500페이지
- **네트워크**: 외부 API 사용 안 함 (로컬 전용)

## 기술 스택

- **UI**: PyQt6
- **PDF**: PyMuPDF (fitz)
- **LLM**: Ollama + Qwen2.5
- **설정**: pydantic-settings
- **테스트**: pytest, pytest-qt, pytest-asyncio

## 변경 이력

프로젝트의 모든 변경 사항은 [CHANGELOG.md](CHANGELOG.md)에서 확인할 수 있습니다.

## 라이선스

MIT License

## 기여

이슈와 풀 리퀘스트를 환영합니다.
