# (2026-12-04) @Jaehyun-Byun 7단계 손글씨 렌더가 답장을 편지 순서(본문, 서명, P.S.)로 놓고, 서명에 그해와 그 나이를 쓰는지 확인하는 테스트입니다.

import runs
from steps import persona, read_letter, render

REPLY = {"body": "민지야, 괜찮아.\n천천히 해.", "ps": "너는 요즘 잠은 좀 자니?", "cited": []}


def ready_run(new_run, **changes):
    """6단계까지 끝난 실행 폴더 (답장은 짧은 가짜)."""
    run_dir = new_run(**changes)
    for step in (read_letter, persona):
        runs.run_step(step, run_dir)
    runs.write(run_dir, "reply.json", REPLY)
    return run_dir


def test_letter_order_and_signature(new_run):
    """시험 가족은 1970년생 엄마. 자녀가 25살이면 1995년의 스물다섯 엄마가 쓴다."""
    text = render.compose(ready_run(new_run, child_age=25))
    assert text == "민지야, 괜찮아.\n천천히 해.\n\n1995년, 스물다섯의 엄마가\n\nP.S. 너는 요즘 잠은 좀 자니?"


def test_stand_in_writes_reply_md(new_run):
    run_dir = ready_run(new_run, child_age=60, relation="어머님")
    assert render.stand_in(run_dir).name == "reply.md"
    assert "2030년, 예순의 어머님이" in (run_dir / "reply.md").read_text(encoding="utf-8")
