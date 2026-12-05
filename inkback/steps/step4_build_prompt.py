# (2026-11-29) @Jaehyun-Byun 4단계 Prompt 조립: 페르소나, 그날의 모습, 말투, 그 무렵 세상, 기억, 편지를 한 장의 지시문으로 묶는다. 개발 1단계에서 구현했고, 지시서 v2에 맞춰 그날의 재료를 더했습니다.

"""
4. Prompt 조립

하는 일: 페르소나, 그날의 모습, 말투, 그 무렵 세상, 기억, 편지를 한 장의 지시문으로 묶는다
도구:    Jinja2 템플릿 (prompting/ 안의 지시서. 실행마다 request.json의 settings.reply_prompt로 고른다)
받는 것: 실행 폴더의 request.json, family.json, letter.json, persona.json, memories.json
         (그리고 모든 가족이 같이 쓰는 Data_era/의 시대 사건과 시대 말)
만드는 것: 실행 폴더의 prompt.txt

지시서에 넘기는 값. 지시서는 쓰는 값만 골라 쓴다 (reply_v1은 (v2) 표시가 없는 값만, reply_v2와 reply_v3는 (v4) 표시가 없는 값만, reply_v4는 모두).
reply_v3, v4는 한 장짜리가 아니라 부품(persona_prompting.txt 등)을 {% include %}로 이어 붙이고, 부품도 같은 값을 쓴다.
  1 페르소나     name, relation, year, parent_age, mode, death_age, life, child, child_age, now_year
                 (v2) when 답장 시점 글자, hometown, education, looks, traits 그 나이의 성격,
                      snapshot 그날의 모습, child_stage, child_now, stage_attitude 자녀가 어디쯤 있나,
                      other_parent 아직 만나지 않은 자녀의 다른 부모("아빠"), people 그날 아는 사람
                 (v4) people_plain 그날 아는 사람에서 '자녀에게는 "외할머니"'를 뺀 것 (v4의 부모는 편지를 쓴 사람이 자녀인 줄 모른다)
  2 말투         address, endings, habit, notes, samples / (v2) phrases 그 나이의 말버릇, style, serious_about
  3 그 무렵 세상  (v2) news 1년 사이의 뉴스, common_things, rare_things, late_words 편지 속 그때 없던 말
                 (v4) era_speech 그 무렵 또래가 쓰던 말 (Data_era/era_speech.json, 5년 사이)
  4 기억 카드     cards 한 줄 요약 / (v2) cards_full 날짜, 얼마 전, 장면, 함께한 사람까지
  5 자녀 편지     letter
그 나이의 스냅샷이 없는 가족(p01처럼)은 v2의 그날 칸이 비고, 답장 시점은 그해 전체("1990년")가 된다.
"""

from datetime import date
from pathlib import Path

import answer_moment
import materials_loader
import run_folder
import data_shapes

STEP = 4
NAME = "Prompt 조립"
DOES = "페르소나, 그날의 모습, 말투, 그 무렵 세상, 기억, 편지를 한 장의 지시문으로 묶는다"
TOOL = "Jinja2 템플릿"
INPUTS = ("request.json", "family.json", "letter.json", "persona.json", "memories.json")
OUTPUT = "prompt.txt"
PHASE = 1  # 개발 몇 단계에서 만드는지

OTHER_PARENT = {"엄마": "아빠", "아빠": "엄마"}  # 답장을 쓰는 부모가 엄마면, 자녀의 다른 부모는 아빠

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
    day = answer_moment.cutoff(persona)  # 이날까지 일어난 일만 안다
    snapshot = family.snapshot_at(persona.parent_age) if persona.as_of else None
    stage, child_now = _child_stage(family, persona, snapshot)
    common, rare = answer_moment.things(day)

    text = materials_loader.prompt_template(request.settings.reply_prompt).render(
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
        when=answer_moment.when(persona),
        hometown=family.hometown,
        education=family.education,
        looks=family.looks,
        traits=[trait.text for trait in family.traits if trait.known_at(persona.parent_age)],
        snapshot=snapshot,
        child_stage=stage,
        child_now=child_now,
        stage_attitude=voice.by_stage.get(stage, "") if stage else "",
        other_parent=_other_parent_not_met(family, day),
        people=_people_lines(family, day, persona.child_name),
        people_plain=_people_lines(family, day, persona.child_name, to_child=False),
        # 2 말투
        address=voice.address,
        endings=voice.endings,
        habit=voice.habit,
        notes=voice.notes,
        samples=voice.samples,
        phrases=_phrases(voice, persona.parent_age),
        style=voice.style,
        serious_about=voice.serious_about,
        # 3 그 무렵 세상 (답장 시점까지만)
        news=[f"{answer_moment.date_text(event.occurred_on, event.date_precision)} {event.title}" for event in answer_moment.news(day)],
        common_things=[term.term for term in common],
        rare_things=[_with_instead(term.term, answer_moment.instead_at(term, day), "흔히 쓰던 것") for term in rare],
        late_words=[_with_instead(late.quoted(), late.instead, "그때 쓰던 것") for late in answer_moment.late_words(letter.text, day)],
        era_speech=[_speech_line(item) for item in answer_moment.speech(day)],
        # 4 기억 카드
        cards=[_card_line(card) for card in memories.top_k],
        cards_full=[_card_full(card, persona.as_of, family) for card in memories.top_k],
        # 5 자녀 편지 (읽은 글자 그대로)
        letter=letter.text.strip(),
    )
    return run_folder.write(run_dir, OUTPUT, text)


def _life_at(life: list[data_shapes.LifeStage], age: int) -> data_shapes.LifeStage | None:
    """그 나이에 해당하는 시기(사는 곳, 하던 일)를 찾는다."""
    return next((stage for stage in life if stage.age_from <= age <= stage.age_to), None)


def _card_line(card: data_shapes.Card) -> str:
    """기억 카드 한 장을 "[m_017] 25세, 은행 원서 6번 탈락, 막막함" 한 줄로 만든다. 감정이 비면 건너뛴다 (v1)."""
    parts = [f"{card.age}세", card.event] + ([card.feeling] if card.feeling else [])
    return f"[{card.id}] " + ", ".join(parts)


def _card_full(card: data_shapes.Card, as_of: date | None, family: data_shapes.Family) -> str:
    """기억 카드 한 장을 날짜와 장면까지 한 줄로 (v2).

    "[m_050] 1997년 가을, 26살 (요즘): TV에서 기아자동차가 위기라는 뉴스가 이어졌다 / 함께: 지훈이"
    날짜는 아는 만큼만 읽고(정밀도), 괄호에는 답장 시점에서 얼마 전인지 쓴다. 날짜가 없는 카드는 나이만.
    """
    head = f"{card.age}살"
    if card.occurred_on:
        head = f"{answer_moment.date_text(card.occurred_on, card.date_precision)}, {head}"
        when = answer_moment.ago(card.occurred_on, card.date_precision, as_of) if as_of else ""
        head += f" ({when})" if when else ""
    story = card.event.rstrip(". ")
    if card.detail:
        story += ". " + card.detail
    parts = [story]
    if card.feeling:
        parts.append(f"그때 마음: {card.feeling}")
    called = {person.id: person.called or person.name for person in family.people}
    names = [called[person_id] for person_id in card.people if person_id in called]
    if names:
        parts.append(f"함께: {', '.join(names)}")
    return f"[{card.id}] {head}: " + " / ".join(parts)


def _child_stage(
    family: data_shapes.Family, persona: data_shapes.Persona, snapshot: data_shapes.Snapshot | None
) -> tuple[str | None, str]:
    """답장 시점에 자녀가 어디쯤 있나: (단계, 그때의 자녀 모습).

    스냅샷이 있으면 그대로 쓴다. 없으면 자녀 생일로 확실한 것만: 자녀가 태어난 해가 그해보다 뒤면 "태어나기 전".
    """
    if snapshot:
        return snapshot.child_stage, snapshot.child_now
    born = family.child_birth_date
    if born and persona.mode == "기억" and born.year > persona.year:
        return "태어나기 전", ""
    return None, ""


def _people_lines(family: data_shapes.Family, day: date, child: str, to_child: bool = True) -> list[str]:
    """그날 아는 사람 한 줄씩: '성호 씨: 남편. 네 살 많고 대학을 나왔다. 지훈에게는 "네 아빠"'.

    맨 앞은 부모가 그 사람을 부르는 말, 관계는 그날의 것(남자친구였다가 남편)이고,
    끝은 그때 자녀에게 그 사람을 말하는 말이다 (to_child=False면 뺀다. 자녀인 줄 모르는 v4). 아직 만나지 않은 사람과, 편지를 쓴 자녀는 넣지 않는다.
    """
    lines = []
    for person in family.people:
        role = person.role_on(day)
        if role is None or person.name == family.child_name:
            continue
        who = person.called or person.name
        about = [text for text in (role.role, person.about) if text and text != who]
        if to_child and role.to_child:
            about.append(f'{child}에게는 "{role.to_child}"')
        lines.append(f"{who}: {'. '.join(about)}" if about else who)
    return lines


def _other_parent_not_met(family: data_shapes.Family, day: date) -> str:
    """자녀의 다른 부모(엄마가 쓰면 "아빠")를 그날 아직 만나지 않았으면 그 호칭. 이미 만났거나 people.json에 없으면 빈 글자.

    people.json에서 자녀에게 "네 아빠"인 사람을 찾는다. 김미정 23살(1997년 12월)은 이듬해 봄에 만날 태호 씨를 모른다.
    자녀가 편지에 "아빠"라고 쓰면, 그 시절의 엄마는 자기 아빠(자녀의 외할아버지)와 헷갈리지 않고 모르는 사람으로 대한다.
    """
    other = OTHER_PARENT.get(family.relation, "")
    for person in family.people:
        to_child = [person.to_child] + [role.to_child for role in person.roles]
        if other and any(text.endswith(other) for text in to_child if text):
            return "" if person.known_on(day) else other
    return ""


def _phrases(voice: data_shapes.Voice, age: int) -> str:
    """그 나이에 쓰던 말버릇: '"있잖아", "웃기지?"'. 그 나이 뒤에 생긴 말버릇은 뺀다. phrases가 없으면 habit."""
    known = [phrase.text for phrase in voice.phrases if phrase.known_at(age)]
    if known:
        return ", ".join(f'"{text}"' for text in known)
    return f'"{voice.habit}"' if voice.habit else ""


def _speech_line(item: data_shapes.EraSpeech) -> str:
    """또래 말 한 줄: '"방가방가": 반갑다는 인사 (PC통신을 하던 젊은 사람들, 첫인사를 장난스럽게 할 때)'."""
    about = ", ".join(text for text in (item.who, item.how) if text)
    return f'"{item.text}": {item.means}' + (f" ({about})" if about else "")


def _with_instead(name: str, instead: list[str], label: str) -> str:
    """'"카톡" (그때 쓰던 것: 삐삐, 전화)'. 대신 쓰던 것이 없으면 이름만."""
    return f"{name} ({label}: {', '.join(instead)})" if instead else name
