# (2026-12-03) @Jaehyun-Byun 개발 1단계(4 Prompt 조립, 5 답장 생성)가 맞게 도는지 API를 부르지 않고 확인하는 테스트입니다.

import json
from types import SimpleNamespace

import pytest

from steps import build_prompt, generate, persona

LETTER = {"child": "민지", "child_age": 25, "text": "엄마, 나 요즘 취업 때문에 잠이 안 와."}
MEMORIES = {"top_k": [{"id": "m_017", "age": 25, "event": "은행 원서 6번 탈락", "feeling": "막막함"}]}


def make_parent(tmp_path, monkeypatch, **changes):
    """시험용 부모 데이터를 만들고, 2단계와 4단계가 그 파일을 읽게 한다."""
    parent = {
        "parent_id": "p_test",
        "name": "김영희",
        "relation": "엄마",
        "parent_birth": 1970,
        "death_age": None,
        "voice": {"address": "민지야", "endings": ["~했지", "~거든"], "samples": ["밥은 꼭 챙겨 먹어."]},
        "life": [{"age_from": 23, "age_to": 27, "place": "신림동 자취방", "doing": "은행 취업 준비"}],
    }
    parent.update(changes)
    path = tmp_path / "parent.json"
    path.write_text(json.dumps(parent, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(persona, "PARENT_FILE", path)


def make_run(tmp_path, memories=MEMORIES):
    """1~3단계 결과를 채운 실행 폴더를 만든다 (2단계 Persona는 실제로 돌린다)."""
    run_dir = tmp_path / "run"
    run_dir.mkdir(parents=True)
    (run_dir / "letter.json").write_text(json.dumps(LETTER, ensure_ascii=False), encoding="utf-8")
    persona.run(run_dir)
    (run_dir / "memories.json").write_text(json.dumps(memories, ensure_ascii=False), encoding="utf-8")
    return run_dir


def test_prompt_memory_mode(tmp_path, monkeypatch):
    make_parent(tmp_path, monkeypatch)
    text = build_prompt.run(make_run(tmp_path)).read_text(encoding="utf-8")

    for block in ("[페르소나]", "[말투]", "[기억 카드]", "[자녀 편지]", "[규칙]", "[출력 형식]"):
        assert block in text
    assert "너는 1995년, 25살의 김영희이다." in text  # 1970년생 + 25살
    assert "신림동 자취방, 은행 취업 준비 중." in text
    assert "예시) 밥은 꼭 챙겨 먹어." in text
    assert "[m_017] 25세, 은행 원서 6번 탈락, 막막함" in text
    assert LETTER["text"] in text
    assert "그 시절의 현재형" in text
    assert "P.S.에는 민지에게 묻는 질문 하나" in text
    assert "1995년 이후에 일어날 일은 모른다" in text
    assert "{{" not in text and "{%" not in text and "\n\n\n" not in text


def test_prompt_stays_in_that_era(tmp_path, monkeypatch):
    """답장은 그 시절의 부모가 그 시절에서 보낸다. 지금의 부모나 가족에게 물어보라는 말은 없어야 한다."""
    for death_age in (None, 58, 20):  # 살아 계심, 기억 모드에서 돌아가심, 가정 모드
        make_parent(tmp_path, monkeypatch, death_age=death_age)
        run_dir = make_run(tmp_path / str(death_age))
        text = build_prompt.run(run_dir).read_text(encoding="utf-8")
        assert "지금의 엄마" not in text
        assert "가족에게" not in text


def test_prompt_if_alive_mode(tmp_path, monkeypatch):
    make_parent(tmp_path, monkeypatch, death_age=20)  # 자녀 25살 > 사망 나이 20살
    text = build_prompt.run(make_run(tmp_path)).read_text(encoding="utf-8")

    assert "20살에 세상을 떠났다" in text
    assert '"(해석)"' in text


def test_prompt_without_cards(tmp_path, monkeypatch):
    make_parent(tmp_path, monkeypatch)
    text = build_prompt.run(make_run(tmp_path, memories={"top_k": []})).read_text(encoding="utf-8")

    assert "(이번 편지에 맞는 기억 카드가 없다)" in text


class FakeClient:
    """Claude 대신 정해 둔 응답을 돌려주고, 받은 요청을 기록한다."""

    def __init__(self, response):
        self.requests = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(parse=self._parse))
        self._response = response

    def _parse(self, **request):
        self.requests.append(request)
        return self._response


def use_fake_claude(monkeypatch, response):
    fake = FakeClient(response)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(generate.anthropic, "Anthropic", lambda: fake)
    return fake


def test_generate_writes_draft(tmp_path, monkeypatch):
    draft = generate.Draft(body="민지야, 나도 원서를 여섯 번 떨어졌어.", ps="너는 요즘 밥은 잘 챙겨 먹고 다니니?", cited=["m_017"])
    fake = use_fake_claude(monkeypatch, SimpleNamespace(stop_reason="end_turn", stop_details=None, parsed_output=draft))
    (tmp_path / "prompt.txt").write_text("[페르소나]\n...", encoding="utf-8")

    out = generate.run(tmp_path)

    assert json.loads(out.read_text(encoding="utf-8")) == draft.model_dump()
    request = fake.requests[0]
    assert request["system"] == "[페르소나]\n..."
    assert request["output_format"] is generate.Draft
    assert "temperature" not in request  # 지금 모델은 temperature를 받지 않는다


def test_generate_refusal_is_reported(tmp_path, monkeypatch):
    refusal = SimpleNamespace(stop_reason="refusal", stop_details=SimpleNamespace(category=None), parsed_output=None)
    use_fake_claude(monkeypatch, refusal)
    (tmp_path / "prompt.txt").write_text("...", encoding="utf-8")

    with pytest.raises(RuntimeError, match="거절"):
        generate.run(tmp_path)
    assert not (tmp_path / "draft.json").exists()


def test_generate_needs_api_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    (tmp_path / "prompt.txt").write_text("...", encoding="utf-8")

    with pytest.raises(RuntimeError, match="API 키"):
        generate.run(tmp_path)
