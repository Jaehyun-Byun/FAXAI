# (2026-11-29) @Jaehyun-Byun 1단계 자녀 편지 읽기: 들어온 편지를 글자로 옮긴다. 글 편지는 지금 되고, 사진 편지(손글씨 읽기)는 개발 4단계에서 구현합니다.

"""
1. 자녀 편지 읽기

하는 일: 들어온 편지를 글자로 옮긴다
도구:    글 편지는 그대로 옮기고, 사진 편지는 Claude 비전으로 읽는다 (개발 4단계)
받는 것: 실행 폴더의 letter_in.txt 또는 fax_in.* (둘 다 있으면 letter_in.txt)
만드는 것: 실행 폴더의 letter.json
"""

from pathlib import Path

import run_folder

STEP = 1
NAME = "자녀 편지 읽기"
DOES = "들어온 편지를 글자로 옮긴다"
TOOL = "글 편지는 그대로, 사진 편지는 Claude 비전"
INPUTS = ("letter_in.txt|fax_in.*",)
OUTPUT = "letter.json"
PHASE = 4  # 사진 편지 읽기를 개발 4단계에서 만든다

# 아직 없는 단계를 대신할 결과 예시 (studio의 "예시로 채우기")
EXAMPLE = {
    "text": "엄마, 나 요즘 취업 때문에 잠이 안 와.\n원서를 몇 번이나 떨어졌는지 몰라. 엄마도 그랬어?",
    "method": "typed",
}


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    typed = run_dir / "letter_in.txt"
    if typed.exists():
        text = typed.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("letter_in.txt가 비어 있다")
        return run_folder.write(run_dir, OUTPUT, {"text": text, "method": "typed"})
    raise NotImplementedError("사진 편지 읽기는 개발 4단계에서 만든다. 지금은 글 편지로 실행하거나 '예시로 채우기'를 쓴다")
