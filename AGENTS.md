<!-- repo-navigation:begin -->
# vllm-setting 작업 지침

로컬 GPU에서 Qwen 계열 LLM을 OpenAI 호환 API로 서빙하고, Codex CLI·Claude Code 같은 코딩 에이전트를 연결하기 위한 셸 스크립트 + 환경 프로필 모음입니다.

먼저 `README.md`를 읽는다. 더 필요하면 `docs/CODE.md`(파일별 역할과 핵심 로직), `docs/ARCHITECTURE.md`(설계와 모듈 연결), `docs/USAGE.md`(실행, 검사, 배포 방법), `docs/code-atlas.md`(데이터 흐름과 바꿀 때 영향받는 곳)를 본다. 고칠 파일이 있는 폴더에 `AGENTS.md`가 따로 있으면 그 규칙을 먼저 따른다.

## 명령

저장소 맨 위 폴더에서 실행한다.

```bash
python3 -m py_compile control/llmctl/app.py
python3 -m py_compile control/llmctl/cli.py
```

## 고치는 곳

- `profiles/64k.env`: `.env.example`과 **값 집합이 동일** (주석과 `#CODEX_*` 예시만 없음)
- `systemd/vllm-qwen36.service.in`: `__WORKDIR__` 치환 템플릿, 유닛 1개
- `control/web/app.js`: 시작 파일
- `control/llmctl/app.py`: 시작 파일
- `control/llmctl/cli.py`: 명령 진입
- `control/llmctl/settings.py`: 설정·등록
- `envs/install-engine.sh`: 계산과 규칙
- `control/llmctl/models.py`: 주요 함수 `_ggufs`, `hf_hub`, `_size`
- `targets/vllm-serve.sh`
- `targets/sglang-serve.sh`
- `tests/`: 검사. 동작을 바꾸면 그 동작을 확인하는 검사도 함께 고친다.

## 일하는 규칙

- 질문에는 답만 한다. 고치라는 말이 있을 때 고치고, 시킨 범위만 바꾼다.
- 시작할 때 `git status --short`를 본다. 내가 바꾸지 않은 변경은 그대로 두고, 내 파일만 골라 커밋한다.
- 파일 이름, 명령, 숫자는 기억이 아니라 파일을 열어 확인하고 쓴다. 확인하지 못한 것은 확인하지 못했다고 적는다.
- 비밀번호, 토큰, 개인 자료는 커밋과 출력에 넣지 않는다. 커밋 문구와 파일에 AI 도구 이름이나 서명을 넣지 않는다.

## 끝내는 기준

1. 바꾼 뒤 `python3 -m py_compile control/llmctl/app.py`, `python3 -m py_compile control/llmctl/cli.py` 중 바꾼 부분에 해당하는 것을 실행했고 모두 통과했다. 실패하면 출력 그대로 보고하고 원인을 고친다.
2. 커밋하고 push한 뒤 `git ls-remote origin HEAD`가 내 커밋과 같은지 확인했다.
3. 보고에 바뀐 점, 실행한 명령과 결과, 하지 못한 확인을 적었다.
<!-- repo-navigation:end -->

<!-- guide-maintenance:begin -->
## 작업 지침을 갱신할 때

- 화면과 동작을 연결하는 지점을 확인한다. 대표 항목을 열고 원래 목록으로 돌아왔을 때 선택 상태와 뒤로 가기가 의도한 대로 동작하는지 검사한다. (`control/web/index.html`, `control/web/app.js`, `control/tests/test_e2e.py`)
- 원본이나 생성 경로가 바뀌면 이 문서의 해당 경로와 검증 방법을 갱신한다. 실행 명령은 작업 위치와 통과 기준을 함께 적고 배포 단계가 있으면 반영 대상까지 확인한다.
- 디자인 시안을 적용할 때는 해당 `DESIGN.md`를 참고하고 시안 이름, 적용 화면, 휴대폰과 태블릿에서 확인할 동작을 여기에 적는다.
- 새 저장소를 만들면 그 코드와 설정을 조사해 첫 커밋에 루트 `AGENTS.md`를 포함한다. 목적, 편집 원본과 생성물, 검증한 명령과 통과 기준, 해당하는 배포 절차를 적고 첫 푸시 후 원격 파일을 확인한다.
<!-- guide-maintenance:end -->

<!-- local-model:begin -->
## 로컬 모델에 맡겨 볼 일

새 PC에서 Muse Glimmer 30B나 Qwen4-35B-A3B 같은 로컬 모델로 작업할 때 이 목록에서 고른다. 두 모델은 글과 이미지를 읽고 글만 쓴다. 이 저장소에서 돌려 본 기록은 아직 없으니(2026-12-29) 한 번에 한 가지만 맡기고, 위 규칙과 검사로 결과를 확인한다.

- `control/llmctl/app.py`의 모델 이름별 요청 전달에서 없는 이름과 꺼진 모델 처리 점검
- `control/examples/new-model-vllm.yaml`을 바탕으로 새 모델 인스턴스 설정 초안 작성
- `recommend-settings.sh`의 여유 메모리 경계 값을 `tests/recommend-settings-test.sh`에 추가
- `targets/vllm-serve.sh`와 `docs/targets.md`의 환경 변수 이름과 기본값 대조
- `control/llmctl/models.py`의 모델 폴더 찾기에서 깨진 파일과 중복 처리 점검
- `control/web/app.js`의 시험 대화를 로컬 모델로 돌려 긴 답과 오류 표시 점검
- `install-codex-config.sh`와 `install-opencode-config.sh`가 기존 설정을 덮어쓰는지 확인
- 관리 화면 캡처에서 GPU 표와 로그 칸이 깨진 곳을 찾아 `control/web/style.css` 수정

로컬 모델만으로 안 되는 일:

- 실제 GPU에서 모델 켜기·끄기와 메모리 확인
- 엔진 설치와 모델 내려받기
<!-- local-model:end -->
