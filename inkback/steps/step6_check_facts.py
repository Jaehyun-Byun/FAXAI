# (2026-11-29) @Jaehyun-Byun 6단계 근거 검증: 기억 카드에 없는 내용을 찾아 지운다. 개발 3단계에서 구현하고, 그때까지는 대역이 초안을 그대로 넘깁니다.

"""
6. 근거 검증

하는 일: 기억 카드에 없는 내용을 찾아 지운다
도구:    Claude API (가벼운 모델)
받는 것: 실행 폴더의 persona.json (그 시절), memories.json (근거 카드), draft.json
만드는 것: 실행 폴더의 reply.json
대역:    검증 없이 초안 그대로 (진짜 검증을 만들면 stand_in을 지운다)
"""

from pathlib import Path

import run_folder
import data_shapes

STEP = 6
NAME = "근거 검증"
DOES = "기억 카드에 없는 내용을 찾아 지운다"
TOOL = "Claude API (가벼운 모델)"
INPUTS = ("persona.json", "memories.json", "draft.json")
OUTPUT = "reply.json"
PHASE = 3  # 개발 몇 단계에서 만드는지

# 아직 없는 단계를 대신할 결과 예시 (studio의 "예시로 채우기")
EXAMPLE = {
    "body": "민지야, 나도 요즘 은행 원서를 여섯 번이나 떨어졌어...",
    "ps": "너는 요즘 밥은 잘 챙겨 먹고 다니니?",
    "cited": ["m_017"],
    "removed": ["은행 앞 분식집에서 혼자 울었던 것 같아"],
}


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    raise NotImplementedError("개발 3단계에서 만든다")


def stand_in(run_dir: Path) -> Path:
    """검증 없이 초안을 그대로 답장으로 넘긴다

    진짜 검증이 없는 동안 run 대신 돈다. 지운 문장(removed)은 비어 있다.
    """
    draft = run_folder.read(run_dir, "draft.json")
    return run_folder.write(run_dir, OUTPUT, data_shapes.Reply(**draft.model_dump()))
