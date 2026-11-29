# (2026-11-29) @Jaehyun-Byun 6단계 근거 검증: 기억 카드에 없는 내용을 찾아 지운다. 개발 3단계에서 구현합니다.

"""
6. 근거 검증

하는 일: 기억 카드에 없는 내용을 찾아 지운다
도구:    Claude API (가벼운 모델)
받는 것: 실행 폴더의 draft.json
만드는 것: 실행 폴더의 reply.json
"""

from pathlib import Path

STEP = 6
NAME = "근거 검증"
DOES = "기억 카드에 없는 내용을 찾아 지운다"
TOOL = "Claude API (가벼운 모델)"
INPUT = "draft.json"
OUTPUT = "reply.json"
PHASE = 3  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "body": "민지야, 나도 그해 원서를 여섯 번 떨어졌어...",
  "ps": "그때 뭘로 버텼는지 지금의 엄마한테 물어봐",
  "cited": [
    "m_017"
  ],
  "removed": [
    "은행 앞 분식집에서 혼자 울었던 것 같아"
  ]
}'''


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 3단계에서 만든다")
