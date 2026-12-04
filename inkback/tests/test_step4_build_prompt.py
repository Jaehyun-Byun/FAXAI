# (2026-12-03) @Jaehyun-Byun 4단계 Prompt 조립이 지시문을 맞게 채우는지, 답장이 그 시절에서 쓰이는지 API 없이 확인하는 테스트입니다.

import pytest

import run_folder
import data_shapes
from conftest import CARD, LETTER_TEXT
from steps import step4_build_prompt, step2_decide_parent_age, step1_read_child_letter


def prompt_for(new_run, cards=(CARD,), **changes) -> str:
    """1, 2단계를 돌리고 3단계 결과(기억 카드)를 넣은 뒤 4단계 지시문을 만든다."""
    run_dir = new_run(**changes)
    step1_read_child_letter.run(run_dir)
    step2_decide_parent_age.run(run_dir)
    run_folder.write(run_dir, "memories.json", {"top_k": list(cards)})
    step4_build_prompt.run(run_dir)
    return run_folder.read(run_dir, "prompt.txt")


def test_prompt_memory_mode(new_run):
    text = prompt_for(new_run)

    for block in ("[페르소나]", "[말투]", "[기억 카드]", "[자녀 편지]", "[규칙]", "[출력 형식]"):
        assert block in text
    assert "너는 1995년, 25살의 김영희이다." in text  # 1970년생 + 25살
    assert "신림동 자취방, 은행 취업 준비 중." in text
    assert "편지 상대: 2026년의 너의 아이 민지 (25살" in text  # 보낸 날(2026-12-04)의 해
    assert "예시) 밥은 꼭 챙겨 먹어." in text
    assert "[m_017] 25세, 은행 원서 6번 탈락, 막막함" in text
    assert LETTER_TEXT in text
    assert "그 시절의 현재형" in text
    assert "P.S.에는 민지에게 묻는 질문 하나" in text
    assert "1995년 이후에 일어날 일은 모른다" in text
    assert "{{" not in text and "{%" not in text and "\n\n\n" not in text


def test_prompt_stays_in_that_era(new_run):
    """답장은 그 시절의 부모가 그 시절에서 보낸다. 지금의 부모나 가족에게 물어보라는 말은 없어야 한다."""
    for death_age in (None, 58, 20):  # 살아 계심, 기억 모드에서 돌아가심, 가정 모드
        text = prompt_for(new_run, death_age=death_age)
        assert "지금의 엄마" not in text
        assert "가족에게" not in text


def test_prompt_if_alive_mode(new_run):
    text = prompt_for(new_run, death_age=20)  # 자녀 25살 > 떠난 나이 20살
    assert "20살에 세상을 떠났다" in text
    assert '"(해석)"' in text


def test_prompt_without_cards(new_run):
    assert "(이번 편지에 맞는 기억 카드가 없다)" in prompt_for(new_run, cards=())


def test_prompt_without_life_at_that_age(new_run):
    text = prompt_for(new_run, child_age=30)  # 시험 가족은 23~27살의 삶만 있다
    assert "너는 2000년, 30살의 김영희이다.\n편지 상대" in text


def test_prompt_template_comes_from_request(new_run):
    run_dir = new_run(settings=data_shapes.Settings(reply_prompt="reply_v9.txt", effort="high"))
    step1_read_child_letter.run(run_dir)
    step2_decide_parent_age.run(run_dir)
    run_folder.write(run_dir, "memories.json", {"top_k": []})
    with pytest.raises(FileNotFoundError) as error:
        step4_build_prompt.run(run_dir)
    assert "reply_prompts/reply_v9.txt이(가) 없다" in str(error.value)
    assert "있는 지시서: reply_v1.txt" in str(error.value)
