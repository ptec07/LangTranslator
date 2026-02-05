# SPEC-TRANSLATE-001: 수락 기준 (Acceptance Criteria)

## 메타데이터

| 항목 | 값 |
|------|-----|
| SPEC ID | SPEC-TRANSLATE-001 |
| 문서 유형 | Acceptance Criteria |
| 생성일 | 2026-02-05 |
| 관련 SPEC | [spec.md](spec.md) |

---

## 1. 기능별 수락 기준

### AC-001: PDF 파일 로드 (REQ-001)

**Given-When-Then 시나리오**:

```gherkin
Feature: PDF 파일 로드
  사용자가 PDF 파일을 선택하여 텍스트를 추출한다

  Scenario: 정상적인 PDF 파일 로드
    Given 텍스트 기반 PDF 파일이 존재한다
    When 사용자가 "파일 열기" 버튼을 클릭하고 PDF를 선택한다
    Then 시스템은 PDF에서 텍스트를 추출한다
    And 추출된 텍스트가 미리보기 패널에 표시된다
    And 페이지 수가 상태 바에 표시된다

  Scenario: 손상된 PDF 파일 처리
    Given 손상된 PDF 파일이 존재한다
    When 사용자가 해당 파일을 선택한다
    Then 시스템은 "PDF 파일을 읽을 수 없습니다" 오류 메시지를 표시한다
    And 애플리케이션은 정상 상태를 유지한다

  Scenario: 대용량 PDF 파일 제한
    Given 100MB를 초과하는 PDF 파일이 존재한다
    When 사용자가 해당 파일을 선택한다
    Then 시스템은 "파일 크기가 100MB를 초과합니다" 경고를 표시한다
    And 사용자에게 계속 진행 여부를 확인한다
```

**체크리스트**:
- [ ] PDF 텍스트 추출 성공률 95% 이상
- [ ] 페이지별 텍스트 구조 유지
- [ ] 파일 크기 제한 검증 동작
- [ ] 오류 시 사용자 친화적 메시지 표시

---

### AC-002: 번역 실행 (REQ-002)

**Given-When-Then 시나리오**:

```gherkin
Feature: 번역 실행
  사용자가 추출된 텍스트를 한국어로 번역한다

  Scenario: 정상적인 번역 실행
    Given PDF 파일이 로드되어 텍스트가 추출된 상태이다
    And Ollama 서버가 실행 중이다
    When 사용자가 "번역 시작" 버튼을 클릭한다
    Then 시스템은 청크 단위로 번역을 시작한다
    And 번역된 텍스트가 실시간으로 미리보기에 표시된다

  Scenario: Ollama 서버 미실행
    Given PDF 파일이 로드된 상태이다
    And Ollama 서버가 실행되지 않았다
    When 사용자가 "번역 시작" 버튼을 클릭한다
    Then 시스템은 "Ollama 서버에 연결할 수 없습니다" 오류를 표시한다
    And "Ollama 설치 가이드" 링크를 제공한다

  Scenario: 키보드 단축키로 번역 시작
    Given PDF 파일이 로드된 상태이다
    When 사용자가 Ctrl+T를 누른다
    Then 번역이 시작된다
```

**체크리스트**:
- [ ] 번역 버튼 클릭 시 번역 시작
- [ ] Ctrl+T 단축키 동작
- [ ] Ollama 연결 실패 시 명확한 오류 메시지
- [ ] 청크 단위 번역 결과 실시간 표시

---

### AC-003: 번역 진행 상태 표시 (REQ-003)

**Given-When-Then 시나리오**:

```gherkin
Feature: 번역 진행 상태 표시
  사용자가 번역 진행 상황을 실시간으로 확인한다

  Scenario: 진행률 표시
    Given 번역이 진행 중이다
    When 각 청크 번역이 완료된다
    Then 진행률 바가 업데이트된다
    And "페이지 3/50 (6%)" 형식으로 현재 진행 상황이 표시된다
    And 예상 남은 시간이 표시된다

  Scenario: UI 반응성 유지
    Given 번역이 진행 중이다
    When 사용자가 윈도우를 이동하거나 크기를 조절한다
    Then UI가 즉시 반응한다 (프리징 없음)
```

**체크리스트**:
- [ ] 진행률 바 실시간 업데이트
- [ ] 현재 페이지/전체 페이지 표시
- [ ] 예상 남은 시간 계산 및 표시
- [ ] 번역 중 UI 프리징 없음

---

### AC-004: 번역 결과 PDF 생성 (REQ-004)

**Given-When-Then 시나리오**:

```gherkin
Feature: 번역 결과 PDF 생성
  번역된 텍스트를 새 PDF 파일로 저장한다

  Scenario: PDF 저장
    Given 번역이 완료된 상태이다
    When 사용자가 "저장" 버튼을 클릭한다
    And 저장 위치와 파일명을 선택한다
    Then 번역된 텍스트가 포함된 PDF 파일이 생성된다
    And "저장 완료" 메시지가 표시된다

  Scenario: 한글 폰트 적용
    Given 번역이 완료된 상태이다
    When PDF를 저장한다
    Then 생성된 PDF에서 한글이 정상적으로 표시된다
    And 폰트가 PDF에 임베딩된다
```

**체크리스트**:
- [ ] PDF 저장 기능 동작
- [ ] 한글 폰트 정상 렌더링
- [ ] 저장 완료 알림 표시
- [ ] 저장된 PDF 열기 가능

---

### AC-005: 번역 취소 (REQ-005)

**Given-When-Then 시나리오**:

```gherkin
Feature: 번역 취소
  사용자가 진행 중인 번역을 취소한다

  Scenario: 취소 버튼으로 중단
    Given 번역이 진행 중이다
    When 사용자가 "취소" 버튼을 클릭한다
    Then 현재 청크 번역이 완료된 후 중단된다
    And 지금까지 번역된 결과가 유지된다
    And "번역이 취소되었습니다" 메시지가 표시된다

  Scenario: ESC 키로 취소
    Given 번역이 진행 중이다
    When 사용자가 ESC 키를 누른다
    Then 번역이 취소된다

  Scenario: 취소 후 재시작
    Given 번역이 취소된 상태이다
    When 사용자가 다시 "번역 시작" 버튼을 클릭한다
    Then 처음부터 다시 번역을 시작한다
```

**체크리스트**:
- [ ] 취소 버튼 동작
- [ ] ESC 키 단축키 동작
- [ ] 안전한 중단 (현재 청크 완료 후)
- [ ] 부분 결과 유지

---

## 2. 비기능 요구사항 검증

### 성능 테스트

| 테스트 | 기준 | 측정 방법 |
|--------|------|-----------|
| 번역 속도 | 페이지당 30초 이내 (CPU) | 10페이지 PDF로 측정 |
| 메모리 사용량 | 최대 8GB | Task Manager 모니터링 |
| UI 응답 시간 | 100ms 이내 | 버튼 클릭 후 반응 시간 |
| 시작 시간 | 5초 이내 | 앱 실행부터 UI 표시까지 |

### 호환성 테스트

| 환경 | 테스트 항목 |
|------|-------------|
| Windows 10 | 설치 및 실행 |
| Windows 11 | 설치 및 실행 |
| Python 3.11 | 의존성 설치 및 실행 |
| Python 3.12 | 의존성 설치 및 실행 |
| Python 3.13 | 의존성 설치 및 실행 |

---

## 3. 테스트 케이스 매핑

| ID | 요구사항 | 시나리오 | 우선순위 |
|----|----------|----------|----------|
| TC-001 | REQ-001 | 정상 PDF 로드 | High |
| TC-002 | REQ-001 | 손상된 PDF 처리 | Medium |
| TC-003 | REQ-002 | 정상 번역 실행 | High |
| TC-004 | REQ-002 | Ollama 미연결 처리 | High |
| TC-005 | REQ-003 | 진행률 표시 | Medium |
| TC-006 | REQ-004 | PDF 저장 | High |
| TC-007 | REQ-004 | 한글 폰트 렌더링 | High |
| TC-008 | REQ-005 | 번역 취소 | Medium |

---

## 4. Definition of Done

### 기능 완료 기준

- [ ] 모든 AC 시나리오 통과
- [ ] 단위 테스트 커버리지 85% 이상
- [ ] UI 테스트 (pytest-qt) 통과
- [ ] 린트 오류 없음 (ruff)
- [ ] 타입 체크 통과 (mypy)

### 문서화 완료 기준

- [ ] README.md 작성 (설치 가이드, 사용법)
- [ ] 코드 내 한국어 주석 작성
- [ ] API 문서 (docstring)

### 품질 게이트

- [ ] TRUST 5 프레임워크 검증 통과
  - Tested: 85%+ 커버리지
  - Readable: 명확한 네이밍
  - Unified: ruff 포맷팅 적용
  - Secured: 입력 검증 구현
  - Trackable: 커밋 메시지 규칙 준수

---

## 관련 문서
- [SPEC 명세](spec.md)
- [구현 계획](plan.md)
