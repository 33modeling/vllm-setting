> **작업 순서** · 이 문서와 [프로젝트 안내](./README.md)를 먼저 읽는다. 수정할 파일까지 경로를 따라 하위 지침을 확인하고, 기존 변경 사항과 이번 작업의 검증 범위를 구분한다.

<!-- repo-navigation:begin -->
# 에이전트 작업 가이드 · vllm-setting

로컬 GPU에서 Qwen 계열 LLM을 OpenAI 호환 API로 서빙하고, Codex CLI·Claude Code 같은 코딩 에이전트를 연결하기 위한 셸 스크립트 + 환경 프로필 모음입니다.

- 작업 전 읽을 문서 · `README.md`, `docs/ARCHITECTURE.md`, `docs/CODE.md`, `docs/USAGE.md`.

## 변경 지점 찾기

- 환경·빌드 설정 · `control/uv.lock`, `control/pyproject.toml`. 버전과 작업 디렉터리를 확인하고 기존 잠금 파일을 유지한다.
- 진입 후보 — `control/web/app.js` · `loadEnvs`, `start`, `loadModels`, `api` · `localStorage`, `fetch`, `setInterval`
- 진입 후보 — `control/llmctl/app.py` · `create`, `main`, `parse_yaml`, `check` · `json.dump`, `yaml.safe_load`, `@app`
- 명령 진입 — `control/llmctl/cli.py` · `main`, `measurement`
- `control/llmctl/models.py` · `_ggufs`, `hf_hub`, `_size`, `read_config` · `read_text`
- 설정·등록 — `control/llmctl/settings.py` · `load`, `Config`, `instances_dir`, `logs_dir` · `yaml.safe_load`, `write_text`, `read_text`
- `targets/vllm-serve.sh`
- 핵심 로직 — `envs/install-engine.sh`
- `targets/sglang-serve.sh`

## 함께 추적할 참조

- `control/llmctl/app.py`에서 참조하는 경로 · `control/llmctl/manager.py`.
- 이름이나 형식을 바꾸기 전에 참조 측의 기본값과 경로 해석을 확인한다. 직접 적힌 참조만으로 동적 로딩이나 모든 호출 관계가 드러나지는 않는다.
- 작성 당시 변경 이력에서 함께 살펴볼 파일 · `control/llmctl/app.py`, `control/llmctl/settings.py`, `control/tests/test_offline.py`. 작업 시점에는 `git log -5 --oneline -- .`에서 범위를 다시 확인한다.

## 작업 순서와 회귀 기준

- `control/web/app.js` · `setMode` 정의 부근의 `toYaml`, `formData`, `api`, `setFormFrom` 호출을 대조한다. 입력 가공과 결과 반영 중 어느 단계에서 값이 달라지는지 나눠 본다.
- `control/llmctl/app.py`의 `main` 본문에서 `create` 호출을 확인한다. 반환 형식이나 예외 처리를 바꾸면 이 호출부의 분기도 검토한다.
- `control/llmctl/cli.py`의 `main` 본문에서 `measurement` 호출을 확인한다. 반환 형식이나 예외 처리를 바꾸면 이 호출부의 분기도 검토한다.
- `control/web/app.js` · `close`, `submit`, `click`, `input`, `change` 이벤트 등록 지점을 찾는다. 동일 동작에서 핸들러가 두 번 불리거나 화면 전환 후 남는지 확인한다.
- 먼저 작은 예시 입력과 기대 결과를 정한다. 정상 입력과 누락된 설정을 각각 검증하고 실패한 단계에서 이미 바뀐 파일이나 상태를 확인한다. 같은 입력을 다시 처리했을 때 중복되는 변경을 찾는다.
- 기존 실행 환경에 설치·동기화하지 말고 격리된 경로에서 차이를 검토한다. 저장소에서 정한 형식 검사와 변경 모듈의 회귀 검사를 구분한다.
- `control/web/app.js` · 빈 저장소와 이전 버전 데이터로 각각 시작한다. 읽기 실패가 정상 데이터 덮어쓰기로 이어지지 않는지 확인한다.
- `control/web/app.js` · 중지와 재진입에서 예약된 콜백이 누적되지 않는지 확인한다. 탭 복귀 직후의 시간 차도 검사한다.
- `control/web/app.js` · 느린 응답, 실패 응답, 이전 요청이 나중에 도착한 경우를 대역으로 확인한다. 외부 연결 없이 재현 가능하게 한다.

## 검증과 인계

- `control/tests/test_e2e.py` 검토할 사례 · `test_lifecycle_gateway_and_cleanup`, `test_failures_are_shown`.
- `control/tests/test_envs.py` 검토할 사례 · `test_listing_finds_engine_and_bins`.
- `control/tests/test_llama_target.py` 검토할 사례 · `test_inkling_example_loads_stopped`.
- 빠른 구문 검사 · `python3 -m py_compile control/llmctl/app.py`, `python3 -m py_compile control/llmctl/cli.py`. 파싱 성공만으로 동작을 판정하지 않는다.
- 검사 후보 · `health-check.sh`.
- 검사 후보 · `benchmark-smoke.sh` — `run_case`, `print_gpu`.
- 검사 후보 · `control/tests/fake_engine.py` — `_json`, `crasher`.
- 검사 후보 · `tests/recommend-settings-test.sh` — `fail`, `assert_jq`.
- 작업 전후 `git status --short`로 기존 변경을 구분한다. `git diff --cached --check`와 `git diff --cached --stat`으로 커밋 범위를 확인한다. 실행한 검사와 미실행 사유를 구분하고 인증값과 개인 자료는 제외한다.
<!-- repo-navigation:end -->
