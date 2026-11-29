# (2026-11-29) @Jaehyun-Byun 2단계 Persona 판정: 자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다. 개발 1단계에서 구현합니다.

"""
2. Persona 판정

하는 일: 자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다
도구:    Python 규칙 코드
받는 것: 실행 폴더의 letter.json
만드는 것: 실행 폴더의 persona.json
"""

import json
from pathlib import Path

import config

STEP = 2
NAME = "Persona 판정"
DOES = "자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다"
TOOL = "Python 규칙 코드"
INPUT = "letter.json"
OUTPUT = "persona.json"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "parent_id": "p_01",
  "parent_birth": 1970,
  "child_age": 25,
  "year": 1995,
  "parent_age": 25,
  "mode": "기억"
}'''

PARENT_FILE = config.DATA_DIR / "parent.json"


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    letter = json.loads((run_dir / INPUT).read_text(encoding="utf-8"))
    parent = json.loads(PARENT_FILE.read_text(encoding="utf-8"))

    child_age = letter["child_age"]
    parent_birth = parent["parent_birth"]
    death_age = parent.get("death_age")

    # 자녀 나이가 부모가 산 나이보다 많으면 "가정" 모드(살아 있었다면)로 쓴다
    mode = "가정" if death_age is not None and child_age > death_age else "기억"

    persona = {
        "parent_id": parent["parent_id"],
        "parent_birth": parent_birth,
        "child_age": child_age,
        "year": parent_birth + child_age,
        "parent_age": child_age,
        "mode": mode,
    }

    out = run_dir / OUTPUT
    out.write_text(json.dumps(persona, ensure_ascii=False, indent=2), encoding="utf-8")
    return out
