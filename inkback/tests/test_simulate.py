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
    """--dry는 4단계 지시서까지만 만들고 지시서를 보여 준다 (API 없음, 키 없어도 된다)."""
    assert simulate.main(["all", "--dry"]) == 0
    out = capsys.readouterr().out
    assert out.count("[페르소나]") == len(materials_loader.list_letters())
    assert "점검" not in out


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
    ],
)
def test_mistakes_stop_before_any_run(runs_dir, capsys, argv, message):
    with pytest.raises(SystemExit):
        simulate.main(argv)
    assert message in capsys.readouterr().err
    assert run_folder.list_runs() == []
