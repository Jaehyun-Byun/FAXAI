# (2026-11-29) @Jaehyun-Byun 5단계 답장 생성: 지시문대로 부모의 말투로 답장을 쓴다. 개발 1단계에서 구현합니다.

"""
5. 답장 생성

하는 일: 지시문대로 부모의 말투로 답장을 쓴다
도구:    Claude API
받는 것: 실행 폴더의 prompt.txt
만드는 것: 실행 폴더의 draft.json
"""

from pathlib import Path

STEP = 5
NAME = "답장 생성"
DOES = "지시문대로 부모의 말투로 답장을 쓴다"
TOOL = "Claude API"
INPUT = "prompt.txt"
OUTPUT = "draft.json"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "body": "민지야, 나도 그해 원서를 여섯 번 떨어졌어. 은행 앞 분식집에서 혼자 울었던 것 같아...",
  "ps": "그때 뭘로 버텼는지 지금의 엄마한테 물어봐",
  "cited": [
    "m_017"
  ]
}'''


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 1단계에서 만든다")
