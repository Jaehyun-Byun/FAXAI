# (2026-11-29) @Jaehyun-Byun 뼈대와 단계 입출력 규칙, 실행 폴더 관리가 제대로 동작하는지 확인하는 테스트입니다.

import json

import config
import runs
from steps import ALL_STEPS


def test_folders_exist():
    for d in (config.PROMPTS_DIR, config.DATA_DIR, config.SAMPLES_DIR, config.OUT_DIR):
        assert d.is_dir(), d


def test_steps_in_order_and_chained():
    assert [s.STEP for s in ALL_STEPS] == list(range(1, 8))
    # 각 단계의 입력은 바로 앞 단계의 출력이어야 한다
    for prev, nxt in zip(ALL_STEPS, ALL_STEPS[1:]):
        assert nxt.INPUT == prev.OUTPUT, (prev.NAME, nxt.NAME)


def test_json_examples_are_valid():
    for s in ALL_STEPS:
        if s.EXAMPLE and s.OUTPUT.endswith(".json"):
            json.loads(s.EXAMPLE)


def test_run_folder_and_missing_input(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RUNS_DIR", tmp_path)
    run_dir = runs.new_run("letter.JPG", b"fake")
    assert runs.find(run_dir, "fax_in.*").name == "fax_in.jpg"
    # 2단계는 letter.json이 없으므로 실행하지 않고 알려 준다
    assert runs.run_step(ALL_STEPS[1], run_dir).status == "missing_input"
