# (2026-11-29) @Jaehyun-Byun 5단계 답장 생성: 지시문대로 부모의 말투로 답장을 쓴다. 개발 1단계에서 구현합니다.

"""
5. 답장 생성

하는 일: 지시문대로 부모의 말투로 답장을 쓴다
도구:    Claude API (구조화 출력으로 body, ps, cited JSON을 보장)
받는 것: 실행 폴더의 prompt.txt
만드는 것: 실행 폴더의 draft.json
"""

import json
from pathlib import Path

import anthropic
from pydantic import BaseModel, Field

import config

STEP = 5
NAME = "답장 생성"
DOES = "지시문대로 부모의 말투로 답장을 쓴다"
TOOL = "Claude API"
INPUT = "prompt.txt"
OUTPUT = "draft.json"
PHASE = 1  # 개발 몇 단계에서 만드는지

# 앞 단계가 아직 없을 때 화면에서 "예시로 채우기"에 쓰는 결과 예시
EXAMPLE = '''{
  "body": "민지야, 나도 그해 원서를 여섯 번 떨어졌어. 은행 앞 분식집에서 혼자 울었던 것 같아...",
  "ps": "그때 뭘로 버텼는지 지금의 엄마한테 물어봐",
  "cited": [
    "m_017"
  ]
}'''


class Draft(BaseModel):
    """Claude가 돌려줄 답장 초안의 모양. 이 모양을 벗어난 답은 API가 막는다."""

    body: str = Field(description="편지 본문. 머리말, 서명, P.S. 제외")
    ps: str = Field(description="P.S. 질문 한 문장")
    cited: list[str] = Field(description="본문에서 꺼낸 기억 카드 id 목록")


def run(run_dir: Path) -> Path:
    """run_dir 안의 INPUT 파일을 읽어 OUTPUT 파일을 만들고, 그 경로를 돌려준다."""
    if not config.has_api_key():
        raise RuntimeError("API 키가 없다. inkback\\.env의 ANTHROPIC_API_KEY에 키를 넣는다")

    prompt = (run_dir / INPUT).read_text(encoding="utf-8")
    draft = write_reply(prompt)

    out = run_dir / OUTPUT
    out.write_text(json.dumps(draft.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def write_reply(prompt: str) -> Draft:
    """조립된 지시문을 system으로 보내고, 답장 초안을 Draft 모양으로 받는다."""
    client = anthropic.Anthropic()
    response = client.beta.messages.parse(
        model=config.GENERATE_MODEL,
        max_tokens=16000,
        system=prompt,
        messages=[{"role": "user", "content": "[자녀 편지]에 답장을 써 줘."}],
        output_format=Draft,
        output_config={"effort": config.GENERATE_EFFORT},
        # 안전 분류기가 드물게 거절하면, 서버가 같은 요청을 대체 모델로 다시 돌린다
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )

    if response.stop_reason == "refusal":
        category = response.stop_details.category if response.stop_details else None
        raise RuntimeError(f"Claude가 답장 쓰기를 거절했다 (분류: {category}). 편지나 지시문을 확인한다")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("답장이 길이 제한(max_tokens)에서 잘렸다")
    if response.parsed_output is None:
        raise RuntimeError("답장을 JSON으로 읽지 못했다")
    return response.parsed_output
