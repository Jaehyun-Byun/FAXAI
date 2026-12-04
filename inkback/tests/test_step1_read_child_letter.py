# (2026-12-04) @Jaehyun-Byun 1단계 자녀 편지 읽기: 글 편지는 그대로 옮기고, 사진 편지는 개발 4단계 전까지 미구현으로 알리는지 확인하는 테스트입니다.

import run_folder
from conftest import make_family, make_request
from steps import step1_read_child_letter


def test_typed_letter_is_copied(new_run):
    run_dir = new_run(letter_text="  엄마, 안녕.\n잘 지내?  ")
    step1_read_child_letter.run(run_dir)
    letter = run_folder.read(run_dir, "letter.json")
    assert (letter.text, letter.method) == ("엄마, 안녕.\n잘 지내?", "typed")


def test_photo_letter_waits_for_phase_4(runs_dir):
    run_dir = run_folder.create(make_request(), make_family(), fax=("편지.jpg", b"fake"))
    result = run_folder.run_step(step1_read_child_letter, run_dir)
    assert result.status == "not_built"
    assert "4단계" in result.message
