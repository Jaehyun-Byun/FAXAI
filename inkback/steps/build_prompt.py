# (2026-11-29) @Jaehyun-Byun 4단계 Prompt 조립: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다. 개발 1단계에서 구현합니다.

"""
4. Prompt 조립

하는 일: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다
도구:    Jinja2 템플릿
받는 것: 실행 폴더의 memories.json
만드는 것: 실행 폴더의 prompt.txt
"""

from pathlib import Path

STEP = 4
NAME = "Prompt 조립"
DOES = "페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다"
TOOL = "Jinja2 템플릿"
INPUT = "memories.json"
OUTPUT = "prompt.txt"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''[페르소나]
너는 1995년, 25살의 박선영이다.
편지 상대: 25살이 된 딸 민지

[말투]
호칭 "민지야", 어미 ~했지, ~거든

[기억 카드]
[m_017] 25세, 은행 원서 6번 탈락

[자녀 편지]
엄마, 나 요즘 취업 때문에 잠이 안 와.
'''


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    raise NotImplementedError("개발 1단계에서 만든다")
