# (2026-11-29) @Jaehyun-Byun inkback 전체에서 쓰는 경로와 모델 설정을 한곳에 모은 파일입니다. 값은 .env에서 덮어쓸 수 있습니다.

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

# .env 파일이 있으면 그 안의 값을 환경 변수로 읽어 온다 (API 키 등).
# override=True: 셸에 이미 같은 이름의 (빈) 환경 변수가 있어도 .env 값을 우선한다.
load_dotenv(ROOT / ".env", override=True)

# 폴더 위치
PROMPTS_DIR = ROOT / "prompts"
DATA_DIR = ROOT / "data"
SAMPLES_DIR = ROOT / "samples"
OUT_DIR = ROOT / "out"

# 사용할 Claude 모델. .env에서 바꿀 수 있다.
# GENERATE: 편지 읽기, 답장 쓰기 / VERIFY: 근거 검증 (가볍고 싼 모델)
GENERATE_MODEL = os.getenv("INKBACK_GENERATE_MODEL", "claude-opus-5-5")
VERIFY_MODEL = os.getenv("INKBACK_VERIFY_MODEL", "claude-haiku-5-5")


def has_api_key() -> bool:
    """API 키가 설정되어 있는지 확인한다. 키 값 자체는 절대 출력하지 않는다."""
    return bool(os.getenv("ANTHROPIC_API_KEY"))
