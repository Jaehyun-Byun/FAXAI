# (2026-11-29) @Jaehyun-Byun 편지 사진을 올려 7단계를 하나씩 실행하고 결과 파일을 보고 고칠 수 있는 개발용 테스트 화면입니다. 실행: python -m streamlit run studio.py

import json
from pathlib import Path

import streamlit as st

import config
import runs
from steps import ALL_STEPS

TEXT_TYPES = {".json", ".txt"}
IMAGE_TYPES = {".png", ".jpg", ".jpeg"}
BADGE = {
    "done": ":green-background[완료]",
    "waiting": ":gray-background[대기]",
    "not_built": ":orange-background[미구현]",
}

st.set_page_config(page_title="inkback studio", page_icon="✉", layout="wide")


# ---------------- 사이드바: 새 실행, 실행 고르기 ----------------
with st.sidebar:
    st.header("inkback studio")
    st.caption("편지 사진을 올리고 단계를 하나씩 실행해 본다.")

    upload = st.file_uploader("편지 사진 (jpg, png)", type=["jpg", "jpeg", "png"])
    if upload is not None and st.button("이 사진으로 새 실행 만들기", type="primary", width="stretch"):
        new_dir = runs.new_run(upload.name, upload.getvalue())
        st.session_state["run"] = new_dir.name
        st.rerun()

    st.divider()
    all_runs = runs.list_runs()
    if all_runs:
        names = [d.name for d in all_runs]
        current = st.session_state.get("run", names[0])
        idx = names.index(current) if current in names else 0
        st.session_state["run"] = st.selectbox("실행 기록", names, index=idx)
    st.caption(f"모델: {config.GENERATE_MODEL} / 검증: {config.VERIFY_MODEL}")
    if not config.has_api_key():
        st.warning("API 키가 없다. inkback\\.env에 넣어야 AI 단계가 돈다.")


if "run" not in st.session_state:
    st.title("inkback studio")
    st.info("왼쪽에서 편지 사진을 올리고 '새 실행 만들기'를 누른다.")
    st.stop()

run_dir = runs.RUNS_DIR / st.session_state["run"]


def step_status(step) -> str:
    if runs.find(run_dir, step.OUTPUT):
        return "done"
    return "not_built" if _is_stub(step) else "waiting"


def _is_stub(step) -> bool:
    try:
        src = Path(step.__file__).read_text(encoding="utf-8")
    except OSError:
        return False
    return "raise NotImplementedError" in src


def show_result(step) -> None:
    """단계 결과 파일을 보여 주고, 텍스트면 바로 고쳐 저장할 수 있게 한다."""
    out = runs.find(run_dir, step.OUTPUT)
    if out is None:
        if step.EXAMPLE is not None and st.button("예시로 채우기", key=f"ex{step.STEP}",
                                                  help="이 단계가 아직 없을 때, 예시 결과를 넣어 다음 단계를 시험한다"):
            (run_dir / step.OUTPUT).write_text(step.EXAMPLE, encoding="utf-8")
            st.rerun()
        return

    if out.suffix in IMAGE_TYPES:
        st.image(str(out), width="stretch")
        return
    if out.suffix not in TEXT_TYPES:
        st.download_button(f"{out.name} 받기", out.read_bytes(), file_name=out.name, key=f"dl{step.STEP}")
        return

    text = st.text_area(out.name, out.read_text(encoding="utf-8"), height=260, key=f"ta{step.STEP}{out.stat().st_mtime}")
    c1, c2 = st.columns(2)
    if c1.button("고친 내용 저장", key=f"save{step.STEP}", width="stretch"):
        if out.suffix == ".json":
            try:
                json.loads(text)
            except json.JSONDecodeError as e:
                st.error(f"JSON 형식이 틀렸다: {e}")
                return
        out.write_text(text, encoding="utf-8")
        st.toast(f"{out.name} 저장")
        st.rerun()
    if c2.button("결과 지우기", key=f"del{step.STEP}", width="stretch"):
        out.unlink()
        st.rerun()


# ---------------- 본문 ----------------
st.title(f"실행 {run_dir.name}")
top_l, top_r = st.columns([1, 2])
with top_l:
    letter = runs.find(run_dir, "fax_in.*")
    if letter:
        st.image(str(letter), caption="받은 편지 (fax_in)", width="stretch")
with top_r:
    st.markdown("**진행 상황**")
    for step in ALL_STEPS:
        st.markdown(f"{step.STEP}. {step.NAME}  {BADGE[step_status(step)]}")
    st.caption(f"결과 파일 위치: {run_dir}")
    if st.button("1단계부터 끝까지 실행", type="primary"):
        for step in ALL_STEPS:
            if runs.find(run_dir, step.OUTPUT):
                continue
            result = runs.run_step(step, run_dir)
            if result.status != "done":
                st.session_state[f"msg{step.STEP}"] = result
                break
        st.rerun()

st.divider()

for step in ALL_STEPS:
    status = step_status(step)
    with st.container(border=True):
        head_l, head_r = st.columns([4, 1])
        head_l.subheader(f"{step.STEP}. {step.NAME}  {BADGE[status]}")
        head_l.caption(f"{step.DOES}  |  도구: {step.TOOL}  |  {step.INPUT} → {step.OUTPUT}"
                       + (f"  |  개발 {step.PHASE}단계에서 만든다" if status == "not_built" else ""))
        if head_r.button("이 단계 실행", key=f"run{step.STEP}", width="stretch"):
            st.session_state[f"msg{step.STEP}"] = runs.run_step(step, run_dir)
            st.rerun()

        msg = st.session_state.pop(f"msg{step.STEP}", None)
        if msg is not None:
            {"done": st.success, "not_built": st.warning,
             "missing_input": st.warning, "error": st.error}[msg.status](
                msg.message if msg.status != "error" else "오류가 났다")
            if msg.status == "error":
                st.code(msg.message)
        show_result(step)
