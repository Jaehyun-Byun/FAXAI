# (2026-12-04) @Jaehyun-Byun 편지를 한 줄 명령으로 엔진에 넣고, 답장을 편지 모양과 자동 점검으로 보여 주는 시뮬레이터입니다. 실행: python simulate.py s01

"""
시뮬레이터: 한 줄로 돌리고 편지로 읽기 (inkback 폴더에서)

python simulate.py s01                 시험 편지 한 통 (sample_letters/의 s01)
python simulate.py s01 s03             여러 통
python simulate.py all                 sample_letters/ 전체
python simulate.py s01 --dry           4단계 지시서까지만 만들고 보여 준다 (무료, 바로)
python simulate.py s01 --fake          가짜 모드: Claude 대신 예시 답을 쓴다 (무료, 흐름 시험)
python simulate.py "엄마 나 잠이 안 와" --family p01 --age 25      직접 쓴 편지

더 고르기: --age 자녀 나이, --prompt 지시서 (v1 또는 reply_v1.txt), --effort 생각 깊이
실행 폴더는 out/runs/에 남는다. studio의 '단계 보기'에서 같은 실행을 열어 단계마다 볼 수 있다.
"""

import argparse
import sys
from datetime import date
from functools import partial
from pathlib import Path
from typing import get_args

import reply_checks
import config
import materials_loader
import run_engine
import run_folder
import data_shapes
from steps import ALL_STEPS, step7_render_handwriting
from steps import step2_decide_parent_age


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="편지를 엔진에 넣고 답장을 편지 모양으로 보여 준다")
    parser.add_argument("letters", nargs="+", metavar="편지", help="시험 편지 id(s01), all, 또는 --family와 함께 직접 쓴 편지")
    parser.add_argument("--family", metavar="ID", help="직접 쓴 편지를 받을 가족 (예: p01)")
    parser.add_argument("--age", type=int, metavar="N", help="자녀 나이 (시험 편지의 나이 대신)")
    parser.add_argument("--dry", action="store_true", help="4단계 지시서까지만 만든다 (API 없음)")
    parser.add_argument("--fake", action="store_true", help="가짜 모드: Claude 대신 예시 답을 쓴다 (API 없음)")
    parser.add_argument("--prompt", metavar="지시서", help="답장 지시서 (예: v1, reply_v1.txt)")
    parser.add_argument("--effort", choices=get_args(data_shapes.Effort), help="답장을 쓸 때 생각 깊이")
    args = parser.parse_args(argv)

    try:
        settings = _settings(args)
        if not (args.dry or args.fake or config.has_api_key()):
            raise ValueError("API 키가 없다. --fake(가짜 모드)나 --dry(지시서까지만)로 돌리거나, inkback\\.env에 키를 넣는다")
        jobs = _jobs(args, settings)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # 터미널이 못 쓰는 글자가 답장에 있어도 멈추지 않게
    stopped = []
    for label, make in jobs:
        run_dir = make()
        print(_header(label, run_dir), flush=True)
        results = run_engine.run(run_dir, until=4 if args.dry else None)
        report, finished = _report(run_dir, results, dry=args.dry)
        print(report + "\n", flush=True)
        if not finished:
            stopped.append(label)

    if len(jobs) > 1:
        print(f"{len(jobs)}통 중 {len(jobs) - len(stopped)}통 끝" + (f", 멈춤: {', '.join(stopped)}" if stopped else ""))
    return 1 if stopped else 0


def _settings(args) -> data_shapes.Settings:
    """명령줄의 --prompt, --effort, --fake를 실행 설정으로. 안 준 것은 .env의 기본값."""
    values = {"fake": args.fake}
    if args.prompt:
        name = args.prompt if args.prompt.endswith(".txt") else f"reply_{args.prompt}.txt"
        if not (config.REPLY_PROMPTS_DIR / name).is_file():
            have = ", ".join(path.name for path in sorted(config.REPLY_PROMPTS_DIR.glob("reply_*.txt")))
            raise ValueError(f"지시서 reply_prompts/{name}이(가) 없다 (있는 지시서: {have})")
        values["reply_prompt"] = name
    if args.effort:
        values["effort"] = args.effort
    return data_shapes.Settings(**values)


def _jobs(args, settings: data_shapes.Settings) -> list[tuple[str, partial]]:
    """돌릴 편지마다 (이름, 실행 폴더를 만드는 함수). 틀린 id는 아무것도 만들기 전에 알린다."""
    if args.family:
        family = materials_loader.load_family(args.family)
        age = args.age or family.child_age_on(date.today())
        if age is None:
            raise ValueError(f"가족 {args.family}의 자녀 생일이 없다. --age를 준다")
        request = data_shapes.Request(family_id=family.family_id, child_age=age, source="sim", settings=settings)
        return [("직접 쓴 편지", partial(run_folder.create, request, family, letter_text=" ".join(args.letters)))]

    paths = materials_loader.list_letters() if args.letters == ["all"] else [materials_loader.find_letter(key) for key in args.letters]
    letters = [materials_loader.load_letter(path) for path in paths]
    return [
        (path.stem, partial(materials_loader.start_run, letter, child_age=args.age, settings=settings, source="sim"))
        for path, letter in zip(paths, letters)
    ]


def _header(label: str, run_dir: Path) -> str:
    """━━ s01_취업 → p01 박선영 (1990년, 25살, 기억 모드)"""
    request = run_folder.read(run_dir, "request.json")
    family = run_folder.read(run_dir, "family.json")
    persona = step2_decide_parent_age.decide(family, request.child_age)
    who = f"{persona.year}년, {persona.parent_age}살, {persona.mode} 모드"
    return f"━━ {label} → {family.family_id} {family.parent_name} ({who})"


def _report(run_dir: Path, results: list, *, dry: bool) -> tuple[str, bool]:
    """답장(또는 지시서, 멈춘 까닭), 점검, 기록, 저장 위치를 묶는다. 끝까지 갔는지도 돌려준다."""
    stopped = next(((step, result) for step, result in results if result.status != "done"), None)
    lines = []
    if stopped:
        step, result = stopped
        why = (result.message.strip().splitlines() or ["까닭이 적히지 않았다"])[-1]
        lines.append(f"멈춤  [{step.STEP}/{len(ALL_STEPS)}] {step.NAME}: {why}")
        if result.status == "error":
            lines.append(result.message.rstrip())
    elif dry:
        lines.append(run_folder.read(run_dir, "prompt.txt").rstrip())
    else:
        lines += [step7_render_handwriting.compose(run_dir), "", "점검  " + reply_checks.line(reply_checks.check(run_dir))]
    lines += ["기록  " + run_folder.summary(run_dir), f"저장  {run_dir}"]
    return "\n".join(lines), stopped is None


if __name__ == "__main__":
    sys.exit(main())
