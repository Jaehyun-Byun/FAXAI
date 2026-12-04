# (2026-12-04) @Jaehyun-Byun 답장 자동 점검이 분량, 호칭, P.S. 질문, 금지어, 기억 카드를 바르게 잡는지 확인하는 테스트입니다.

import reply_checks
import run_folder
from conftest import CARD

GOOD = {"body": "민지야, " + "가" * 440, "ps": "너는 요즘 잠은 좀 자니?", "cited": ["m_017", "m_021"]}
MEMORIES = {"top_k": [CARD, {"id": "m_021", "age": 25, "event": "면접 날 비"}]}


def check(new_run, reply, avoid=()):
    run_dir = new_run()
    request = run_folder.read(run_dir, "request.json")
    run_folder.write(run_dir, "request.json", request.model_copy(update={"avoid": list(avoid)}))
    run_folder.write(run_dir, "memories.json", MEMORIES)
    run_folder.write(run_dir, "reply.json", reply)
    return reply_checks.check(run_dir)


def test_good_reply_passes(new_run):
    results = check(new_run, GOOD, avoid=["휴대폰"])
    assert all(result.ok for result in results), results
    assert reply_checks.line(results) == "○ 445자  ○ 호칭 시작  ○ P.S. 질문  ○ 금지어 없음  ○ 카드 2장"


def test_each_rule_catches(new_run):
    reply = {
        "body": "엄마는 카톡이 뭔지 몰라. 카톡?",
        "ps": "밥은 먹었어.",
        "cited": ["m_017", "m_099"],
    }
    line = reply_checks.line(check(new_run, reply, avoid=["카톡", "휴대폰"]))
    assert line == '× 18자 (400~600)  × "민지야"로 시작하지 않음  × P.S.가 질문이 아님  × 금지어 "카톡" 2번  × 넘기지 않은 카드 m_099'


def test_card_count_follows_the_rule(new_run):
    """지시서 규칙 4: 기억은 2~3개. 카드를 하나도 꺼내지 않거나 너무 많이 꺼내면 걸린다."""
    assert check(new_run, {**GOOD, "cited": []})[-1].label == "카드 0장 (2~3)"
    assert check(new_run, {**GOOD, "cited": ["m_017"]})[-1].ok is False
