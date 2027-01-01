# vllm-setting · 코드와 운영 흐름

[README](../README.md) · [SVG](./code-atlas.svg) · [Git `85a61569e1`](https://github.com/33modeling/vllm-setting/tree/85a61569e1c1151ab8791da4ae9426a082e0cfaa)

대상 파일 44개 중 43개를 선택했습니다. 실행 기록은 수집하지 않습니다. 경로와 줄 번호를 누르면 분석한 버전으로 이동합니다.

![vllm-setting · 소스에서 확인한 구조](./code-atlas.svg)

## 01 · 데이터가 드나드는 지점

각 단계에서 찾은 독립적인 코드 위치입니다. 같은 데이터가 모든 지점을 통과하는지는 호출부에서 확인하세요.

- **입력** · `addEventListener` [`control/web/app.js:13`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L13) · `form` [`control/web/index.html:12`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/index.html#L12)
- **처리** · `JSON.stringify` [`control/web/app.js:38`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L38) · `validate` [`control/llmctl/app.py:120`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L120)
- **저장** · `localStorage` [`control/web/app.js:22`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L22) · `write_text` [`control/llmctl/settings.py:96`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/settings.py#L96)
- **출력** · `textContent` [`control/web/app.js:14`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L14) · `JSONResponse` [`control/llmctl/app.py:13`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L13)

## 02 · 주요 호출 순서

[`control/web/app.js:524`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L524) · `start` · 함수 호출식

1. [`api:525`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L525)
2. [`showLogin:525`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L525)
3. [`refresh:527`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L527)
4. [`clearInterval:528`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L528)
5. [`setInterval:529`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L529)

소스에 나타난 순서입니다. 분기, 중첩 호출, 비동기 처리에 따라 실행 순서는 달라집니다.

## 03 · 변경 영향

파일을 바꾸기 전에 직접 참조하는 코드와 역방향으로 연결된 테스트를 확인하세요. 합계에는 간접 참조도 들어갑니다.

- **[`control/llmctl/settings.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/settings.py)** · 영향 후보 8 · [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py), [`control/llmctl/cli.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/cli.py), [`control/llmctl/envs.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/envs.py), [`control/llmctl/instances.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/instances.py) …
  - 관련 테스트 · [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
- **[`control/llmctl/__init__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__init__.py)** · 영향 후보 3 · [`control/tests/test_envs.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_envs.py), [`control/tests/test_llama_target.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_llama_target.py), [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
  - 관련 테스트 · [`control/tests/test_envs.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_envs.py), [`control/tests/test_llama_target.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_llama_target.py), [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
- **[`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py)** · 영향 후보 2 · [`control/llmctl/__main__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__main__.py), [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
  - 관련 테스트 · [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
- **[`control/llmctl/probe.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/probe.py)** · 영향 후보 4 · [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py), [`control/llmctl/manager.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/manager.py)
  - 관련 테스트 · [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)
- **[`control/llmctl/instances.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/instances.py)** · 영향 후보 4 · [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py), [`control/llmctl/manager.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/manager.py)
  - 관련 테스트 · [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py)

## 04 · 구성 요소와 경계

[구조도](./code-structure.svg)에서 모듈과 선언 위치를 확인할 수 있습니다.

- **화면** · `document.querySelector` [`control/web/app.js:493`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L493) · `body` [`control/web/index.html:10`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/index.html#L10)
- **서버** · `FastAPI` [`control/llmctl/app.py:12`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L12)
- **통신** · `fetch` [`control/web/app.js:35`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L35) · `httpx.get` [`control/llmctl/cli.py:28`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/cli.py#L28)
- **데이터 저장** · `localStorage` [`control/web/app.js:22`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L22)

- [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py) → 가져옴 [`control/llmctl/envs.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/envs.py) · 가져옴 [`control/llmctl/instances.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/instances.py) · 가져옴 [`control/llmctl/manager.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/manager.py)
- [`control/llmctl/__main__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__main__.py) → 가져옴 [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py)
- [`control/llmctl/cli.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/cli.py) → 가져옴 [`control/llmctl/settings.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/settings.py)
- [`model_list:205`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L205) → 호출식 [`base_info:188`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L188) · 호출식 [`model_key:22`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L22) · 호출식 [`classify:195`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L195)

## 05 · 다른 저장소와의 연결

검사한 코드·설정과 README에서 표시할 직접 참조를 찾지 못했습니다.

## 06 · 저장 구조와 관계

분석 범위에서 CREATE TABLE 선언을 찾지 못했습니다. 외부 DB나 ORM이 있을 수 있습니다.

- **데이터 저장** · `localStorage` [`control/web/app.js:22`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L22)
- **저장** · `localStorage` [`control/web/app.js:22`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L22) · `write_text` [`control/llmctl/settings.py:96`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/settings.py#L96)

## 07 · 빌드와 배포

파일별 선언 순서입니다. 배포 성공 여부는 원격 실행 기록으로 확인하세요.

- [`control/pyproject.toml`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/pyproject.toml) · [`pyproject.toml:1`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/pyproject.toml#L1)

## 08 · 문서 갱신

소유자 PC의 갱신기가 기본 브랜치의 새 커밋을 확인하고 입력이 달라졌을 때 이 문서와 그림을 다시 만듭니다. 관리 영역을 직접 고치거나 브랜치가 바뀌면 자동 반영을 중단합니다.

## 09 · 테스트 근거

테스트 파일 후보 7개 · 테스트에서 직접 참조한 파일 2개. 이 수치는 실행 통과율이나 코드 커버리지를 나타내지 않습니다.

루트 또는 coverage 폴더에 사용할 수 있는 coverage-summary.json이 없어 줄 커버리지는 미확인입니다.

[`control/tests/fake-target.sh`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/fake-target.sh), [`control/tests/fake_engine.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/fake_engine.py), [`control/tests/test_e2e.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_e2e.py), [`control/tests/test_envs.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_envs.py), [`control/tests/test_llama_target.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_llama_target.py), [`control/tests/test_offline.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py), [`tests/recommend-settings-test.sh`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/tests/recommend-settings-test.sh)

- [`control/tests/test_envs.py:5`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_envs.py#L5) → [`control/llmctl/__init__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__init__.py)
- [`control/tests/test_offline.py:7`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py#L7) → [`control/llmctl/__init__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__init__.py)
- [`control/tests/test_offline.py:8`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_offline.py#L8) → [`control/llmctl/app.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py)
- [`control/tests/test_llama_target.py:10`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/tests/test_llama_target.py#L10) → [`control/llmctl/__init__.py`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/__init__.py)

## 10 · 유지보수 점검

순환 참조 그룹 0개 · 1 KiB 이상 동일 파일 그룹 0개. 정적 참조와 Git 파일 내용을 기준으로 확인했습니다.

Python과 JS·TS의 이름 있는 함수 169개 중 80줄 초과 1개, 분기 지표 15 초과 7개입니다. 지표는 1에 조건식, 반복, 예외 분기와 논리식 등을 더한 검토용 수치입니다.

- 길이 · [`create:31`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/app.py#L31) (346) · [`main:17`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/cli.py#L17) (61) · [`refresh:172`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/manager.py#L172) (59)
- 분기 지표 · [`refresh:172`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/manager.py#L172) (28) · [`instCard:145`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/web/app.js#L145) (26) · [`main:17`](https://github.com/33modeling/vllm-setting/blob/85a61569e1c1151ab8791da4ae9426a082e0cfaa/control/llmctl/cli.py#L17) (24)
