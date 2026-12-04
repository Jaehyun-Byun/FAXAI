# (2026-12-04) @Jaehyun-Byun 시뮬레이터(simulate.py)가 시험 편지와 직접 쓴 편지를 끝까지 돌려 편지 모양으로 보여 주고, 돈이 드는 실수는 시작 전에 막는지 확인하는 테스트입니다.

import pytest

import materials_loader
import run_folder
import simulate


def test_one_letter_in_fake_mode(runs_dir, capsys):
    """가짜 전체 흐름: s01 편지가 API 없이 끝까지 가고, 편지, 점검, 기록, 저장 위치가 나온다."""
    assert simulate.main(["s01", "--fake"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("━━ s01_")
    for head in ("\nP.S. ", "\n점검  ", "\n기록  ", "\n저장  "):
        assert head in out, head
    assert "가짜 모드" in out
    run_dir = run_folder.list_runs()[0]
    assert run_folder.read(run_dir, "request.json").source == "sim"
    assert (run_dir / "reply.md").exists()


def test_dry_shows_the_prompt(runs_dir, capsys):
    """--dry는 4단계 지시서까지만 만들고 지시서를 보여 준다 (글 편지는 API 없음, 키 없어도 된다)."""
    assert simulate.main(["s01", "s02", "--dry"]) == 0
    out = capsys.readouterr().out
    assert out.count("[페르소나]") == 2
    assert "점검" not in out


def test_photo_letter_read_only(runs_dir, capsys):
    """--photo --read: 사진 편지를 1단계까지만 읽고, 읽은 글과 정답 비교를 보여 준다 (가짜 모드)."""
    assert simulate.main(["s05", "--photo", "--read", "--fake"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("━━ s05_사진 [사진] → ")
    for head in ("\n읽은 글  fax_in.jpg", "\n  │ 엄마에게,", "\n읽기 어려운 곳  없음", "\n정답과 비교  글자 100% 같다", "\n기록  ", "\n저장  "):
        assert head in out, head
    assert "가짜 모드" in out
    run_dir = run_folder.list_runs()[0]
    assert (run_dir / "fax_in.jpg").exists()
    assert not (run_dir / "persona.json").exists()
    assert run_folder.read(run_dir, "letter.json").method == "ocr"


def test_photo_letter_to_the_end(runs_dir, capsys):
    """--photo만 주면 사진을 읽고 답장까지 간다. 사진을 얼마나 잘 읽었는지 한 줄이 붙는다."""
    assert simulate.main(["s05", "--photo", "--fake"]) == 0
    out = capsys.readouterr().out
    assert "\nP.S. " in out and "\n사진  읽기 어려운 곳 없음, 정답과 글자 100% 같다" in out


def test_reading_is_compared_with_the_answer():
    score, diffs = simulate.compare_reading("엄마, 나 요즘\n감이 안 와", "엄마, 나 요즘 잠이 안 와.")
    assert score == 85
    assert diffs == ['정답 "잠" → 읽은 글 "감"', '정답 "." → 읽은 글 (빠짐)']


def test_typed_letter(runs_dir, capsys):
    family_id = materials_loader.list_families()[0]
    assert simulate.main(["엄마,", "나", "이사했어.", "--family", family_id, "--age", "30", "--fake"]) == 0
    run_dir = run_folder.list_runs()[0]
    assert run_folder.read(run_dir, "letter_in.txt") == "엄마, 나 이사했어.\n"
    assert run_folder.read(run_dir, "request.json").child_age == 30


@pytest.mark.parametrize(
    "argv, message",
    [
        (["s01"], "API 키가 없다"),  # 진짜 모드인데 키가 없으면 실행 폴더를 만들기 전에 멈춘다
        (["s99", "--fake"], "시험 편지 s99"),
        (["s01", "--fake", "--prompt", "v99"], "reply_v99.txt"),
        (["s05", "--photo", "--dry"], "사진 편지는 1단계에서 Claude가 읽으므로"),  # 사진은 --dry여도 Claude를 부른다
        (["s01", "--photo", "--fake"], "s01_취업에는 사진이 없다"),
        (["엄마", "--family", "p01", "--photo", "--fake"], "--photo는 시험 편지에만"),
    ],
)
def test_mistakes_stop_before_any_run(runs_dir, capsys, argv, message):
    with pytest.raises(SystemExit):
        simulate.main(argv)
    assert message in capsys.readouterr().err
    assert run_folder.list_runs() == []
