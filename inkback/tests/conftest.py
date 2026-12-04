# (2026-11-29) @Jaehyun-Byun 테스트가 inkback 폴더의 모듈을 찾게 하고, 여러 테스트가 같이 쓰는 시험 재료(가족, 실행 폴더, 가짜 Claude)를 만드는 파일입니다.

import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import claude_api  # noqa: E402
import run_folder  # noqa: E402
import data_shapes  # noqa: E402

# .env에 무엇이 있든 테스트는 같은 설정으로 돈다
SETTINGS = data_shapes.Settings(reply_prompt="reply_v1.txt", effort="high")
FAKE = SETTINGS.model_copy(update={"fake": True})  # 가짜 모드: Claude 대신 단계의 예시 답
LETTER_TEXT = "엄마, 나 요즘 취업 때문에 잠이 안 와."
CARD = {"id": "m_017", "age": 25, "event": "은행 원서 6번 탈락", "feeling": "막막함"}


def make_family(**changes) -> data_shapes.Family:
    """시험용 가족: 1970년생 김영희(엄마)와 딸 민지. 칸을 바꿔 여러 경우를 만든다."""
    data = {
        "family_id": "t01",
        "parent_name": "김영희",
        "relation": "엄마",
        "parent_birth_date": "1970-05-01",
        "death_age": None,
        "child_name": "민지",
        "life": [{"age_from": 23, "age_to": 27, "place": "신림동 자취방", "doing": "은행 취업 준비"}],
        "voice": {"address": "민지야", "endings": ["~했지", "~거든"], "samples": ["밥은 꼭 챙겨 먹어."]},
        "memories": [CARD],
    }
    return data_shapes.Family.model_validate({**data, **changes})


def make_request(**changes) -> data_shapes.Request:
    """시험용 주문서: t01 가족의 25살 자녀가 2026-12-04에 보낸 편지."""
    data = {"family_id": "t01", "child_age": 25, "sent_on": date(2026, 12, 4), "source": "test", "settings": SETTINGS}
    return data_shapes.Request.model_validate({**data, **changes})


@pytest.fixture(autouse=True)
def no_real_api_key(monkeypatch):
    """어떤 테스트도 진짜 API를 부르지 않게 .env의 키를 뺀다. 가짜 Claude가 필요하면 fake_claude를 쓴다."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def runs_dir(tmp_path, monkeypatch):
    """실행 폴더가 out/runs 대신 임시 폴더에 생기게 한다."""
    monkeypatch.setattr(run_folder, "RUNS_DIR", tmp_path / "runs")
    return tmp_path / "runs"


@pytest.fixture
def new_run(runs_dir):
    """주문서, 가족 사본, 글 편지를 넣은 새 실행 폴더를 만드는 함수.

    new_run(child_age=30, death_age=58)  주문서의 자녀 나이, 가족의 떠난 나이처럼 칸을 바꿔 부른다
    """

    def make(*, child_age=25, letter_text=LETTER_TEXT, settings=SETTINGS, **family_changes):
        request = make_request(child_age=child_age, settings=settings)
        return run_folder.create(request, make_family(**family_changes), letter_text=letter_text)

    return make


class FakeClaude:
    """진짜 Claude 대신 정해 둔 답을 돌려주고, 받은 요청을 모두 적어 둔다."""

    def __init__(self):
        self.requests: list[dict] = []
        self.answers: list = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))

    def answer(self, parsed=None, *, stop_reason="end_turn", tokens=(1000, 300), model="claude-opus-5-5"):
        """다음 호출에 돌려줄 답을 정한다."""
        self.answers.append(
            SimpleNamespace(
                stop_reason=stop_reason,
                stop_details=SimpleNamespace(category=None) if stop_reason == "refusal" else None,
                parsed_output=parsed,
                model=model,
                usage=SimpleNamespace(input_tokens=tokens[0], output_tokens=tokens[1]),
            )
        )

    def _parse(self, **request):
        self.requests.append(request)
        return self.answers.pop(0)


@pytest.fixture
def fake_claude(monkeypatch):
    """claude.py가 진짜 API 대신 FakeClaude를 부르게 한다 (API 키도 가짜로 넣는다)."""
    fake = FakeClaude()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(claude_api.anthropic, "Anthropic", lambda: fake)
    return fake
