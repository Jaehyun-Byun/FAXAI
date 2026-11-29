# (2026-11-29) @Jaehyun-Byun 테스트가 inkback 폴더의 모듈(config, steps)을 찾을 수 있게 경로를 잡아 주는 파일입니다.

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
