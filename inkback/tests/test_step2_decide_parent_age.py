# (2026-12-04) @Jaehyun-Byun 2단계 Persona 판정의 결정(같은 나이 규칙, 기억 모드와 가정 모드)을 못 박아 두는 테스트입니다.

import run_folder
from conftest import make_family
from steps import step2_decide_parent_age


def test_same_age_rule():
    """자녀가 25살이면, 1970년생 부모가 25살이던 1995년의 부모가 답한다."""
    result = step2_decide_parent_age.decide(make_family(), child_age=25)
    assert (result.parent_age, result.year, result.mode) == (25, 1995, "기억")


def test_if_alive_mode_starts_after_death_age():
    family = make_family(death_age=58)
    assert step2_decide_parent_age.decide(family, 58).mode == "기억"  # 떠난 그 나이까지는 실제 기억
    assert step2_decide_parent_age.decide(family, 59).mode == "가정"  # 그 뒤로는 살아 있었다면


def test_run_reads_request_and_family(new_run):
    run_dir = new_run(child_age=30)
    step2_decide_parent_age.run(run_dir)
    result = run_folder.read(run_dir, "persona.json")
    assert (result.family_id, result.child_name, result.child_age, result.year) == ("t01", "민지", 30, 2000)
