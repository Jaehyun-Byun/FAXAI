# (2026-11-30) @Gomchiiii SOLAPI 인증·실발송 요청 구성·수신 웹훅 보안과 상태 갱신을 네트워크 없이 검증하는 파일입니다.

import base64
import hashlib
import hmac
import json
import sqlite3
import time

import pytest

import httpx
from fastapi.testclient import TestClient

from app import fax, solapi_fax
from app.main import app
from app.solapi import (
    SolapiClient,
    SolapiSendResult,
    SolapiSettings,
    build_authorization_header,
)


client = TestClient(app)


def test_build_authorization_header() -> None:
    header = build_authorization_header(
        "test-key",
        "test-secret",
        date_time="2026-11-30T00:00:00.000Z",
        salt="0123456789abcdef",
    )
    expected = hmac.new(
        b"test-secret",
        b"2026-11-30T00:00:00.000Z0123456789abcdef",
        hashlib.sha256,
    ).hexdigest()

    assert header == (
        "HMAC-SHA256 apiKey=test-key, date=2026-11-30T00:00:00.000Z, "
        f"salt=0123456789abcdef, signature={expected}"
    )


def test_upload_and_send_fax_without_real_network() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/storage/v1/files":
            return httpx.Response(200, json={"fileId": "F" * 32})
        if request.url.path == "/messages/v4/groups" and request.method == "POST":
            return httpx.Response(200, json={"groupId": "G" * 32})
        if request.url.path.endswith("/messages"):
            return httpx.Response(
                200,
                json={
                    "errorCount": 0,
                    "resultList": [{"messageId": "M" * 32}],
                },
            )
        if request.url.path.endswith("/send"):
            return httpx.Response(200, json={"status": "SENDING"})
        raise AssertionError(f"unexpected request: {request.method} {request.url}")

    http_client = httpx.Client(
        base_url="https://api.solapi.com",
        transport=httpx.MockTransport(handler),
    )
    provider = SolapiClient(
        SolapiSettings("key", "secret", "02-930-2266"),
        http_client=http_client,
    )

    result = provider.send_fax(
        "02-1234-5678",
        b"%PDF-test",
        "letter.pdf",
        request_id="request-1",
    )

    assert result.file_id == "F" * 32
    assert result.group_id == "G" * 32
    assert result.message_id == "M" * 32
    upload_payload = json.loads(requests[0].content)
    assert upload_payload["type"] == "FAX"
    assert base64.b64decode(upload_payload["file"]) == b"%PDF-test"
    message_payload = json.loads(requests[2].content)
    assert message_payload["messages"][0]["to"] == "0212345678"
    assert message_payload["messages"][0]["from"] == "029302266"
    assert all("HMAC-SHA256" in request.headers["Authorization"] for request in requests)


def test_reject_050_fax_recipient_before_network_request() -> None:
    def fail_on_request(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"network request should not occur: {request.url}")

    provider = SolapiClient(
        SolapiSettings("key", "secret", "030309322146"),
        http_client=httpx.Client(
            base_url="https://api.solapi.com",
            transport=httpx.MockTransport(fail_on_request),
        ),
    )

    with pytest.raises(ValueError, match="050X"):
        provider.send_fax(
            "0504-021-9447",
            b"%PDF-test",
            "letter.pdf",
        )


def make_signature(secret: str, body: bytes, timestamp: int) -> str:
    signing_key = hashlib.sha1(secret.encode()).hexdigest().encode()
    digest = hmac.new(
        signing_key,
        f"{timestamp}.".encode() + body,
        hashlib.sha256,
    ).hexdigest()
    return f"t={timestamp},v1={digest}"


def test_receive_fax_webhook_is_verified_and_idempotent(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(fax, "FAX_DATABASE_PATH", tmp_path / "fax.db")
    monkeypatch.setenv("SOLAPI_WEBHOOK_SECRET", "webhook-secret")
    monkeypatch.setattr(solapi_fax, "download_received_fax", lambda url, file_id: None)
    payload = [
        {
            "statusCode": "4000",
            "fileId": "ST01FZ230414025210521Z1IazzVahab",
            "url": "https://example.com/received.pdf",
            "from": "0212345678",
            "to": "030309351234",
            "pageCount": 2,
            "dateReceived": "2026-11-30T01:22:25.000Z",
        }
    ]
    body = json.dumps(payload, separators=(",", ":")).encode()
    timestamp = int(time.time())
    headers = {
        "Content-Type": "application/json",
        "X-Solapi-Signature": make_signature(
            "webhook-secret",
            body,
            timestamp,
        ),
    }

    first = client.post("/fax/webhooks/solapi", content=body, headers=headers)
    second = client.post("/fax/webhooks/solapi", content=body, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 200
    events = fax.list_fax_events()
    assert len(events) == 1
    assert events[0].direction == fax.FaxDirection.incoming
    assert events[0].provider_file_id == payload[0]["fileId"]


def test_real_send_endpoint_connects_document_to_provider_without_network(
    monkeypatch,
    tmp_path,
) -> None:
    monkeypatch.setattr(fax, "FAX_DATABASE_PATH", tmp_path / "fax.db")
    monkeypatch.setattr(
        solapi_fax.SolapiSettings,
        "from_environment",
        classmethod(lambda cls: SolapiSettings("key", "secret", "029302266")),
    )

    class FakeSolapiClient:
        def __init__(self, settings: SolapiSettings) -> None:
            self.settings = settings

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback) -> None:
            return None

        def send_fax(
            self,
            recipient_number: str,
            document: bytes,
            file_name: str,
            *,
            request_id: str,
        ) -> SolapiSendResult:
            assert recipient_number == "02-1234-5678"
            assert document == b"%PDF-real-send-test"
            assert file_name == "letter.pdf"
            assert request_id
            return SolapiSendResult(
                file_id="F" * 32,
                group_id="G" * 32,
                message_id="M" * 32,
                status="SENDING",
            )

    monkeypatch.setattr(solapi_fax, "SolapiClient", FakeSolapiClient)

    response = client.post(
        "/fax/send",
        params={
            "recipient_number": "02-1234-5678",
            "file_name": "letter.pdf",
        },
        content=b"%PDF-real-send-test",
        headers={"Content-Type": "application/pdf"},
    )

    assert response.status_code == 201
    assert response.json()["event"]["status"] == "queued"
    assert response.json()["provider_message_id"] == "M" * 32
    assert fax.list_fax_events()[0].provider_group_id == "G" * 32


def test_report_webhook_updates_outgoing_status(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(fax, "FAX_DATABASE_PATH", tmp_path / "fax.db")
    monkeypatch.setenv("SOLAPI_WEBHOOK_SECRET", "webhook-secret")
    fax.save_fax_event(
        direction=fax.FaxDirection.outgoing,
        remote_number="0212345678",
        text="letter.pdf",
        event_status="queued",
        created_at=solapi_fax.parse_received_at(None),
        provider_message_id="M" * 32,
    )
    payload = [
        {
            "messageId": "M" * 32,
            "groupId": "G" * 32,
            "type": "FAX",
            "statusCode": "4000",
        }
    ]
    body = json.dumps(payload, separators=(",", ":")).encode()
    timestamp = int(time.time())

    response = client.post(
        "/fax/webhooks/solapi",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Solapi-Signature": make_signature(
                "webhook-secret",
                body,
                timestamp,
            ),
        },
    )

    assert response.status_code == 200
    with sqlite3.connect(tmp_path / "fax.db") as connection:
        stored_status = connection.execute(
            "SELECT status FROM fax_event WHERE provider_message_id = ?",
            ("M" * 32,),
        ).fetchone()
    assert stored_status == ("sent",)


def test_reject_webhook_with_invalid_signature(monkeypatch) -> None:
    monkeypatch.setenv("SOLAPI_WEBHOOK_SECRET", "webhook-secret")
    response = client.post(
        "/fax/webhooks/solapi",
        content=b"[]",
        headers={"X-Solapi-Signature": "t=0,v1=invalid"},
    )
    assert response.status_code == 401
