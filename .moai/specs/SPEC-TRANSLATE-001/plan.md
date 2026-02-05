# SPEC-TRANSLATE-001: 구현 계획

## 메타데이터

| 항목 | 값 |
|------|-----|
| SPEC ID | SPEC-TRANSLATE-001 |
| 문서 유형 | Implementation Plan |
| 생성일 | 2026-02-05 |
| 관련 SPEC | [spec.md](spec.md) |

---

## 1. 기술 스택 상세

### 1.1 핵심 의존성

```toml
[project]
name = "lang-translator"
version = "0.1.0"
requires-python = ">=3.11,<3.14"

[project.dependencies]
PyMuPDF = ">=1.26.7"
PyQt6 = ">=6.10.2"
ollama = ">=0.6.1"
pydantic = ">=2.9.0"
pydantic-settings = ">=2.5.0"

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-qt>=4.3.0",
    "pytest-asyncio>=0.24.0",
    "ruff>=0.8.0",
    "mypy>=1.13.0",
]
```

### 1.2 외부 도구

| 도구 | 버전 | 용도 |
|------|------|------|
| Ollama | latest | 로컬 LLM 서버 |
| Qwen2.5-7B-Instruct-Q4_K_M | latest | 번역 모델 (4비트 양자화, CPU 최적화) |
| uv | latest | 패키지 관리 및 가상환경 |

---

## 2. 개발 마일스톤

### Phase 1: 기반 구조 (Primary Goal)

**목표**: 프로젝트 구조 및 핵심 인프라 구축

**작업 항목**:
- [ ] 프로젝트 디렉토리 구조 생성
- [ ] pyproject.toml 설정
- [ ] Ollama 클라이언트 래퍼 구현
- [ ] 설정 관리 모듈 (pydantic-settings)
- [ ] 기본 로깅 설정

**산출물**:
```
lang_translator/
├── __init__.py
├── __main__.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── llm/
│   ├── __init__.py
│   └── ollama_client.py
└── tests/
    └── test_ollama_client.py
```

**완료 기준**: Ollama 연결 테스트 통과

---

### Phase 2: PDF 처리 (Primary Goal)

**목표**: PDF 텍스트 추출 및 생성 기능 구현

**작업 항목**:
- [ ] PDF 텍스트 추출기 (PyMuPDF)
- [ ] 페이지별 텍스트 구조화
- [ ] PDF 생성기 (한글 폰트 지원)
- [ ] 단위 테스트 작성

**산출물**:
```
lang_translator/
├── pdf/
│   ├── __init__.py
│   ├── extractor.py
│   └── generator.py
└── tests/
    ├── test_extractor.py
    └── test_generator.py
```

**완료 기준**: PDF 로드/저장 테스트 통과

---

### Phase 3: 번역 엔진 (Primary Goal)

**목표**: 청크 기반 번역 파이프라인 구현

**작업 항목**:
- [ ] 텍스트 청킹 로직 (문단 단위, 최대 2000자)
- [ ] 번역 프롬프트 템플릿
- [ ] 비동기 번역 처리
- [ ] 번역 결과 병합 로직
- [ ] 진행 상태 콜백

**산출물**:
```
lang_translator/
├── core/
│   ├── __init__.py
│   ├── chunker.py
│   └── translator.py
└── tests/
    ├── test_chunker.py
    └── test_translator.py
```

**완료 기준**: 단일 페이지 번역 테스트 통과

---

### Phase 4: 데스크톱 UI (Secondary Goal)

**목표**: PyQt6 기반 사용자 인터페이스 구현

**작업 항목**:
- [ ] 메인 윈도우 레이아웃
- [ ] 파일 선택 다이얼로그
- [ ] 원본/번역 미리보기 패널
- [ ] 진행률 바 및 상태 표시
- [ ] 비동기 작업 스레드 (QThread)

**산출물**:
```
lang_translator/
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── preview_widget.py
│   └── progress_widget.py
└── tests/
    └── test_ui.py
```

**완료 기준**: UI에서 PDF 로드 및 표시 가능

---

### Phase 5: 통합 및 최적화 (Final Goal)

**목표**: 전체 워크플로우 통합 및 성능 최적화

**작업 항목**:
- [ ] 전체 번역 워크플로우 연결
- [ ] 취소 기능 구현
- [ ] 오류 처리 및 사용자 메시지
- [ ] 성능 프로파일링 및 최적화
- [ ] 문서화 (README, 사용 가이드)

**완료 기준**: E2E 테스트 통과, 전체 PDF 번역 성공

---

## 3. 기술적 접근 방식

### 3.1 Ollama 통합

```python
# llm/ollama_client.py 설계
class OllamaClient:
    def __init__(self, model: str = "qwen2.5:7b-instruct-q4_K_M"):
        self.client = ollama.Client()
        self.model = model

    async def translate(self, text: str) -> str:
        """영어 텍스트를 한국어로 번역"""
        prompt = self._build_translation_prompt(text)
        response = await self.client.generate(
            model=self.model,
            prompt=prompt,
            options={"temperature": 0.3}
        )
        return response["response"]
```

### 3.2 청킹 전략

- **단위**: 문단 (빈 줄 기준 분리)
- **최대 크기**: 2000자 (LLM 컨텍스트 최적화)
- **오버랩**: 문맥 유지를 위해 이전 청크 마지막 문장 포함

### 3.3 비동기 UI 처리

```python
# ui/main_window.py 설계
class TranslationWorker(QThread):
    progress = Signal(int, int)  # current, total
    finished = Signal(str)       # result
    error = Signal(str)          # error message

    def run(self):
        # 번역 작업 실행 (메인 스레드 블로킹 방지)
        ...
```

---

## 4. 리스크 분석

### 4.1 기술적 리스크

| 리스크 | 심각도 | 확률 | 대응 방안 |
|--------|--------|------|-----------|
| CPU 번역 속도 저하 | Medium | High | 배치 크기 조정, 청크 크기 최적화 |
| 특수 PDF 형식 미지원 | Medium | Medium | 지원 형식 명시, 오류 메시지 개선 |
| Ollama 연결 실패 | High | Low | 연결 상태 체크, 재시도 로직 |
| 메모리 부족 | High | Low | 대용량 PDF 페이지 단위 처리 |

### 4.2 완화 전략

1. **성능 최적화**:
   - 청크 크기 동적 조정
   - 번역 결과 캐싱
   - 백그라운드 모델 프리로드

2. **안정성 확보**:
   - 연결 헬스 체크
   - 자동 재시도 (최대 3회)
   - 부분 결과 저장

---

## 5. 디렉토리 구조 (최종)

```
lang_translator/
├── __init__.py
├── __main__.py
├── config/
│   ├── __init__.py
│   └── settings.py
├── core/
│   ├── __init__.py
│   ├── chunker.py
│   └── translator.py
├── llm/
│   ├── __init__.py
│   └── ollama_client.py
├── pdf/
│   ├── __init__.py
│   ├── extractor.py
│   └── generator.py
├── ui/
│   ├── __init__.py
│   ├── main_window.py
│   ├── preview_widget.py
│   └── progress_widget.py
└── resources/
    └── fonts/
        └── NanumGothic.ttf
tests/
├── __init__.py
├── conftest.py
├── test_chunker.py
├── test_extractor.py
├── test_generator.py
├── test_ollama_client.py
├── test_translator.py
└── test_ui.py
pyproject.toml
README.md
```

---

## 6. 다음 단계

1. `/moai:2-run SPEC-TRANSLATE-001` 실행하여 구현 시작
2. Phase 1부터 순차적 개발
3. 각 Phase 완료 시 테스트 커버리지 85% 이상 유지

---

## 관련 문서
- [SPEC 명세](spec.md)
- [수락 기준](acceptance.md)
