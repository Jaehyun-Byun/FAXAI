# (2026-11-29) @Jaehyun-Byun 준비가 끝났는지 한 번에 점검하는 스크립트입니다. Python, 패키지, 재료(가족, 시험 편지), API 키, 기억 DB, Claude 연결을 차례로 확인합니다.

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OK, FAIL = "[통과]", "[실패]"
results = []


def report(ok: bool, name: str, detail: str = "") -> None:
    results.append(ok)
    print(f"{OK if ok else FAIL} {name}" + (f"  ({detail})" if detail else ""))


# 1. Python 버전
v = sys.version_info
report(v >= (3, 12), "Python 3.12 이상", f"현재 {v.major}.{v.minor}.{v.micro}")

# 2. 패키지 설치
# 뒤의 넷은 3단계 기억 검색용 (sentence_transformers는 torch를 함께 올려 몇 초 걸린다)
for pkg in ("anthropic", "dotenv", "pydantic", "jinja2", "pytest", "streamlit", "PIL",
            "psycopg", "pgvector", "sentence_transformers", "numpy"):  # fmt: skip
    try:
        mod = importlib.import_module(pkg)
        report(True, f"패키지 {pkg}", getattr(mod, "__version__", "설치됨"))
    except ImportError:
        report(False, f"패키지 {pkg}", "requirements.txt로 설치 필요")

# 3. 재료 (Data_families(demo)/, Data_families(real)/, Sample_input_letters/): 모양이 틀린 파일이 있으면 어디가 틀렸는지 보여 준다
import config  # noqa: E402
import materials_loader  # noqa: E402

try:
    family_ids = materials_loader.list_families()
    for family_id in family_ids:
        materials_loader.load_family(family_id)
    letters = [materials_loader.load_letter(path) for path in materials_loader.list_letters()]
    report(bool(family_ids), "재료", f"가족 {len(family_ids)}, 시험 편지 {len(letters)}")
except (OSError, ValueError) as error:
    report(False, "재료", str(error))

# 4. API 키 (.env)

env_exists = (config.ROOT / ".env").exists()
report(env_exists, ".env 파일", "있음" if env_exists else ".env.example을 복사해 .env를 만든다")
report(config.has_api_key(), "ANTHROPIC_API_KEY", "설정됨" if config.has_api_key() else ".env에 키를 붙여 넣는다")

# 5. 기억 DB (3단계 기억 검색). 설정이 없으면 3단계는 대역이 돌므로 실패로 치지 않는다
import memory_store  # noqa: E402

if not memory_store.configured():
    print("[건너뜀] 기억 DB  (.env에 INKBACK_MEMORY_DB가 없어 3단계는 대역이 돈다. MEMORY_DB.md)")
else:
    try:
        state = memory_store.status()
        if not state["ready"]:
            report(False, "기억 DB", "표가 없거나 스키마가 바뀌었다. python memory_store.py sync")
        else:
            in_db = {row["family_id"]: row for row in state["families"]}
            stale = [
                family_id
                for family_id in materials_loader.list_families()
                if family_id not in in_db
                or not in_db[family_id]["same_as_files"]
                or in_db[family_id]["embedded"] != in_db[family_id]["cards"]
            ]
            if stale:
                report(False, "기억 DB", f"파일과 다른 가족 {', '.join(stale)}. python memory_store.py sync")
            else:
                filled = ", ".join(f"{row['family_id']} 카드 {row['cards']}장" for row in state["families"])
                report(True, "기억 DB", f"{filled}, 시대 사건 {state['era'][0]}개")
    except (ConnectionError, ValueError, OSError) as error:
        report(False, "기억 DB", str(error))

# 6. Claude 연결 (키가 있을 때만, 짧은 요청 1번)
if config.has_api_key():
    import anthropic

    client = anthropic.Anthropic()
    try:
        response = client.messages.create(
            model=config.GENERATE_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": "한국어로 '연결 성공'이라고만 답해 줘."}],
        )
        if response.stop_reason == "refusal":
            report(False, "Claude 연결", "요청이 거절됨")
        else:
            text = "".join(b.text for b in response.content if b.type == "text").strip()
            report(True, "Claude 연결", f"{config.GENERATE_MODEL} 응답: {text}")
    except anthropic.AuthenticationError:
        report(False, "Claude 연결", "API 키가 틀렸다. .env의 키를 다시 확인")
    except anthropic.PermissionDeniedError:
        report(False, "Claude 연결", "이 키로 해당 모델을 쓸 권한이 없다")
    except anthropic.NotFoundError:
        report(False, "Claude 연결", f"모델 이름 {config.GENERATE_MODEL}을 찾을 수 없다")
    except anthropic.RateLimitError:
        report(False, "Claude 연결", "요청이 너무 많거나 크레딧이 부족하다. 잠시 뒤 다시")
    except anthropic.APIConnectionError:
        report(False, "Claude 연결", "인터넷 연결을 확인")
    except anthropic.APIStatusError as e:
        report(False, "Claude 연결", f"API 오류 {e.status_code}")
else:
    print("[건너뜀] Claude 연결  (API 키를 넣은 뒤 다시 실행)")

print()
print("준비 완료" if all(results) and config.has_api_key() else "아직 남은 항목이 있다. [실패] 줄을 확인")
