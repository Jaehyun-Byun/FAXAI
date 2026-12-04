# (2026-12-04) @Jaehyun-Byun 3단계 기억 검색이 그 시절의 부모가 아는 카드만 넘기는지 확인하는 테스트입니다. 기억 DB가 없으면 대역이, 있으면 기억 DB 검색이 돕니다 (memorydb 표시가 붙은 테스트는 DB가 켜져 있을 때만).

import pytest

import materials_loader
import run_folder
from conftest import DATED_FAMILY, make_request
from steps import step1_read_child_letter, step2_decide_parent_age, step3_search_memories

BEFORE_SEARCH = (step1_read_child_letter, step2_decide_parent_age)


def card(card_id, age):
    return {"id": card_id, "age": age, "event": f"{age}살의 일"}


def dated(**changes) -> dict:
    """new_run에 넘길 날짜 있는 가족 (conftest.DATED_FAMILY의 카드와 스냅샷)."""
    return {
        "parent_birth_date": "1971-01-01",
        "memories": DATED_FAMILY["memories.json"],
        "snapshots": DATED_FAMILY["snapshots.json"],
        **changes,
    }


def test_stand_in_gives_cards_up_to_that_age(new_run):
    """25살의 부모는 27살에 일어날 일을 모른다. 가까운 나이의 카드가 먼저 온다."""
    memories = [card("m_1", 23), card("m_2", 27), card("m_3", 25), card("m_4", 24)]
    run_dir = new_run(child_age=25, memories=memories)
    for step in BEFORE_SEARCH:
        run_folder.run_step(step, run_dir)
    step3_search_memories.stand_in(run_dir)
    found = run_folder.read(run_dir, "memories.json")
    assert [found_card.id for found_card in found.top_k] == ["m_3", "m_4", "m_1"]
    assert found.method.startswith("대역")


def test_stand_in_stops_at_the_answer_date(new_run):
    """스냅샷이 있으면 대역도 나이가 아니라 답장 시점(1997-09-09)까지만 넘긴다. 같은 26살의 IMF(11월)는 빠진다."""
    run_dir = new_run(child_age=26, **dated())
    for step in BEFORE_SEARCH:
        run_folder.run_step(step, run_dir)
    step3_search_memories.stand_in(run_dir)
    found = run_folder.read(run_dir, "memories.json")
    assert [found_card.id for found_card in found.top_k] == ["m_3", "m_2", "m_1"]  # m_6은 자녀에게 숨긴 카드
    assert "1997-09-09까지" in found.method


def test_without_memory_db_the_stand_in_runs(new_run):
    """기억 DB 주소가 없으면(테스트 기본) run이 NotConfigured를 내고, run_step은 대역을 돌린다."""
    run_dir = new_run()
    for step in BEFORE_SEARCH:
        run_folder.run_step(step, run_dir)
    result = run_folder.run_step(step3_search_memories, run_dir)
    assert (result.status, result.stand_in) == ("done", True)


@pytest.mark.memorydb
def test_run_searches_the_memory_db(memorydb, dated_family, runs_dir):
    """기억 DB가 있으면 진짜 검색이 돈다. 실직이 걱정이라는 편지여도 26살 엄마는 답장 시점 뒤의 카드를 꺼내지 않는다."""
    memorydb.sync(say=lambda *_: None)
    request = make_request(family_id="t09", child_age=26)
    run_dir = run_folder.create(request, materials_loader.load_family("t09"), letter_text="엄마, 회사에서 잘릴까 봐 무서워")
    for step in BEFORE_SEARCH:
        run_folder.run_step(step, run_dir)
    result = run_folder.run_step(step3_search_memories, run_dir)
    assert (result.status, result.stand_in) == ("done", False), result.message
    found = run_folder.read(run_dir, "memories.json")
    assert found.method.startswith("기억 DB")
    assert {found_card.id for found_card in found.top_k} == {"m_1", "m_2", "m_3"}
    assert all(found_card.score is not None for found_card in found.top_k)
