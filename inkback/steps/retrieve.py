# (2026-11-29) @Jaehyun-Byun 3단계 기억 검색: 편지와 비슷한 부모의 기억 카드 5장을 찾는다. 개발 2단계에서 구현합니다.

"""
3. 기억 검색

하는 일: 편지와 비슷한 부모의 기억 카드 5장을 찾는다
도구:    bge-m3 임베딩 + numpy
받는 것: 실행 폴더의 persona.json
만드는 것: 실행 폴더의 memories.json
"""

from pathlib import Path

STEP = 3
NAME = "기억 검색"
DOES = "편지와 비슷한 부모의 기억 카드 5장을 찾는다"
TOOL = "bge-m3 임베딩 + numpy"
INPUT = "persona.json"
OUTPUT = "memories.json"
PHASE = 2  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "filter": "age 23~27",
  "top_k": [
    {
      "id": "m_017",
      "score": 0.82,
      "event": "은행 원서 6번 탈락"
    },
    {
      "id": "m_021",
      "score": 0.74,
      "event": "면접 날 비, 구두가 젖음"
    },
    {
      "id": "m_009",
      "score": 0.61,
      "event": "은정과 매일 통화"
    }
  ]
}'''


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 2단계에서 만든다")
