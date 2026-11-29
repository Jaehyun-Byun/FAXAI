# (2026-11-29) @Jaehyun-Byun 7단계 손글씨 렌더: 답장을 손글씨 편지지 이미지와 팩스 파일로 만든다. 개발 5단계에서 구현합니다.

"""
7. 손글씨 렌더

하는 일: 답장을 손글씨 편지지 이미지와 팩스 파일로 만든다
도구:    Pillow + 손글씨 폰트
받는 것: 실행 폴더의 reply.json
만드는 것: 실행 폴더의 letter.png
"""

from pathlib import Path

STEP = 7
NAME = "손글씨 렌더"
DOES = "답장을 손글씨 편지지 이미지와 팩스 파일로 만든다"
TOOL = "Pillow + 손글씨 폰트"
INPUT = "reply.json"
OUTPUT = "letter.png"
PHASE = 5  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = None  # 이미지 결과라 예시 텍스트가 없다


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 5단계에서 만든다")
