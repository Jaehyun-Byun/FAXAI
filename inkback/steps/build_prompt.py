# (2026-11-29) @Jaehyun-Byun 4단계 Prompt 조립: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다. 개발 1단계에서 구현합니다.

"""
4. Prompt 조립

하는 일: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다
도구:    Jinja2 템플릿 (prompts/reply_v1.txt)
받는 것: 실행 폴더의 memories.json (함께 읽는 것: letter.json, persona.json, data/parent.json)
만드는 것: 실행 폴더의 prompt.txt
"""

import json
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

import config
from steps import persona as persona_step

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
    letter = _load(run_dir / "letter.json")
    persona = _load(run_dir / "persona.json")
    memories = _load(run_dir / INPUT)
    parent = _load(persona_step.PARENT_FILE)
    voice = parent.get("voice", {})

    # StrictUndefined: 템플릿에 없는 이름을 쓰면 빈칸으로 넘어가지 않고 바로 오류를 낸다
    env = Environment(
        loader=FileSystemLoader(config.PROMPTS_DIR),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    text = env.get_template(config.PROMPT_TEMPLATE).render(
        # 1 페르소나
        name=parent["name"],
        relation=parent["relation"],
        year=persona["year"],
        parent_age=persona["parent_age"],
        mode=persona["mode"],
        death_age=parent.get("death_age"),
        alive=parent.get("death_age") is None,
        life=_life_at(parent, persona["parent_age"]),
        child=letter["child"],
        child_age=persona["child_age"],
        now_year=date.today().year,
        # 2 말투
        address=voice["address"],
        endings=voice.get("endings", []),
        habit=voice.get("habit"),
        notes=voice.get("notes"),
        samples=voice.get("samples", []),
        # 3 기억 카드
        cards=[_card_line(card) for card in memories.get("top_k", [])],
        # 4 자녀 편지 (읽은 글자 그대로)
        letter=letter["text"].strip(),
    )

    out = run_dir / OUTPUT
    out.write_text(text, encoding="utf-8")
    return out


def _load(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"{path.name}이(가) 없다. 앞 단계를 먼저 실행한다")
    return json.loads(path.read_text(encoding="utf-8"))


def _life_at(parent: dict, age: int) -> dict | None:
    """parent.json의 life에서 그 나이에 해당하는 시기(사는 곳, 하던 일)를 찾는다."""
    for period in parent.get("life", []):
        if period["age_from"] <= age <= period["age_to"]:
            return period
    return None


def _card_line(card: dict) -> str:
    """기억 카드 한 장을 "[m_017] 25세, 은행 원서 6번 탈락, 막막함" 한 줄로 만든다. 없는 칸은 건너뛴다."""
    parts = [f"{card['age']}세"] if card.get("age") else []
    parts += [card[key] for key in ("event", "feeling") if card.get(key)]
    return f"[{card['id']}] " + ", ".join(parts)
