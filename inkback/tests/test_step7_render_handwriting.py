# (2026-12-04) @Jaehyun-Byun 7단계 손글씨 렌더가 답장을 편지 순서(본문, 서명, P.S.)로 놓고, 서명에 그해와 그 나이와 이름을 쓰는지 확인하는 테스트입니다.

import pytest

import run_folder
from steps import step2_decide_parent_age, step1_read_child_letter, step7_render_handwriting

REPLY = {"body": "민지야, 괜찮아.\n천천히 해.", "ps": "너는 요즘 잠은 좀 자니?", "cited": []}


def ready_run(new_run, **changes):
    """6단계까지 끝난 실행 폴더 (답장은 짧은 가짜)."""
    run_dir = new_run(**changes)
    for step in (step1_read_child_letter, step2_decide_parent_age):
        run_folder.run_step(step, run_dir)
    run_folder.write(run_dir, "reply.json", REPLY)
    return run_dir


def test_letter_order_and_signature(new_run):
    """시험 가족은 1970년생 김영희. 자녀가 25살이면 1995년의 스물다섯 영희가 쓴다. 자녀인 줄 모르므로 "엄마가"로 서명하지 않는다."""
    text = step7_render_handwriting.compose(ready_run(new_run, child_age=25))
    assert text == "민지야, 괜찮아.\n천천히 해.\n\n1995년, 스물다섯의 영희가\n\nP.S. 너는 요즘 잠은 좀 자니?"


@pytest.mark.parametrize(
    "full_name, signed",
    [("김미정", "미정이가"), ("박선영", "선영이가"), ("이수지", "수지가"), ("김영희", "영희가"), ("남궁민수", "남궁민수가"), ("윤", "윤이가")],
)
def test_signature_uses_given_name(full_name, signed):
    """세 글자 이름은 성을 떼고, 받침이 있으면 "이가", 없으면 "가"."""
    assert step7_render_handwriting._signed_name(full_name) == signed


def test_stand_in_writes_reply_md(new_run):
    run_dir = ready_run(new_run, child_age=60, relation="어머님")
    assert step7_render_handwriting.stand_in(run_dir).name == "reply.md"
    text = (run_dir / "reply.md").read_text(encoding="utf-8")
    assert "2030년, 예순의 영희가" in text and "어머님" not in text
