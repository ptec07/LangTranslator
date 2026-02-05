# Changelog

이 프로젝트의 모든 주목할 만한 변경 사항이 이 파일에 기록됩니다.

형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 기반으로 하며,
이 프로젝트는 [Semantic Versioning](https://semver.org/lang/ko/)을 따릅니다.

## [Unreleased]

## [0.2.0] - 2026-02-05

### Changed

#### LLM 백엔드 변경: Ollama -> llama-cpp-python

- **의존성 변경**: `ollama` 패키지를 `llama-cpp-python`으로 교체
- **직접 GGUF 로딩**: Ollama 서버 없이 GGUF 모델 파일을 직접 로드
- **설정 변경**:
  - 삭제: `OLLAMA_HOST` 환경 변수
  - 추가: `GGUF_MODEL_PATH` - GGUF 모델 파일 경로 (필수)
  - 추가: `N_CTX` - 컨텍스트 윈도우 크기 (기본: 4096)
  - 추가: `N_THREADS` - CPU 스레드 수 (기본: 자동 감지)
- **API 호환성 유지**: `translate()`, `translate_async()` 등 동일 인터페이스 유지

### Migration Guide

Ollama에서 llama-cpp-python으로 마이그레이션하려면:

1. GGUF 모델 파일을 다운로드합니다:
   ```bash
   huggingface-cli download Qwen/Qwen2.5-7B-Instruct-GGUF qwen2.5-7b-instruct-q4_k_m.gguf --local-dir C:\models
   ```

2. 환경 변수를 업데이트합니다:
   ```bash
   # 기존 (삭제)
   # LANG_TRANSLATOR_OLLAMA_HOST=http://localhost:11434

   # 신규 (추가)
   LANG_TRANSLATOR_GGUF_MODEL_PATH=C:/models/qwen2.5-7b-instruct-q4_k_m.gguf
   ```

3. 의존성을 업데이트합니다:
   ```bash
   uv sync
   # 또는
   pip install -e .
   ```

## [0.1.0] - 2026-02-05

SPEC-TRANSLATE-001 구현을 완료한 초기 릴리스입니다.

### Added

#### 핵심 기능

- **PDF 텍스트 추출** (REQ-001)
  - PyMuPDF 기반 텍스트 추출기 구현
  - 페이지별 구조 유지 및 메타데이터 추출
  - 파일 크기 제한 (최대 100MB)
  - 페이지 수 제한 (최대 500페이지)
  - 암호화된 PDF 감지 및 거부

- **Ollama 기반 번역** (REQ-002)
  - 로컬 Ollama 서버 연동 클라이언트
  - Qwen2.5-7B-Instruct-Q4_K_M 모델 지원
  - 동기/비동기 번역 인터페이스
  - 스트리밍 번역 지원
  - 청크 단위 텍스트 분할 (최대 2000자)
  - 자동 재시도 로직 (최대 3회)

- **실시간 진행 상태 표시** (REQ-003)
  - 진행률 바 위젯
  - 현재 페이지/총 페이지 표시
  - 현재 청크/총 청크 표시
  - 예상 남은 시간 계산 및 표시

- **번역 결과 PDF 생성** (REQ-004)
  - PyMuPDF 기반 PDF 생성기
  - 한글 폰트 지원 (PyMuPDF 내장)
  - A4 페이지 레이아웃
  - 페이지 번호 자동 삽입
  - 메타데이터 설정 지원

- **번역 취소 기능** (REQ-005)
  - 취소 토큰 기반 안전한 중단
  - ESC 키 단축키 지원
  - 부분 번역 결과 보존

#### UI/UX

- **PyQt6 데스크톱 애플리케이션**
  - 메인 윈도우 (1200x800 기본 크기)
  - 원본/번역 텍스트 이중 패널 미리보기
  - 메뉴바 (파일, 번역, 도움말)
  - 툴바 (파일 열기, 번역 시작, 저장)
  - 상태 바 (연결 상태, 작업 상태)

- **키보드 단축키**
  - `Ctrl+O`: 파일 열기
  - `Ctrl+T`: 번역 시작
  - `Ctrl+S`: 저장
  - `ESC`: 번역 취소
  - `Alt+F4`: 종료

- **시각적 피드백**
  - 번역 완료 시 진행률 바 색상 변경 (녹색 -> 파랑)
  - 오류 발생 시 빨간색 상태 메시지
  - 취소 시 주황색 상태 메시지

#### 설정 및 구성

- **pydantic-settings 기반 설정 관리**
  - 환경 변수 지원 (`LANG_TRANSLATOR_` 접두사)
  - `.env` 파일 지원
  - 설정 항목:
    - `OLLAMA_HOST`: Ollama 서버 주소 (기본: http://localhost:11434)
    - `MODEL_NAME`: 번역 모델명 (기본: qwen2.5:7b-instruct-q4_K_M)
    - `CHUNK_SIZE`: 텍스트 청크 크기 (기본: 2000)
    - `TEMPERATURE`: LLM 온도 (기본: 0.3)
    - `MAX_FILE_SIZE_MB`: 최대 파일 크기 (기본: 100MB)
    - `MAX_PAGES`: 최대 페이지 수 (기본: 500)
    - `MAX_RETRIES`: 최대 재시도 횟수 (기본: 3)

#### 개발 인프라

- **프로젝트 설정**
  - `pyproject.toml` 기반 패키지 구성
  - hatchling 빌드 시스템
  - 개발 의존성 분리 (`[dev]` 옵션)

- **코드 품질 도구**
  - ruff 린터 및 포매터 설정
  - mypy 타입 검사 설정 (strict 모드)
  - 린팅 규칙: pycodestyle, Pyflakes, isort, flake8-bugbear 등

- **테스트 인프라**
  - pytest 기반 테스트 프레임워크
  - pytest-qt: PyQt6 테스트 지원
  - pytest-asyncio: 비동기 테스트 지원
  - pytest-cov: 커버리지 리포트

### Technical Details

#### 모듈 구조

```
lang_translator/
├── config/settings.py      # pydantic-settings 기반 설정
├── core/
│   ├── chunker.py          # 텍스트 청킹 (문단 인식)
│   └── translator.py       # 번역 파이프라인 (4단계)
├── llm/ollama_client.py    # Ollama API 클라이언트
├── pdf/
│   ├── extractor.py        # PDF 텍스트 추출
│   └── generator.py        # PDF 생성
└── ui/
    ├── main_window.py      # 메인 윈도우
    ├── preview_widget.py   # 미리보기 위젯
    └── progress_widget.py  # 진행률 위젯
```

#### 번역 파이프라인

1. **EXTRACTING**: PDF에서 텍스트 추출
2. **CHUNKING**: 문단 단위 분할
3. **TRANSLATING**: 청크별 LLM 번역
4. **MERGING**: 페이지 구조 재조립

#### 의존성

- PyMuPDF (fitz) >= 1.26.7
- PyQt6 >= 6.10.2
- llama-cpp-python >= 0.3.0
- pydantic >= 2.9.0
- pydantic-settings >= 2.5.0

### Known Limitations

- 영어 -> 한국어 단방향 번역만 지원
- 스캔 이미지 PDF 미지원 (OCR 필요)
- 외부 API 사용 불가 (로컬 Ollama 전용)
- 복잡한 레이아웃(표, 수식)의 서식 보존 제한적

### SPEC Reference

- **SPEC ID**: SPEC-TRANSLATE-001
- **제목**: PDF 번역 데스크톱 애플리케이션
- **상세**: [.moai/specs/SPEC-TRANSLATE-001/spec.md](.moai/specs/SPEC-TRANSLATE-001/spec.md)

[Unreleased]: https://github.com/username/lang-translator/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/username/lang-translator/releases/tag/v0.1.0
