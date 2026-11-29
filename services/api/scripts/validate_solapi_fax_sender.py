# (2026-11-30) @Gomchiiii 실제 발송 없이 SOLAPI 팩스 문서 업로드와 발신번호 유효성 검사 후 테스트 리소스를 정리하는 점검 스크립트입니다.

from __future__ import annotations

import os
import json
import sys
from pathlib import Path

from dotenv import load_dotenv


API_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = API_ROOT.parents[1]
sys.path.insert(0, str(API_ROOT))

from app.solapi import SolapiClient, SolapiSettings, normalize_solapi_number


def build_validation_pdf(
    message: str = "FAXAI sender validation",
) -> bytes:
    if not message.isascii() or "(" in message or ")" in message:
        raise ValueError("PDF 테스트 문구는 괄호 없는 ASCII 문자열이어야 합니다.")
    stream = (
        "BT /F1 18 Tf 72 720 Td (" + message + ") Tj ET"
    ).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        ),
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n"
        + stream
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    document = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, body in enumerate(objects, start=1):
        offsets.append(len(document))
        document.extend(f"{index} 0 obj\n".encode("ascii"))
        document.extend(body)
        document.extend(b"\nendobj\n")
    xref_offset = len(document)
    document.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    document.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        document.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    document.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(document)


def main() -> int:
    load_dotenv(PROJECT_ROOT / ".env")
    load_dotenv(PROJECT_ROOT / "solapi.env", override=False)
    settings = SolapiSettings.from_environment()
    test_recipient = os.getenv("FAXAI_TEST_RECIPIENT", "").strip()
    if not test_recipient:
        print("FAXAI_TEST_RECIPIENT 환경변수를 설정해 주세요.")
        return 2
    file_id: str | None = None
    group_id: str | None = None

    with SolapiClient(settings) as client:
        try:
            file_id = client.upload_fax(
                build_validation_pdf(),
                "faxai-sender-validation.pdf",
            )
            group = client._request(
                "POST",
                "/messages/v4/groups",
                json={
                    "strict": True,
                    "customFields": {"purpose": "sender-validation-only"},
                },
            )
            group_id = str(group["groupId"])
            added = client._request(
                "PUT",
                f"/messages/v4/groups/{group_id}/messages",
                json={
                    "messages": [
                        {
                            "to": normalize_solapi_number(test_recipient),
                            "from": normalize_solapi_number(settings.fax_number),
                            "type": "FAX",
                            "faxOptions": {"fileIds": [file_id]},
                            "customFields": {"purpose": "sender-validation-only"},
                        }
                    ]
                },
            )
            error_count = int(added.get("errorCount", 1))
            result_list = added.get("resultList", [])
            if error_count == 0 and result_list:
                result = result_list[0]
                print("sender_validation=accepted")
                print(f"status_code={result.get('statusCode', 'unknown')}")
                print("fax_sent=false")
                return 0
            print("sender_validation=rejected")
            print(
                "provider_result="
                + json.dumps(result_list, ensure_ascii=True, separators=(",", ":"))
            )
            print("fax_sent=false")
            return 1
        finally:
            if group_id:
                try:
                    client._request(
                        "DELETE",
                        f"/messages/v4/groups/{group_id}",
                    )
                except Exception:
                    print("cleanup_group=failed")
            if file_id:
                try:
                    client._request("DELETE", f"/storage/v1/files/{file_id}")
                except Exception:
                    print("cleanup_file=failed")


if __name__ == "__main__":
    raise SystemExit(main())
