# (2026-11-30) @Gomchiiii 명시적 확인값과 수신번호를 받아 한 페이지 테스트 PDF를 SOLAPI로 실제 발송하는 운영 점검 스크립트입니다.

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv


API_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = API_ROOT.parents[1]
sys.path.insert(0, str(API_ROOT))

from app.solapi import SolapiClient, SolapiSettings
from scripts.validate_solapi_fax_sender import build_validation_pdf


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipient", required=True)
    parser.add_argument("--confirm", required=True)
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    if arguments.confirm != "SEND_ONE_PAGE_TEST_FAX":
        print("confirmation=invalid")
        return 2

    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv(PROJECT_ROOT / "solapi.env", override=False)
    settings = SolapiSettings.from_environment()
    request_id = f"faxai-live-test-{uuid.uuid4().hex}"
    document = build_validation_pdf(
        "FAXAI LIVE FAX TEST - NO ACTION REQUIRED - 2026-11-30"
    )

    with SolapiClient(settings) as client:
        result = client.send_fax(
            arguments.recipient,
            document,
            "faxai-live-test-2026-11-30.pdf",
            request_id=request_id,
        )

    print("fax_submission=accepted")
    print(f"recipient={arguments.recipient}")
    print(f"group_id={result.group_id}")
    print(f"message_id={result.message_id}")
    print(f"provider_status={result.status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
