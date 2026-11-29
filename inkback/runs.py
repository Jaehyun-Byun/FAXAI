# (2026-11-29) @Jaehyun-Byun 편지 한 통을 처리할 때마다 out/runs/ 아래에 실행 폴더를 만들고, 단계 실행과 결과 파일 찾기를 돕는 파일입니다.

import traceback
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import config

RUNS_DIR = config.OUT_DIR / "runs"


@dataclass
class StepResult:
    status: str  # "done" | "not_built" | "missing_input" | "error"
    message: str


def new_run(filename: str, data: bytes) -> Path:
    """업로드한 편지 사진을 fax_in.<확장자>로 저장한 새 실행 폴더를 만든다."""
    run_dir = RUNS_DIR / datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"fax_in{Path(filename).suffix.lower()}").write_bytes(data)
    return run_dir


def list_runs() -> list[Path]:
    """최근 실행이 먼저 오도록 실행 폴더 목록을 돌려준다."""
    if not RUNS_DIR.exists():
        return []
    return sorted((d for d in RUNS_DIR.iterdir() if d.is_dir()), reverse=True)


def find(run_dir: Path, pattern: str) -> Path | None:
    """실행 폴더에서 이름(또는 fax_in.* 같은 패턴)에 맞는 파일을 찾는다."""
    matches = sorted(run_dir.glob(pattern))
    return matches[0] if matches else None


def run_step(step, run_dir: Path) -> StepResult:
    """단계 하나를 실행하고, 결과를 사람이 읽을 수 있는 상태로 돌려준다."""
    if find(run_dir, step.INPUT) is None:
        return StepResult("missing_input", f"앞 단계 결과 {step.INPUT}이(가) 없다")
    try:
        out = step.run(run_dir)
        return StepResult("done", f"{Path(out).name} 생성")
    except NotImplementedError as e:
        return StepResult("not_built", str(e))
    except Exception:
        return StepResult("error", traceback.format_exc())
