# (2026-11-29) @Jaehyun-Byun 2단계 Persona 판정: 자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다. 개발 1단계에서 구현합니다.

"""
2. Persona 판정

하는 일: 자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다
도구:    Python 규칙 코드
받는 것: 실행 폴더의 request.json (자녀 나이), family.json (부모 생일, 떠난 나이)
만드는 것: 실행 폴더의 persona.json
"""

from pathlib import Path

import run_folder
import data_shapes

STEP = 2
NAME = "Persona 판정"
DOES = "자녀 나이와 부모 생년으로 몇 년도, 몇 살의 부모인지 계산한다"
TOOL = "Python 규칙 코드"
INPUTS = ("request.json", "family.json")
OUTPUT = "persona.json"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 아직 없는 단계를 대신할 결과 예시 (studio의 "예시로 채우기")
EXAMPLE = {"family_id": "p01", "child_name": "민지", "child_age": 25, "parent_age": 25, "year": 1990, "mode": "기억"}


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    request = run_folder.read(run_dir, "request.json")
    family = run_folder.read(run_dir, "family.json")
    return run_folder.write(run_dir, OUTPUT, decide(family, request.child_age))


def decide(family: data_shapes.Family, child_age: int) -> data_shapes.Persona:
    """같은 나이 규칙: 자녀가 몇 살이든, 답장은 그 나이였던 해의 부모가 쓴다."""
    # 자녀 나이가 부모가 산 나이보다 많으면 "가정" 모드(살아 있었다면)로 쓴다
    mode = "가정" if family.death_age is not None and child_age > family.death_age else "기억"
    return data_shapes.Persona(
        family_id=family.family_id,
        child_name=family.child_name,
        child_age=child_age,
        parent_age=child_age,
        year=family.parent_birth_date.year + child_age,
        mode=mode,
    )
