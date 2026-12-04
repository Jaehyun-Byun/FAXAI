# (2026-12-04) @Jaehyun-Byun 3단계 기억 검색의 대역이 그 시절의 부모가 아는 카드만 넘기는지 확인하는 테스트입니다. 진짜 검색을 만들면 검색 테스트를 여기에 더합니다.

import run_folder
from steps import step2_decide_parent_age, step1_read_child_letter, step3_search_memories


def card(card_id, age):
    return {"id": card_id, "age": age, "event": f"{age}살의 일"}


def test_stand_in_gives_cards_up_to_that_age(new_run):
    """25살의 부모는 27살에 일어날 일을 모른다. 가까운 나이의 카드가 먼저 온다."""
    memories = [card("m_1", 23), card("m_2", 27), card("m_3", 25), card("m_4", 24)]
    run_dir = new_run(child_age=25, memories=memories)
    for step in (step1_read_child_letter, step2_decide_parent_age):
        run_folder.run_step(step, run_dir)
    step3_search_memories.stand_in(run_dir)
    found = run_folder.read(run_dir, "memories.json")
    assert [found_card.id for found_card in found.top_k] == ["m_3", "m_4", "m_1"]
    assert found.method.startswith("대역")
