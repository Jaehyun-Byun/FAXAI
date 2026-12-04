# (2026-11-29) @Jaehyun-Byun 4단계 Prompt 조립: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다. 개발 1단계에서 구현합니다.

"""
4. Prompt 조립

하는 일: 페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다
도구:    Jinja2 템플릿 (reply_prompts/ 안의 지시서. 실행마다 request.json의 settings.reply_prompt로 고른다)
받는 것: 실행 폴더의 request.json, family.json, letter.json, persona.json, memories.json
만드는 것: 실행 폴더의 prompt.txt
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

import config
import run_folder
import data_shapes

STEP = 4
NAME = "Prompt 조립"
DOES = "페르소나, 말투, 기억, 편지를 한 장의 지시문으로 묶는다"
TOOL = "Jinja2 템플릿"
INPUTS = ("request.json", "family.json", "letter.json", "persona.json", "memories.json")
OUTPUT = "prompt.txt"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 아직 없는 단계를 대신할 결과 예시 (studio의 "예시로 채우기"). 진짜 지시문의 앞부분만 줄였다
EXAMPLE = """[페르소나]
너는 1990년, 25살의 박선영이다.
신림동 자취방, 은행 취업 준비 중.
편지 상대: 2026년의 너의 아이 민지 (25살, 지금의 너와 같은 나이). 너를 "엄마"라고 부른다.

[말투]
호칭 "민지야"
어미 ~했지, ~거든, ~그래

[기억 카드]
[m_017] 25세, 은행 원서 6번 탈락, 막막함

[자녀 편지]
엄마, 나 요즘 취업 때문에 잠이 안 와.
"""


def run(run_dir: Path) -> Path:
    """INPUTS를 읽어 OUTPUT을 만들고 그 경로를 돌려준다."""
    request = run_folder.read(run_dir, "request.json")
    family = run_folder.read(run_dir, "family.json")
    letter = run_folder.read(run_dir, "letter.json")
    persona = run_folder.read(run_dir, "persona.json")
    memories = run_folder.read(run_dir, "memories.json")
    voice = family.voice

    text = _template(request.settings.reply_prompt).render(
        # 1 페르소나
        name=family.parent_name,
        relation=family.relation,
        year=persona.year,
        parent_age=persona.parent_age,
        mode=persona.mode,
        death_age=family.death_age,
        life=_life_at(family.life, persona.parent_age),
        child=persona.child_name,
        child_age=persona.child_age,
        now_year=request.sent_on.year,
        # 2 말투
        address=voice.address,
        endings=voice.endings,
        habit=voice.habit,
        notes=voice.notes,
        samples=voice.samples,
        # 3 기억 카드
        cards=[_card_line(card) for card in memories.top_k],
        # 4 자녀 편지 (읽은 글자 그대로)
        letter=letter.text.strip(),
    )
    return run_folder.write(run_dir, OUTPUT, text)


def _template(name: str):
    """reply_prompts/ 안의 지시서를 연다. StrictUndefined: 템플릿에 없는 이름을 쓰면 빈칸으로 넘어가지 않고 바로 오류를 낸다."""
    if not (config.REPLY_PROMPTS_DIR / name).is_file():
        have = ", ".join(sorted(path.name for path in config.REPLY_PROMPTS_DIR.glob("reply_*.txt"))) or "없음"
        raise FileNotFoundError(f"지시서 reply_prompts/{name}이(가) 없다 (있는 지시서: {have})")
    env = Environment(
        loader=FileSystemLoader(config.REPLY_PROMPTS_DIR),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    return env.get_template(name)


def _life_at(life: list[data_shapes.LifeStage], age: int) -> data_shapes.LifeStage | None:
    """그 나이에 해당하는 시기(사는 곳, 하던 일)를 찾는다."""
    return next((stage for stage in life if stage.age_from <= age <= stage.age_to), None)


def _card_line(card: data_shapes.Card) -> str:
    """기억 카드 한 장을 "[m_017] 25세, 은행 원서 6번 탈락, 막막함" 한 줄로 만든다. 감정이 비면 건너뛴다."""
    parts = [f"{card.age}세", card.event] + ([card.feeling] if card.feeling else [])
    return f"[{card.id}] " + ", ".join(parts)
