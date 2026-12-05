<!-- (2026-11-29) @Jaehyun-Byun inkback 답장 생성 엔진의 지도입니다. 어디에 무엇이 있고, 어떻게 시험하고, 무엇을 고치면 답장이 바뀌는지 정리했습니다. -->

# inkback

자녀의 손편지 팩스를 받아, **그 나이의 부모가 쓴 답장 팩스**를 돌려주는 답장 생성 엔진입니다.

## 한눈에 보기

편지 한 통을 처리할 때마다 `out/runs/` 아래에 **실행 폴더**가 하나 생기고, 단계 7개가 그 폴더 안의 파일을 차례로 채웁니다.

```
Data_families(demo)/  Sample_input_letters/  prompting/          재료: 사람이 쓰고 고친다
      │
      ▼  simulate, studio, 서버가 실행 폴더를 만든다
out/runs/<날짜-시각_편지_가족_지시서>/
  request.json  family.json  letter_in.txt (또는 fax_in.*)          부르는 쪽이 넣는다
      │
      ▼  run_engine.py가 단계 1~7을 차례로 돌린다
  letter.json → persona.json → memories.json → prompt.txt → draft.json → reply.json → letter.png
  run.json                                       단계마다 결과, 걸린 시간, 토큰, 대역 여부 (자동 기록)
```

아직 없는 단계(7 손글씨)는 **대역**이 자리를 지켜서 편지는 늘 끝까지 간다. 대역은 그 단계 파일 안에 있고, 진짜 단계가 완성되면 대역만 지운다. 3 기억 검색은 진짜가 있지만, 기억 DB가 없는 컴퓨터(와 테스트)를 위해 대역을 남겨 두었다.

| 단계 | 대역이 하는 일 |
|---|---|
| 3 기억 검색 | (`.env`에 기억 DB 주소가 없을 때만) 답장 시점까지의 기억 카드를 최근 것부터 12장 넘긴다. 편지 내용은 보지 않는다 |
| 7 손글씨 렌더 | 편지 모양 글을 `reply.md`로 쓴다 (`letter.png` 대신) |

### 같은 나이 규칙: 답장 시점

자녀가 26살에 쓴 편지에는 **26살의 부모가 그 나이의 어느 날(답장 시점)에서** 답한다. 데모 가족(p02, p03)은 나이마다 그날이 정해져 있다 (`snapshots.json`). 이순영의 26살은 1997년 9월 9일, 지훈이를 낳고 엿새째다. 그날의 엄마는 두 달 뒤의 IMF도, 이듬해의 실직도 모른다.

| 어디서 | 무엇을 지키나 |
|---|---|
| 2 Persona 판정 | 자녀 나이 → 부모 나이, 연도, 답장 시점(`as_of`). 스냅샷이 없는 가족(p01)은 그해 전체 |
| 3 기억 검색 | 답장 시점 뒤의 카드는 찾지 않는다 |
| 4 Prompt 조립 (지시서 v2, v3, v4) | 그날의 모습, 그날 아는 사람, 그 나이의 말버릇, 1년 사이의 뉴스, 그때 흔하던 것과 아직 드문 것, 편지 속 그때 없던 말, 아직 만나지 않은 자녀의 다른 부모, (v4) 5년 사이에 또래가 쓰던 말 |
| 6 근거 검증 | 초안에서 근거 없는 사실, 앞날을 아는 말, 그때 없던 말, 아직 모르는 사람을 찾아 그 문장만 고친다 |
| 자동 점검 | 그때 없던 말, 아직 모르는 사람의 이름이 답장에 남았나 |

날짜로 가르는 일은 `answer_moment.py` 한곳에 있다 (그날 아는 것과 모르는 것).

## 폴더 지도

이름만 보고 무엇을 하는지 알 수 있게 지었다. 위에서부터 **넣는 재료 → 돌리는 도구 → 엔진 → 엔진의 부품** 순서다.

```
inkback/
│  ── 재료: 사람이 쓰고 고친다 ──────────────────────────────
├─ Data_families(demo)/    시험용 가족 (전처리를 거친 결과라고 가정한 가상 데이터)
│    p01_박선영/              profile.json 부모 정보, voice.json 말투, memories.json 기억 카드 (나이만 있는 처음 모양)
│    p02_김미정/, p03_이순영/  데모 페르소나. 위 셋에 더해 날짜가 붙은 카드, snapshots.json 나이마다 답장 시점,
│                             people.json 만난 날과 관계, hindsight.json 지금 돌아본 생각, raw/ 원문
├─ Data_families(real)/    진짜 가족. 모양은 Data_families(demo)와 같고 Git에 올라가지 않는다
├─ Data_era/               시대 사건(era_events.json), 시대 말(era_terms.json), 그 무렵 또래 말(era_speech.json, 출처 달림). 모든 가족이 같이 쓴다
├─ Sample_input_letters/   자녀가 보냈다고 치는 시험 편지 (s01_취업.txt ~ s10_늦은공부.txt)와 손글씨 사진 (s05_사진.jpg)
├─ prompting/              Claude에게 주는 지시문 모음 (안내: prompting/README.md)
│    reply_v4.txt             기본 답장 지시서. 부품(*_prompting.txt)을 이어 붙인다: 페르소나, 말투, 그 무렵 세상, 또래 말, 기억, 편지글로 쓰는 법, 위로하는 법, 규칙
│    letter_style_prompting.txt   편지글로 쓰는 법: 받은 반가움, 쓰는 자리, 장면으로 들려주기, 말하듯 쓰기 (v4에서 더함)
│    empathy_v4_prompting.txt     위로하는 법: 심리학과 상담학 근거로 쓴 공감과 위로를 친구 말투로 (v3의 empathy_prompting.txt를 고침)
│    letter_reading_prompting.txt, fact_check_prompting.txt   1단계 사진 읽기, 6단계 근거 검증의 규칙
│    reply_v3.txt, reply_v2.txt, reply_v1.txt   비교용 예전 지시서 (v3는 상담 말투의 위로, 400~600자)
│
│  ── 돌려 보는 도구: 사람이 쓴다 ───────────────────────────
├─ simulate.py             터미널에서 편지 한 통 넣고 답장을 편지 모양으로 읽기
├─ studio_app.py           브라우저 화면의 문 (streamlit run studio_app.py)
├─ studio_tabs/
│    tab1_write_letter.py      편지 쓰기 탭: 편지 쓰고 답장 받기
│    tab2_step_by_step.py      단계 보기 탭: 7단계를 하나씩 돌리고 결과 파일 고치기
│
│  ── 엔진 ─────────────────────────────────────────────────
├─ run_engine.py           엔진의 문. 실행 폴더 하나를 1~7단계로 끝까지 돌린다 (서버도 이걸 부른다)
├─ steps/                  단계 하나 = 파일 하나 (아직 없는 단계는 대역 포함)
│    step1_read_child_letter.py     자녀 편지를 글자로 옮긴다 (손글씨 사진은 Claude가 읽는다)
│    step2_decide_parent_age.py     몇 년도, 몇 살, 어느 날(답장 시점)의 부모가 답할지 정한다
│    step3_search_memories.py       답장 시점까지의 기억 카드 중 편지와 비슷한 것을 기억 DB에서 찾는다
│    step4_build_prompt.py          부모 정보, 그날의 모습, 말투, 그 무렵 세상, 기억, 편지로 지시문을 만든다
│    step5_write_reply.py           Claude가 부모 말투로 답장을 쓴다
│    step6_check_facts.py           근거 없는 사실, 앞날, 그때 없던 말, 모르는 사람이 든 문장만 고치거나 지운다
│    step7_render_handwriting.py    답장을 손글씨 편지지와 팩스 파일로 만든다
│
│  ── 엔진의 부품: 단계들이 같이 쓴다 ───────────────────────
├─ run_folder.py           실행 폴더 만들기, 파일 읽고 쓰기, 단계 실행 기록(run.json)
├─ data_shapes.py          오가는 파일의 모양 사전. 칸이 틀리면 어디가 왜 틀렸는지 알려 준다
├─ claude_api.py           Claude를 부르는 유일한 곳 (거절, 잘림, 토큰 기록, 가짜 모드)
├─ materials_loader.py     재료 폴더를 읽고, 시험 편지로 새 실행 폴더를 만든다
├─ answer_moment.py        답장 시점에 아는 것과 모르는 것 (그 무렵 뉴스, 흔하던 물건, 아직 없던 말, 아직 만나지 않은 사람)
├─ reply_checks.py         답장 자동 점검 (분량, 호칭, P.S. 질문, 금지어, 그 시절 말, 아는 사람, 검증 경고, 기억 카드 수)
├─ config.py               경로, 모델, 기본 설정 (.env로 덮어쓴다)
│
│  ── 기억 DB: 3단계가 찾는 곳 (MEMORY_DB.md) ───────────────
├─ memory_store.py         재료 파일을 DB에 넣고(sync), 답장 시점까지의 카드에서 찾는다(search). 명령줄 도구도 겸한다
├─ memory_store_schema.sql 기억 DB의 표 (가족, 원문, 스냅샷, 사람, 말투, 기억 카드, 임베딩, 시대 자료)
├─ docker-compose.yml      기억 DB(PostgreSQL + pgvector)를 Docker로 띄우는 설정
├─ MEMORY_DB.md            기억 DB 설계 문서: 왜 날짜가 필요한가, 표, 페르소나를 넣은 방법, 찾는 원리
│
│  ── 확인 ─────────────────────────────────────────────────
├─ tests/                  약속 테스트와 단계별 테스트 (test_step1_... ~ test_step7_...)
├─ scripts/check_setup.py  설치, 키, 재료 준비 점검
└─ out/runs/               엔진이 만든 실행 폴더. 편지 한 통 = 폴더 하나 (Git 제외)
```

## 처음 설치 (FAXAI 루트에서)

```powershell
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r inkback\requirements.txt
```

## API 키

1. [Anthropic Console](https://platform.claude.com)에서 API 키를 발급한다.
2. `inkback\.env`를 열어 `ANTHROPIC_API_KEY=` 뒤에 붙여 넣는다. (`.env`는 Git에 올라가지 않는다.)

## 기억 DB (3단계 기억 검색)

답장은 그 나이의 부모가 쓰고, 그 부모는 **답장 시점까지 일어난 일만** 안다. 3단계는 그 날짜까지의 기억 카드 중에서 편지와 비슷한 5장을 기억 DB(Docker 안의 PostgreSQL + pgvector)에서 찾는다. 설계와 원리는 [MEMORY_DB.md](MEMORY_DB.md).

처음 한 번 (Docker Desktop을 켜고, inkback 폴더에서):

```powershell
..\.venv\Scripts\python.exe memory_store.py up       # .env의 MEMORY_DB_PASSWORD로 DB를 켠다 (.env.example 참고)
..\.venv\Scripts\python.exe memory_store.py sync     # 재료 파일을 DB에 넣고 카드마다 임베딩 (처음엔 bge-m3 약 2.3GB 내려받기)
..\.venv\Scripts\python.exe memory_store.py status   # 가족별로 몇 개 들어갔나, 파일과 같은가
```

재료(`Data_families(...)/`, `Data_era/`)를 고치면 `sync`를 다시 한다 (바뀐 카드만 다시 임베딩). 들여다보기:

```powershell
..\.venv\Scripts\python.exe memory_store.py show p03 26                                    # 26살 답장 시점에 아는 것과 아직 모르는 것
..\.venv\Scripts\python.exe memory_store.py search p03 26 "회사에서 잘릴까 봐 무서워"        # 편지와 비슷한 카드 5장
```

`.env`에 `INKBACK_MEMORY_DB`가 없으면 3단계는 대역으로 돌고, 나머지는 그대로 된다.

## 점검 (inkback 폴더에서)

```powershell
..\.venv\Scripts\python.exe scripts\check_setup.py   # Python, 패키지, 재료, API 키, 기억 DB, Claude 연결. 모두 [통과]면 끝
```

## 시험하는 세 가지 방법

**가짜 모드**: Claude 대신 정해 둔 예시 답(실제로 받았던 답장 한 통)을 쓴다. API 키 없이, 돈 없이 흐름 전체를 시험할 때 쓴다. 키가 없으면 studio는 가짜 모드가 켜진 채로 열린다. 사진 편지는 사진을 실제로 읽지 않고 예시 글(`s05_사진`의 글)을 돌려준다.

### 1. 터미널로: simulate

```powershell
..\.venv\Scripts\python.exe simulate.py s01                 # 시험 편지 한 통 (진짜 Claude)
..\.venv\Scripts\python.exe simulate.py s01 --fake          # 가짜 모드 (무료)
..\.venv\Scripts\python.exe simulate.py s01 --dry           # 4단계 지시서까지만 만들고 보여 준다 (무료, 바로)
..\.venv\Scripts\python.exe simulate.py all --fake          # Sample_input_letters/ 전체
..\.venv\Scripts\python.exe simulate.py s05 --photo --read  # 손글씨 사진을 1단계에서 읽기만 (Claude 1번)
..\.venv\Scripts\python.exe simulate.py s05 --photo         # 손글씨 사진으로 끝까지 (Claude 2번)
..\.venv\Scripts\python.exe simulate.py "엄마 나 잠이 안 와" --family p01 --age 25   # 직접 쓴 편지
```

더 고르기: `--age` 자녀 나이, `--prompt v2` 위로하는 법이 없는 지시서로 비교 (`v1`은 첫 지시서), `--effort low` 생각 깊이. 편지마다 이렇게 나온다 (괄호는 실제 실행에서 채워지는 자리).

```
━━ s06_구조조정 → p03 이순영 (1997년 9월 9일, 26살, 기억 모드) 지훈이를 낳고 엿새째
지훈아, (답장 본문) ...

1997년, 스물여섯의 순영이가

P.S. (질문 한 문장)

점검  ○ 512자  ○ 호칭 시작  ○ P.S. 질문  ○ 금지어 없음  ○ 그 시절 말  ○ 아는 사람만  ○ 카드 3장
검증  고친 문장 1 (지움 1), 경고 0
  - "(초안의 문장)" → (지움)  [근거 없음: 기억 카드에 없는 장소]
기록  (걸린 시간), 토큰 (수), 지시서 v4, 깊이 high, 대역 7
저장  out\runs\<날짜-시각>_s06_p03_v4
```

**점검**은 지시서 규칙 중 바로 셀 수 있는 것만 본다: 본문 글자 수와 꺼낸 기억 카드 수(지시문에 적힌 대로. v4는 900~1100자, 1~2장, v1~v3는 400~600자, 2~3장), 호칭으로 시작, P.S.는 질문, 시험 편지의 `avoid` 말, 답장 시점에 아직 없던 말(`Data_era/era_terms.json`), 아직 만나지 않은 사람의 이름(`people.json`의 `names`), 6단계가 고치지 못한 경고. 답장이 좋은지는 사람이 읽고 판단한다.

**검증**은 6단계 근거 검증이 한 일이다. 고친 문장은 `"초안" → "고친 문장"`과 까닭으로, 저절로 고치지 못한 것은 `!` 줄로 보인다. `!` 줄이 있으면 사람이 답장을 읽고 고친다 (studio는 답장 아래 **근거 검증** 칸에 같은 내용을 보여 준다).

#### 손글씨 사진 편지

1. 손으로 쓴 편지를 찍거나 스캔해 `Sample_input_letters/`에 `s11_내편지.jpg`처럼 넣는다 (jpg, jpeg, png, pdf, tif, tiff. 아이폰의 HEIC 사진은 JPG로 바꾼다).
2. 같은 이름의 머리말 파일 `s11_내편지.txt`를 만든다 (`family`, `age`, `---`). `---` 아래에 사진 속 글을 쳐 두면 그 글을 정답 삼아 맞춰 보고, 비워 둬도 된다.
3. `simulate.py s11 --photo --read`로 1단계만 돌린다. 먼저 `--fake`를 붙이면 무료로 흐름만 본다.

1단계는 사진을 찍은 방향대로 바로 세우고, Claude가 보는 최대 크기(긴 변 2576픽셀)로 줄인 뒤, 읽기 규칙(`prompting/letter_reading_prompting.txt`: 쓴 그대로, 맞춤법 고치지 않기, 지운 글자 빼기)과 함께 Claude에게 보낸다. 답은 `letter.json`에 남는다: `text`(쓴 그대로 옮긴 글), `method`(`"ocr"`), `unclear`(읽기 어려웠던 곳). 팩스 PDF는 그대로, 여러 장짜리 TIFF 팩스는 장마다 보낸다.

```
━━ s05_사진 [사진] → p01 박선영 (1990년, 25살, 기억 모드)
읽은 글  fax_in.jpg을(를) 글자로 옮겨 letter.json에 남겼다
  │ 엄마에게,
  │
  │ 엄마, 나 요즘 취업 때문에 잠이 안 와.
  │ ...
읽기 어려운 곳  없음
정답과 비교  글자 100% 같다 (띄어쓰기, 줄바꿈은 빼고 비교)
기록  0.1초, 가짜 모드 (사진을 실제로 읽지 않고 예시 글을 돌려줬다)
저장  out\runs\20261204-161225_s05_p01_v1
```

진짜로 돌리면 **기록**에 읽은 모델과 토큰(입력의 대부분이 사진)이 나오고, 정답과 다른 글자가 있으면 `정답 "잠" → 읽은 글 "감"`처럼 다른 곳을 보여 준다. 끝까지 돌리면(`--photo`만) 답장 아래에 `사진  읽기 어려운 곳 없음, 정답과 글자 97% 같다` 같은 한 줄이 붙는다.

### 2. 화면으로: studio

```powershell
..\.venv\Scripts\python.exe -m streamlit run studio_app.py
```

브라우저에서 <http://localhost:8501>이 열린다. 위쪽에 탭이 둘 있다.

**편지 쓰기**: 가족과 자녀 나이를 고르고 편지를 써서 **답장 받기**를 누르면, 엔진을 끝까지 돌려 답장을 편지 모양으로 보여 주고 점검과 기록을 붙인다. **단계 보기에서 열기**로 같은 실행을 단계마다 본다.

**단계 보기**: 실행 하나를 단계마다 돌리고 결과 파일을 고친다.

1. 왼쪽 **새 실행**에서 편지를 고른다: **시험 편지**, **직접 쓰기**, **사진 올리기**. 사진이 있는 시험 편지는 **글 대신 사진으로 넣기**로 1단계 사진 읽기를 시험한다. 자녀 나이를 바꾸면 몇 년도, 몇 살의 부모가 답할지 바로 보인다. 지시서, 생각 깊이, 가짜 모드는 **설정**에서 고른다.
2. **새 실행 만들기**를 누르면 실행 폴더가 생긴다.
3. **이어서 끝까지 실행**은 결과가 없는 단계부터 차례로 돌리고, 완료가 아닌 단계에서 멈춘다. 단계마다 **이 단계 실행**도 있다. 대역이 채운 단계는 **대역**으로 보인다.
4. 결과 파일은 화면에서 고쳐 **저장**할 수 있다. 모양이 틀리면 어느 칸이 왜 틀렸는지 알려 준다. 결과를 지우고 **예시로 채우기**를 하면 정해 둔 예시가 들어간다.
5. 맨 아래 **주문서와 가족 사본 고치기**에서 이 실행만의 말투, 기억을 바꿔 볼 수 있다 (`Data_families(demo)/` 원본은 그대로).

### 3. 테스트로: pytest

```powershell
..\.venv\Scripts\python.exe -m pytest tests -q
```

진짜 API는 부르지 않는다 (가짜 Claude와 가짜 모드를 쓰고, 테스트 동안 `.env`의 키도 뺀다). 커밋하기 전에 돌린다. 기억 DB가 필요한 테스트(`memorydb` 표시)는 DB가 켜져 있을 때만 임시 스키마에서 돌고, 꺼져 있으면 건너뛴다.

| 파일 | 지키는 것 |
|---|---|
| `test_contract.py` | 단계, 실행 폴더 파일, 재료가 약속을 지키는가. 시험 편지마다 (사진 편지는 사진으로도) 지시서 v1~v4 모두 가짜 모드로 끝까지 가는가. `prompting/`의 부품이 모두 쓰이는가 |
| `test_run_folder.py` | 실행 폴더 만들기, 모양 검사, `run.json` 기록, 대역 |
| `test_materials_loader.py` | 가족 폴더와 시험 편지 읽기, 틀린 곳 알려 주기, 지시문 읽기 (설명 줄은 빠지는가, 없는 부품을 알려 주는가), 또래 말 읽기 |
| `test_step1_read_child_letter.py` ~ `test_step7_render_handwriting.py` | 단계별 결정 (사진 바로 세우기와 줄이기, 같은 나이 규칙과 답장 시점, 그 시절에서 쓰기, v2 지시문에 그날의 사실만 들어가는가, v3는 v2에 위로하는 법만 더했는가, v4는 자녀 편지까지 v3와 같고 그 무렵 또래 말(그날 뒤의 말은 빼고)과 편지글로 쓰는 법을 더했는가, 근거 검증이 짚은 문장만 고치는가, 서명 등) |
| `test_answer_moment.py` | 답장 시점에 아는 것과 모르는 것: 날짜 읽기, "6일 전", 1년 사이의 뉴스, 흔한 것과 드문 것, 아직 없던 말, 아직 만나지 않은 사람, 5년 사이의 또래 말 |
| `test_memory_data.py` | 데모 페르소나(p02, p03): 카드가 원문을 그대로 가리키는가, 답장 시점마다 뒤의 사건, 아직 안 만난 사람, 아직 없던 말이 새지 않는가 |
| `test_memory_store.py` | 기억 DB: 넣기, 답장 시점으로 거르기, 바뀐 카드만 다시 임베딩, 파일과 다르면 멈추기 |
| `test_run_engine.py` | 끝까지 가기, 멈추기, 이어서 돌리기, 다시 만들기, 명령줄 |
| `test_reply_checks.py` | 자동 점검 (그 시절 말, 아는 사람, 검증 경고 포함. 분량과 카드 수를 지시문에서 읽는가) |
| `test_simulate.py` | simulate 명령 (가짜 모드, 지시서까지만, 직접 쓴 편지, 사진 편지 읽기와 정답 비교, 돈이 드는 실수 막기) |
| `test_studio_app.py` | studio 두 탭의 클릭 흐름 |

### 서버와 이어 돌리기: run_engine

```powershell
..\.venv\Scripts\python.exe run_engine.py out\runs\<실행 이름>           # 이어서 돌린다 (결과가 있는 단계는 그대로)
..\.venv\Scripts\python.exe run_engine.py out\runs\<실행 이름> --redo 5  # 5단계부터는 다시 만든다
```

새 편지로 시험할 때는 sim이나 studio를 쓴다. `run_engine.py`는 이미 있는 실행 폴더만 받는다.

## 재료 쓰는 법

### 가족: `Data_families(demo)/<id>_<이름>/`

폴더 이름의 `_` 앞이 가족 id다 (`p01_박선영` → `p01`). 앞의 세 파일은 꼭 있어야 하고, 나머지는 있으면 쓴다.

| 파일 | 칸 |
|---|---|
| `profile.json` | `parent_name`, `relation`(자녀가 부르는 말), `parent_birth_date`(와 `parent_birth_precision`), `death_age`(살아 계시면 `null`), `child_name`, `child_birth_date`, `life`(나이별 `age_from`, `age_to`, `place`, `doing`). 더 자세히: `hometown`, `education`, `looks`, `traits`(성격, `from_age`면 그 나이부터) |
| `voice.json` | `address`(호칭), `endings`(어미), `habit`(말버릇), `notes`(특징), `samples`(예시 문장). 더 자세히: `signature`(서명), `phrases`(말버릇의 시작 나이), `style`, `by_stage`(자녀가 배 속, 갓 태어남일 때의 태도) |
| `memories.json` | 기억 카드 목록: `id`, `age`, `event`, `feeling` (서버에서 오는 카드는 `source_date`, `source_text`도). 날짜를 붙이면 `occurred_on`, `date_precision`, 그 밖에 `detail`, `kind`, `people`, `era_events`, `tags`, `importance` |
| `snapshots.json` | 나이마다 답장 시점(`as_of`)과 그날의 삶. 있으면 모든 카드에 날짜가 있어야 한다 |
| `people.json` | 사람마다 처음 만난 날(`first_met`), 시기별 관계(`roles`), 답장에서 그 사람만 가리키는 이름(`names`, 예: "한태호", "태호") |
| `hindsight.json` | 지금 돌아본 생각. 기억 DB에만 넣고 답장 지시문에는 넣지 않는다 |
| `raw/` | 전처리 전 원문과 목록(`index.json`). 고치지 않고 보관한다 |

칸 이름은 서버(`services/api`)의 family, memory 표와 같다. 모르는 칸이 있으면 오타로 보고 어디가 틀렸는지 알려 준다. 칸마다 쓰는 법과 예시는 [MEMORY_DB.md](MEMORY_DB.md)의 3~5장.

### 시험 편지: `Sample_input_letters/<id>_<제목>.txt`

```
# 설명은 #으로 시작하는 줄에 쓴다
family: p01
age: 25
avoid: 휴대폰, 스마트폰
---
엄마, 나 요즘 취업 때문에 잠이 안 와.
```

- `family`는 가족 id, `age`는 자녀 나이, `avoid`는 답장에 나오면 안 되는 말이다 (주문서에 옮겨 자동 점검이 쓴다).
- 같은 이름의 사진(`s05_사진.jpg`)을 두면 사진 편지가 되고, 본문은 사진 속 글의 정답이 된다. `--photo`를 주면 본문 대신 사진을 넣고, 본문을 비워 두면 늘 사진으로 넣는다.

| 편지 | 시험하는 것 |
|---|---|
| `s01_취업` | 기본: 기억 카드가 많은 나이(25살, 1990년)의 고민 |
| `s02_이별` | 편지에 나온 그 시절에 없던 말("카톡")을 따라 쓰지 않는가 |
| `s03_결혼` | 삶과 카드가 없는 나이(30살)에 사실을 지어내지 않는가 |
| `s04_가정모드` | 엄마가 떠난 나이(58살)를 넘긴 자녀(60살): 살아 있었다면, "(해석)" 표시 |
| `s05_사진` | 사진 편지: 1단계가 사진을 쓴 그대로 읽는가 (`--photo`. 본문은 정답) |
| `s06_구조조정` | 답장 시점: 1997년 9월 9일의 이순영(26살)은 두 달 뒤의 IMF를 모른다. 편지의 "단톡방"을 따라 쓰지 않는다 |
| `s07_실직` | 같은 엄마의 한 해 뒤(27살, 실직한 여름): IMF는 알지만 이듬해의 새 일(보험설계사)은 모른다 |
| `s08_첫직장` | 아직 만나지 않은 사람: 23살의 김미정은 "아빠는 언제 만났어?"에 아는 척하지 않는다 |
| `s09_일본` | 며칠 뒤의 일: 2001년 3월 12일의 김미정(27살)은 17일 뒤의 인천공항 개항과 그해 가을의 프리랜서 일을 모른다 |
| `s10_늦은공부` | 그 나이의 말버릇: 33살의 이순영은 "늦은 건 없다"를 쓴다. 편지의 "유튜브"(2005년부터)는 따라 쓰지 않는다 |

## 답장을 바꾸는 곳 (코드보다 이쪽을 먼저)

| 바꿀 것 | 위치 |
|---|---|
| 지시문 | `prompting/`의 부품. 기본 `reply_v4.txt`가 이어 붙인다 (어느 블록이 어느 파일인지, 고치는 법, 새 버전 만드는 법, v4에서 바꾼 까닭: `prompting/README.md`). 예전 것과 비교하려면 `simulate.py --prompt v3`나 studio **설정**에서 `reply_v3.txt`(상담 말투, 400~600자), `reply_v2.txt`(위로하는 법 없음), `reply_v1.txt`를 고른다 |
| 편지글의 짜임 | `prompting/letter_style_prompting.txt` (첫머리, 쓰는 자리, 장면, 말하듯 쓰기, 지어 써도 되는 것, 끝인사) |
| 위로하는 방식 | `prompting/empathy_v4_prompting.txt` (v3는 `empathy_prompting.txt`. 규칙마다 심리학, 상담학 근거를 설명 줄로 달았다) |
| 부모 정보, 나이별 삶 | `Data_families(demo)/<가족>/profile.json` |
| 말투 | `Data_families(demo)/<가족>/voice.json`. 서명은 넣지 않는다 (7단계가 붙인다) |
| 기억 | `Data_families(demo)/<가족>/memories.json`. 고친 뒤 `memory_store.py sync` |
| 답장 시점과 그날의 삶 | `Data_families(demo)/<가족>/snapshots.json` |
| 사람과 이름 | `Data_families(demo)/<가족>/people.json`. 나중에 만나는 사람은 `names`(그 사람만 가리키는 이름)를 적어야 점검과 6단계가 잡는다 |
| 그 시절 말과 사건 | `Data_era/era_terms.json`, `era_events.json`. 보통 말과 겹치는 이름("멜론", "스타")은 그 말의 `plain`에 넣어 찾지 않게 한다 |
| 그 무렵 또래 말 | `Data_era/era_speech.json`. 한 줄에 말 하나, 출처(자료 이름, 날짜, 주소)를 꼭 단다. 날짜는 그 말이 쓰였다고 확인한 자료의 날짜 (`prompting/README.md`의 "그 무렵 또래 말은 어디서 왔나") |
| 근거 검증의 기준 | `prompting/fact_check_prompting.txt` |
| 손글씨 사진 읽기 규칙 | `prompting/letter_reading_prompting.txt` |
| 기억 검색 규칙 (몇 장, 점수 비율) | `memory_store.py`의 `TOP_K`, `POOL`, `WEIGHTS` |
| 생각 깊이 | studio **설정** (low ~ max). 지금 모델은 temperature를 받지 않는다 |
| 이번 실행만 | studio 맨 아래 **주문서와 가족 사본 고치기** |
| 새 실행의 기본값 | `.env`의 `INKBACK_PROMPT`, `INKBACK_GENERATE_EFFORT`, `INKBACK_VERIFY_EFFORT` |

## 약속

### 실행 폴더

- 부르는 쪽(simulate, studio, 서버)이 `request.json`, `family.json`, `letter_in.txt` 또는 `fax_in.*`을 넣는다. 가짜 모드인지도 `request.json`에 적는다.
- 엔진은 그 폴더만 보고 단계를 채우며, `run.json`에 단계마다 결과, 걸린 시간, 토큰, 대역 여부를 남긴다.
- 파일 모양은 `data_shapes.py` 한곳에 있고, 읽고 쓸 때마다 검사한다.
- 서버는 같은 이름, 같은 모양으로 파일을 넣은 뒤 `python run_engine.py <실행 폴더>`를 명령으로 부른다. 종료 코드가 0이면 완료, 1이면 멈춘 단계와 까닭이 `run.json`에 있다.

### 단계

모든 단계 파일(`steps/*.py`)은 같은 이름을 갖는다: `STEP`, `NAME`, `DOES`, `TOOL`, `INPUTS`, `OUTPUT`, `PHASE`, `EXAMPLE`, `run(run_dir)`.

- `INPUTS`의 파일은 부르는 쪽이 넣은 파일이거나 앞 단계의 `OUTPUT`이다 (`test_contract.py`가 확인).
- `run`은 실행 폴더를 `run_folder.read`, `run_folder.write`로만 읽고 쓰고, Claude는 `claude_api.parse`로만 부른다.
- 아직 못 만든 단계는 `run`에서 `NotImplementedError`를 던진다. 같은 파일에 `stand_in(run_dir)`(대역)이 있으면 대역이 대신 돌고, 없으면 거기서 멈춘다.
- `EXAMPLE`은 studio의 **예시로 채우기**와 가짜 모드의 Claude 답으로 쓴다.

### 새 단계를 만드는 순서

1. 만드는 파일의 모양을 `data_shapes.py`에 먼저 쓴다.
2. `steps/<단계>.py`의 `run`을 채우고, 대역(`stand_in`)을 지운다.
3. 결정은 `tests/test_step<N>_<이름>.py`에 테스트로 남기고, `test_contract.py`의 미구현, 대역 목록에서 뺀다.
4. `pytest`를 돌리고, `simulate.py all`과 studio에서 시험 편지로 확인한다.

## 개발 순서

지금: 1 프롬프트만으로 답장, 4 편지 읽기(손글씨 사진), 2 기억 검색(기억 DB와 데모 페르소나 둘), 3 근거 검증과 스냅샷을 쓰는 지시서 v2까지 만들고, 지시문을 `prompting/`에 모아 위로하는 법을 더한 지시서 v3를 만들고, 그 무렵 또래 말과 편지글로 쓰는 법을 더해 친구 편지처럼 쓰는 지시서 v4(기본)를 만들고, 뼈대(재료 폴더, 실행 폴더 약속, 모양 사전, 테스트)와 시뮬레이션(simulate, 가짜 모드, 대역, 점검, studio 편지 쓰기)을 갖췄다. 다음은 진짜 Claude로 v3와 v4(와 v2)를 비교하는 것, 그리고 5 손글씨 렌더.

| 단계 | 만드는 것 | 완료 기준 |
|---|---|---|
| 0 준비 | 설치, API 키, 폴더 | `check_setup.py` 전부 통과 |
| 1 프롬프트만으로 답장 | steps 2, 4, 5 | 직접 입력한 편지에 부모 말투 답장이 나온다 |
| 2 기억 검색 | step 3, 기억 DB | 편지 주제가 바뀌면 뽑히는 카드도 바뀌고, 답장 시점 뒤의 카드는 나오지 않는다 (2026-12-05 완료) |
| 3 근거 검증 | step 6, 지시서 v2 | 일부러 넣은 지어낸 문장, 앞날을 아는 말, 그때 없던 말, 모르는 사람이 걸러진다 (2026-12-05 코드와 테스트 완료, 진짜 Claude로 확인 남음) |
| 4 편지 읽기 | step 1의 사진 편지 | 손편지 사진이 텍스트로 바뀐다 (2026-12-04 완료) |
| 5 손글씨 렌더 | step 7 | `letter.png`, `fax_out.tiff`가 생긴다 |
| 6 서버, 팩스 연결 | 서버(`services/api`)가 실행 폴더를 만들고 `run_engine.py`를 부른다 | 팩스를 넣으면 답장 팩스가 나온다 |
| 7 평가와 다듬기 | 평가셋 편지 20통 | 팀원 블라인드 평가에서 말투가 자연스럽다 |
