# (2026-12-04) @Jaehyun-Byun 답장이 지켜야 할 것(분량, 호칭, P.S. 질문, 금지어, 기억 카드)을 사람 대신 바로 확인하는 자동 점검입니다. sim과 studio가 같이 씁니다.

"""
답장 자동 점검

check(run_dir)  실행 폴더의 reply.json을 보고 점검 결과 목록을 돌려준다
line(results)   "○ 445자  ○ 호칭 시작  × 금지어 "카톡" 1번" 같은 한 줄로 만든다

눈에 바로 띄는 실수만 잡는다. 답장이 좋은지는 사람이 읽고 판단한다.
기준은 지시서(reply_prompts/reply_v1.txt)의 규칙과 맞춘다. 지시서의 규칙을 바꾸면 여기도 본다.
"""

from dataclasses import dataclass
from pathlib import Path

import run_folder

LENGTH = (400, 600)  # 본문 글자 수, 줄바꿈 빼고 (지시서 규칙 6)
CARDS = (2, 3)  # 꺼낸 기억 카드 수 (지시서 규칙 4). 넘긴 카드가 더 적으면 그만큼만


@dataclass
class Check:
    ok: bool
    label: str


def check(run_dir: Path) -> list[Check]:
    """reply.json을 주문서(금지어), 가족(호칭), 넘긴 기억 카드와 맞춰 본다."""
    request = run_folder.read(run_dir, "request.json")
    family = run_folder.read(run_dir, "family.json")
    memories = run_folder.read(run_dir, "memories.json")
    reply = run_folder.read(run_dir, "reply.json")
    body, ps = reply.body.strip(), reply.ps.strip()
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
