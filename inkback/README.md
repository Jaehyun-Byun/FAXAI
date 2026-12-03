<!-- (2026-11-29) @Jaehyun-Byun inkback 답장 생성 엔진의 소개와 설치, 실행 방법을 정리한 문서입니다. -->

# inkback

자녀의 손편지 팩스를 받아, **그 나이의 부모가 쓴 답장 팩스**를 돌려주는 답장 생성 엔진입니다.

```
fax_in.png  →  [1 편지 읽기 → 2 Persona → 3 기억 검색 → 4 Prompt → 5 생성 → 6 검증 → 7 렌더]  →  fax_out.tiff
```

## 폴더

| 경로 | 내용 |
|---|---|
| `pipeline.py` | 7단계를 순서대로 실행하는 진입점 |
| `config.py` | 경로와 모델 설정 (값은 `.env`로 덮어쓰기) |
| `steps/` | 단계 하나 = 파일 하나 (`read_letter.py` ~ `render.py`) |
| `prompts/` | 지시문 파일 (`reply_v1.txt`, `verify_v1.txt` ...) |
| `data/` | 기억 카드, 말투 프로필 (가상 데이터) |
| `samples/` | 시험용 편지 이미지 |
| `out/` | 단계별 결과 파일 (Git 제외) |
| `scripts/check_setup.py` | 0단계 준비 점검 |
| `tests/` | 단계별 테스트 |

## 처음 설치 (FAXAI 루트에서)

```powershell
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r inkback\requirements.txt
```

## API 키

1. [Anthropic Console](https://platform.claude.com)에서 API 키를 발급한다.
2. `inkback\.env`를 열어 `ANTHROPIC_API_KEY=` 뒤에 붙여 넣는다. (`.env`는 Git에 올라가지 않는다.)

## 점검과 실행 (inkback 폴더에서)

```powershell
..\.venv\Scripts\python.exe scripts\check_setup.py   # 준비 점검, 모두 [통과]면 0단계 완료
..\.venv\Scripts\python.exe -m pytest tests -q        # 테스트
..\.venv\Scripts\python.exe pipeline.py               # 전체 실행 (아직 만든 단계까지만)
```

## 단계별 테스트 화면 (inkback studio)

```powershell
..\.venv\Scripts\python.exe -m streamlit run studio.py
```

브라우저에서 <http://localhost:8501>이 열린다.

1. 왼쪽에서 편지 사진(jpg, png)을 올리고 **새 실행 만들기**를 누른다. `out/runs/<날짜-시각>/`에 실행 폴더가 생긴다.
2. 단계마다 **이 단계 실행**으로 하나씩 돌리거나, **1단계부터 끝까지 실행**을 누른다.
3. 결과 파일(JSON, 텍스트)은 화면에서 바로 고쳐 **저장**할 수 있다. 고친 결과로 다음 단계를 다시 돌려 본다.
4. 아직 만들지 않은 단계는 **예시로 채우기**로 가짜 결과를 넣고 다음 단계를 시험한다.

시험용 편지: `samples/letter_sample.jpg`

### 1단계 시험: 직접 넣은 편지로 답장 받기

1. `samples/letter_sample.jpg`로 새 실행을 만든다.
2. **1. 자녀 편지 읽기**: **예시로 채우기**를 누르고, `text`를 시험할 편지로 고쳐 저장한다.
3. **2. Persona 판정**: **이 단계 실행**
4. **3. 기억 검색**: **예시로 채우기** (개발 2단계에서 진짜 검색으로 바뀐다)
5. **4. Prompt 조립**: **이 단계 실행**을 누르면 `prompt.txt`가 생긴다. 화면에서 고쳐 저장해도 된다.
6. **5. 답장 생성**: **이 단계 실행**을 누르면 `draft.json`에 답장이 생긴다. 20초 안팎 걸린다.

답장을 바꾸는 곳 (코드보다 이쪽을 먼저 고친다)

| 바꿀 것 | 위치 |
|---|---|
| 지시문 | `prompts/reply_v1.txt`. 새 버전은 `reply_v2.txt`로 만들고 `.env`에 `INKBACK_PROMPT=reply_v2.txt` |
| 부모 정보, 말투 예시 | `data/parent.json`의 `voice`(호칭, 어미, 말버릇, 예시 문장), `life`(나이별 사는 곳, 하던 일) |
| 생각 깊이 | `.env`의 `INKBACK_GENERATE_EFFORT` (low ~ max, 기본 high). 지금 모델은 temperature를 받지 않는다 |

## 단계 규칙

모든 단계 파일(`steps/*.py`)은 같은 모양이다.

- `INPUT`, `OUTPUT`: 실행 폴더 안에서 읽을 파일과 만들 파일 이름. 앞 단계의 `OUTPUT`이 다음 단계의 `INPUT`이다.
- `run(run_dir)`: `INPUT`을 읽어 `OUTPUT`을 만들고 그 경로를 돌려준다.
- `EXAMPLE`: 화면의 **예시로 채우기**에 쓰는 결과 예시.

## 개발 순서

| 단계 | 만드는 것 | 완료 기준 |
|---|---|---|
| 0 준비 | 설치, API 키, 폴더 | `check_setup.py` 전부 통과 |
| 1 프롬프트만으로 답장 | steps 2, 4, 5 | 직접 입력한 편지에 부모 말투 답장이 나온다 |
| 2 기억 검색 | step 3 | 편지 주제가 바뀌면 뽑히는 카드도 바뀐다 |
| 3 근거 검증 | step 6 | 일부러 넣은 지어낸 문장이 걸러진다 |
| 4 편지 읽기 | step 1 | 손편지 사진이 텍스트로 바뀐다 |
| 5 손글씨 렌더 | step 7 | `letter.png`, `fax_out.tiff`가 생긴다 |
| 6 서버, 팩스 연결 | `services/api`의 `letter.py`와 연결 | 팩스를 넣으면 답장 팩스가 나온다 |
| 7 평가와 다듬기 | 평가셋 편지 20통 | 팀원 블라인드 평가에서 말투가 자연스럽다 |
