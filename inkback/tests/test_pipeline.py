# (2026-12-04) @Jaehyun-Byun 엔진의 문(pipeline.py)이 단계를 차례로 돌리고, 빈자리는 대역으로 채우고, 멈출 곳에서 멈추고, 채워 둔 결과를 지키는지 확인하는 테스트입니다.

import pipeline
import runs
import schemas
from conftest import FAKE
from steps import generate, retrieve

DRAFT = schemas.Draft(body="민지야, 괜찮아.", ps="밥은 먹었니?", cited=[])


def statuses(results):
    return [(step.STEP, result.status) for step, result in results]


def test_fake_run_reaches_the_end(new_run):
    """가짜 모드면 API 키 없이 7단계까지 간다. 빈자리(3, 6, 7)는 대역이 채운다."""
    run_dir = new_run(settings=FAKE)
    assert statuses(pipeline.run(run_dir)) == [(n, "done") for n in range(1, 8)]
    log = runs.read(run_dir, "run.json")
    assert [key for key, entry in log.steps.items() if entry.stand_in] == ["3", "6", "7"]
    assert runs.read(run_dir, "reply.json").body == generate.EXAMPLE["body"]
    assert (run_dir / "reply.md").exists() and not (run_dir / "letter.png").exists()
    assert pipeline.run(run_dir) == []  # 다 있으니 다시 돌릴 것이 없다 (7단계는 run.json의 reply.md로 안다)


def test_real_run_stops_without_key(new_run):
    assert statuses(pipeline.run(new_run())) == [(1, "done"), (2, "done"), (3, "done"), (4, "done"), (5, "error")]


def test_until_stops_before_the_api(new_run):
    assert statuses(pipeline.run(new_run(), until=4)) == [(1, "done"), (2, "done"), (3, "done"), (4, "done")]


def test_filled_steps_are_kept(new_run, fake_claude):
    """'예시로 채우기'로 채운 3단계는 그대로 두고 다음 단계로 간다."""
    run_dir = new_run()
    runs.write(run_dir, "memories.json", retrieve.EXAMPLE)
    fake_claude.answer(DRAFT)
    assert statuses(pipeline.run(run_dir, until=5)) == [(1, "done"), (2, "done"), (4, "done"), (5, "done")]


def test_redo_makes_again(new_run):
    run_dir = new_run()
    pipeline.run(run_dir, until=2)
    assert statuses(pipeline.run(run_dir, until=2)) == []  # 이미 다 있어서 돌릴 것이 없다
    assert statuses(pipeline.run(run_dir, until=2, redo=2)) == [(2, "done")]


def test_command_line(new_run, capsys):
    run_dir = new_run()
    assert pipeline.main([str(run_dir), "--until", "4"]) == 0
    assert pipeline.main([str(run_dir)]) == 1  # 키가 없어 5단계에서 멈춘다
    out = capsys.readouterr().out
    assert "[2/7] Persona 판정: persona.json 생성" in out
    assert "[3/7] 기억 검색: memories.json 생성 (대역: " in out
    assert "API 키가 없다" in out
    assert "여기서 멈췄다." in out
