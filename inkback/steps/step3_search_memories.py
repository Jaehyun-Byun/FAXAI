# (2026-11-29) @Jaehyun-Byun 3단계 기억 검색: 그 나이 무렵의 기억 카드 중에서 편지와 비슷한 카드 5장을 찾는다. 개발 2단계에서 구현하고, 그때까지는 대역이 그 나이까지의 카드를 모두 넘깁니다.

"""
3. 기억 검색

하는 일: 그 나이 무렵의 기억 카드 중에서 편지와 비슷한 카드 5장을 찾는다
도구:    bge-m3 임베딩 + numpy
받는 것: 실행 폴더의 family.json (기억 카드), letter.json, persona.json (부모 나이)
만드는 것: 실행 폴더의 memories.json
대역:    그 나이까지의 기억 카드 전부 (진짜 검색을 만들면 stand_in을 지운다)
"""

from pathlib import Path

import run_folder
import data_shapes

STEP = 3
NAME = "기억 검색"
DOES = "그 나이 무렵의 기억 카드 중에서 편지와 비슷한 카드 5장을 찾는다"
TOOL = "bge-m3 임베딩 + numpy"
INPUTS = ("family.json", "letter.json", "persona.json")
OUTPUT = "memories.json"
PHASE = 2  # 개발 몇 단계에서 만드는지

# 아직 없는 단계를 대신할 결과 예시 (studio의 "예시로 채우기"). Data_families(demo)/p01_박선영의 카드다
EXAMPLE = {
    "method": "예시 (나이 23~27 카드 중 편지와 비슷한 순)",
    "top_k": [
        {"id": "m_017", "age": 25, "event": "은행 원서 6번 탈락", "feeling": "막막함", "score": 0.82},
        {"id": "m_021", "age": 25, "event": "면접 날 비가 와서 구두가 다 젖음", "feeling": "서러움", "score": 0.74},
        {"id": "m_009", "age": 23, "event": "대학 동기 은정과 매일 밤 공중전화로 통화", "feeling": "든든함", "score": 0.61},
    ],
}


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    raise NotImplementedError("개발 2단계에서 만든다")


def stand_in(run_dir: Path) -> Path:
    """그 나이까지의 기억 카드를 가까운 나이부터 모두 넘긴다

    진짜 검색이 없는 동안 run 대신 돈다. 그 나이 뒤의 카드는 그 시절의 부모가 모르는 일이라 뺀다.
    """
    family = run_folder.read(run_dir, "family.json")
    persona = run_folder.read(run_dir, "persona.json")
    cards = sorted((card for card in family.memories if card.age <= persona.parent_age), key=lambda card: -card.age)
    memories = data_shapes.Memories(
        method=f"대역: {persona.parent_age}살까지의 카드 전부", top_k=[card.model_dump() for card in cards]
    )
    return run_folder.write(run_dir, OUTPUT, memories)
