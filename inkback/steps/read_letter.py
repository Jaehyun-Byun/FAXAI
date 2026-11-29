# (2026-11-29) @Jaehyun-Byun 1단계 자녀 편지 읽기: 팩스 이미지 속 손글씨를 글자로 바꾼다. 개발 4단계에서 구현합니다.

"""
1. 자녀 편지 읽기

하는 일: 팩스 이미지 속 손글씨를 글자로 바꾼다
도구:    Claude 비전
받는 것: 실행 폴더의 fax_in.*
만드는 것: 실행 폴더의 letter.json
"""

from pathlib import Path

STEP = 1
NAME = "자녀 편지 읽기"
DOES = "팩스 이미지 속 손글씨를 글자로 바꾼다"
TOOL = "Claude 비전"
INPUT = "fax_in.*"
OUTPUT = "letter.json"
PHASE = 4  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "child": "민지",
  "child_age": 25,
  "text": "엄마, 나 요즘 취업 때문에 잠이 안 와. 원서를 몇 번이나 떨어졌는지 몰라. 엄마도 그랬어?"
}'''


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 4단계에서 만든다")
