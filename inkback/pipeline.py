# (2026-11-29) @Jaehyun-Byun 편지 사진 한 장을 받아 7단계를 순서대로 실행하는 명령줄 진입점입니다. 화면으로 보려면 studio.py를 씁니다.

import argparse
from pathlib import Path

import runs
from steps import ALL_STEPS


def main() -> None:
    parser = argparse.ArgumentParser(description="자녀 편지 사진을 부모의 답장으로 바꾼다")
    parser.add_argument("--letter", required=True, help="편지 사진 경로 (jpg, png)")
    args = parser.parse_args()

    letter = Path(args.letter)
    run_dir = runs.new_run(letter.name, letter.read_bytes())
    print(f"실행 폴더: {run_dir}")

    for step in ALL_STEPS:
        result = runs.run_step(step, run_dir)
        print(f"[{step.STEP}/7] {step.NAME}: {result.message}")
        if result.status != "done":
            print("여기서 멈춘다.")
            break


if __name__ == "__main__":
    main()
