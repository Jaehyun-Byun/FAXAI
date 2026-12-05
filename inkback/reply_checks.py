# (2026-12-04) @Jaehyun-Byun 답장이 지켜야 할 것(분량, 호칭, P.S. 질문, 금지어, 그 시절 말, 아는 사람, 기억 카드)을 사람 대신 바로 확인하는 자동 점검입니다. sim과 studio가 같이 씁니다.

"""
답장 자동 점검

check(run_dir)  실행 폴더의 reply.json을 보고 점검 결과 목록을 돌려준다
line(results)   "○ 445자  ○ 호칭 시작  × 금지어 "카톡" 1번" 같은 한 줄로 만든다

눈에 바로 띄는 실수만 잡는다. 답장이 좋은지는 사람이 읽고 판단한다.
기준은 답장 지시서의 규칙(prompting/rules_prompting.txt, 예전 것은 reply_v1.txt, reply_v2.txt)과 맞춘다.
지시서의 규칙(분량, 호칭, P.S., 카드 수)을 바꾸면 여기도 본다.

점검 순서
  분량       본문 400~600자 (줄바꿈 빼고)
  호칭       본문이 호칭("민지야")으로 시작하나
  P.S.       물음표로 끝나는 질문인가
  금지어      주문서의 avoid (시험 편지의 머리말에서 온다. 없으면 건너뛴다)
  그 시절 말  답장 시점에 아직 없던 말(Data_era/era_terms.json)이 없나
  아는 사람   답장 시점에 아직 만나지 않은 사람의 이름(people.json의 names)이 없나. 이름을 적어 둔 가족만
  검증 경고   6단계 근거 검증이 찾았지만 고치지 못한 것 (있을 때만)
  카드       꺼낸 기억 카드가 2~3장이고, 3단계가 넘긴 카드인가 (언제나 맨 끝)
"""

from dataclasses import dataclass
from pathlib import Path

import answer_moment
import run_folder

LENGTH = (400, 600)  # 본문 글자 수, 줄바꿈 빼고 (지시서 v1 규칙 6, v2 규칙 9)
CARDS = (2, 3)  # 꺼낸 기억 카드 수 (지시서 v1 규칙 4, v2 규칙 7). 넘긴 카드가 더 적으면 그만큼만


@dataclass
class Check:
    ok: bool
    label: str


def check(run_dir: Path) -> list[Check]:
    """reply.json을 주문서(금지어), 가족(호칭, 사람), 답장 시점, 넘긴 기억 카드와 맞춰 본다."""
    request = run_folder.read(run_dir, "request.json")
    family = run_folder.read(run_dir, "family.json")
    persona = run_folder.read(run_dir, "persona.json")
    memories = run_folder.read(run_dir, "memories.json")
    reply = run_folder.read(run_dir, "reply.json")
    body, ps = reply.body.strip(), reply.ps.strip()
    day = answer_moment.cutoff(persona)
    results = []

    size = len(body.replace("\n", ""))
    ok = LENGTH[0] <= size <= LENGTH[1]
    results.append(Check(ok, f"{size}자" if ok else f"{size}자 ({LENGTH[0]}~{LENGTH[1]})"))

    address = family.voice.address
    ok = body.startswith(address)
    results.append(Check(ok, "호칭 시작" if ok else f'"{address}"로 시작하지 않음'))

    ok = ps.endswith("?")
    results.append(Check(ok, "P.S. 질문" if ok else "P.S.가 질문이 아님"))

    if request.avoid:
        found = [(word, (body + ps).count(word)) for word in request.avoid]
        found = [f'금지어 "{word}" {count}번' for word, count in found if count]
        results.append(Check(not found, ", ".join(found) or "금지어 없음"))

    late = answer_moment.late_words(body + "\n" + ps, day)
    results.append(Check(not late, "그 시절 말" if not late else "그때 없던 말 " + ", ".join(word.quoted() for word in late)))

    if any(person.names for person in family.people):
        names = answer_moment.unknown_names(body + "\n" + ps, family, day)
        results.append(Check(not names, "아는 사람만" if not names else "아직 모르는 사람 " + ", ".join(f'"{name}"' for name in names)))

    if reply.warnings:
        results.append(Check(False, f"검증 경고 {len(reply.warnings)}개"))

    given = {card.id for card in memories.top_k}
    unknown = [card_id for card_id in reply.cited if card_id not in given]
    if unknown:
        results.append(Check(False, f"넘기지 않은 카드 {', '.join(unknown)}"))
    else:
        low, high = min(CARDS[0], len(given)), CARDS[1]
        ok = low <= len(reply.cited) <= high
        results.append(Check(ok, f"카드 {len(reply.cited)}장" + ("" if ok else f" ({low}~{high})")))
    return results


def line(results: list[Check]) -> str:
    """터미널에 보일 한 줄. ○는 통과, ×는 걸림 (윈도우 터미널 어디서나 보이는 기호)."""
    return "  ".join(f"{'○' if result.ok else '×'} {result.label}" for result in results)
