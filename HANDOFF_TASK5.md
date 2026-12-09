# 과제 5 — AI 세션 인수인계 (ChatGPT)

## 작업 종료 및 소스
- 사용자 요청에 따라 추가 구현·검증을 중단. 다음 AI가 아래 미완료 검증을 이어서 수행한다.
- 저장소: https://github.com/Gstn0321/SKT_IMAGE_TOOL
- 기준 커밋(과제 3): `2f1e42c92966dd78569586df2b06739376c474e1`
- 작업 브랜치: `assignment5-chatgpt-undo-redo`
- 실제 구현 및 고정 검사 검증 커밋: `f0ccad6b2fa13eb6c3169dc36c806e284c10828e`
- 이 인수인계 커밋은 문서·실측 검사 원본·미적용 검증 패치만 보존한다. index.html과 검증된 테스트 소스는 변경하지 않는다.
- main 및 기존 assignment5-ai-handoff 브랜치는 수정하지 않았다.

## 실제 작업 기록 (KST, UTC+09:00)
| 항목 | 실측 |
|---|---|
| 시작 시각 | 2026-12-09 16:19:05 (최초 측정 시각; 프롬프트 접수 후 첫 도구 측정까지의 정확한 시간은 미계측) |
| 추가 작업 중단 확인 시각 | 2026-12-09 16:27:40 |
| 측정 구간 소요 시간 | 8분 35초 |
| 사용자 요청 | 2회 (최초 과제 요청 1회, 인수인계·중단 요청 1회) |
| 고정 검사 전체 실행 | 1회 |
| 오류 횟수 | 0회 (전체 고정 검사 중 하나 이상 FAIL인 회차의 수) |
| 통과 | 10/10 PASS |

시간·요청 상한(60분/10회) 이내이며, 사용자 요청으로 중단했다. 중단 이후에는 인수인계 기록 보존만 수행한다. 로컬 Chromium 바이너리 없음, 설치 HTTP 403, CLI git push 인증 불가가 발생했으나, GitHub 커넥터로 커밋 저장 및 GitHub Actions Chromium 실행에 성공했다. 환경 문제는 고정 검사 FAIL 회차가 아니다.

## 완료한 구현
- `index.html`: 기존 미리보기 영역에 Undo/Redo 버튼(이력 없을 때 disabled) 추가.
- `undoStack` / `redoStack`: 문구(words), 크기(size), 색상(color), 가로 위치(x), 비율·출력 해상도(frame)를 변경 전/후 값으로 기록.
- 다단계 Undo/Redo, 새 편집 시 Redo 이력 제거. 글자 크기·가로 위치 범위 슬라이더의 한 번의 드래그를 한 편집으로 처리.
- 기존 `render()`, `syncPosition()`, `syncResolution()` 재사용. 비율·해상도 입력, 캔버스 크기, 미리보기 및 나머지 관련 표시를 동기화.
- 페이지 시작 및 템플릿 불러오기를 새 편집 세션으로 정의하여 이력 초기화. 이력 대상 외 편집은 Undo 대상이 아니며 새 편집 시 Redo는 제거.
- 기존 다운로드, 이미지 입력·검증, 템플릿 CRUD, JSON 백업 및 유효성 검증 코드는 삭제 또는 변경하지 않음(템플릿 로드에 이력 초기화만 추가).
- `tests/test-undo-redo.py`: 고정 검사 10개를 실제 Chromium에서 각각 독립 컨텍스트로 실행. 테스트 초기 템플릿 로드 시 history가 비어 있음을 확인. 값과 실제 캔버스 PNG 및 관련 컨트롤을 대조.
- `.github/workflows/task5-checks.yml`: 작업 브랜치에서 고정 검사 자동 실행 및 원본 JSON 아티팩트 보존.

## 실제 고정 검사 결과 (최초 전체 회차)
| ID | 입력·수행 동작 | 실제 결과 | 판정 |
|---|---|---|---|
| T05-F01 | A → B → Undo | A | PASS |
| T05-F02 | A → B → Undo → Redo | B | PASS |
| T05-F03 | 72px → 100px → Undo | 72px | PASS |
| T05-F04 | 흰색 → 빨간색 → Undo | 흰색 (#ffffff) | PASS |
| T05-F05 | 가로 50% → 20% → Undo | 50%, 숫자 입력 50, 목표 540px | PASS |
| T05-F06 | 1:1 → 9:16 → Undo | 1:1, 1080×1080 | PASS |
| T05-F07 | 1:1 → 4:5 → Undo → Redo | 4:5, 1080×1350 | PASS |
| T05-F08 | A → B → C → Undo 2회 | A | PASS |
| T05-F09 | A → B → Undo → C | C, Redo 비활성화 | PASS |
| T05-F10 | 새 편집 세션 | Undo·Redo 모두 비활성화 | PASS |

- 검증 환경: GitHub Actions Ubuntu, Chromium `159.0.8154.6`.
- 시작/종료: 2026-12-09 16:25:10.321456 ~ 16:25:14.916779 KST.
- Actions 실행: https://github.com/Gstn0321/SKT_IMAGE_TOOL/actions/runs/48251762167
- 원본 출력: `handoff/task5-results-run1.json` (Actions 로그의 JSON을 그대로 추출).
- 작업 커밋과 동일한 소스에서 10개 모두 PASS가 실제 로그로 확인됨. 미실행 검사를 PASS로 기록하지 않음.

## 미완료 사항 및 다음 AI 작업 순서
1. 위 브랜치 및 인수인계 커밋을 체크아웃하여 기존 구현을 그대로 이어받는다. main에 병합하지 말고 작업 브랜치를 사용한다.
2. 과제 3의 기존 회귀 검사 `tests/test-script.py` 26개를 기준 커밋과 현재 구현 커밋에서 동일한 환경에서 실행한다. 이전 로컬 실행 시 브라우저 시작 실패로 검사 자체가 실행되지 않았으므로 결과는 미실행(미검증)이다.
3. `handoff/task5-regression-workflow.patch`는 중단 직전 작성한 미적용·미실행 초안이다. 검토 후 `git apply handoff/task5-regression-workflow.patch`로 적용할 수 있다. 이 패치는 기존 테스트의 26개 판정과 고정 검사 10개 판정을 바꾸지 않고, GitHub Actions에서 기준 커밋과 현재 커밋의 기존 검사를 동일 Chromium으로 재실행한다. 테스트 스크립트의 하드코딩된 /usr/bin/chromium 경로는 브라우저 런타임 인자에서만 제거한다. 패치 적용 전에 실제 diff를 확인한다.
4. 회귀 결과에 문제가 없다면 추가 기능 변경은 불필요하다. FAIL이 발생하면 관련 없는 기능 및 기존 판정 기준을 변경하지 말고 원인을 수정한 후 고정 검사 10개 전체를 재실행한다.
5. 새 AI 세션의 시작·종료 시각, 요청 횟수, 고정 검사 전체 실패 회차 수를 별도로 실제 측정한다. 기존 회차 기록을 임의 변경하지 않는다.
6. 최종 보고서에 기존 10/10 결과, 새 회귀 결과(별도), 소스 커밋, 미완료 사항을 기록한다.

## 재검증 명령
```bash
python -m pip install playwright pillow
python -m playwright install chromium
python tests/test-undo-redo.py
# 시스템 Chromium이 정상 설치된 경우:
python tests/test-undo-redo.py --chromium /usr/bin/chromium
```

고정 검사와 회귀 검사는 구분하여 기록하고, 실행하지 않은 결과를 추정하지 않는다.
