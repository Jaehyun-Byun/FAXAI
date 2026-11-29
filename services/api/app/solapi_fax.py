# (2026-11-30) @Gomchiiii 웹앱의 SOLAPI 실발송·설정 상태·서명 검증 수신 웹훅을 제공하는 FastAPI 라우터 파일입니다.

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, status
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app import fax
from app.solapi import (
    MAX_FAX_FILE_SIZE,
    SolapiApiError,
    SolapiClient,
    SolapiConfigurationError,
    SolapiSettings,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
RECEIVED_FAX_DIRECTORY = PROJECT_ROOT / "data" / "faxes" / "incoming"
WEBHOOK_TOLERANCE_SECONDS = 300

router = APIRouter(prefix="/fax", tags=["solapi-fax"])


class SolapiConfigurationResponse(BaseModel):
    api_key_configured: bool
    api_secret_configured: bool
    fax_number_configured: bool
    webhook_secret_configured: bool
    webhook_path: str


class SolapiFaxSendResponse(BaseModel):
    event: fax.FaxEventResponse
    provider_group_id: str
    provider_message_id: str


class SolapiWebhookResponse(BaseModel):
    accepted: int


def verify_solapi_webhook_signature(
    secret: str,
    signature_header: str,
    raw_body: bytes,
    *,
    now: float | None = None,
) -> bool:
    parts: dict[str, str] = {}
    for item in signature_header.split(","):
        key, separator, value = item.partition("=")
        if separator:
            parts[key.strip()] = value.strip()

    try:
        timestamp = int(parts.get("t", ""))
    except ValueError:
        return False
    current_time = now if now is not None else time.time()
    if abs(current_time - timestamp) > WEBHOOK_TOLERANCE_SECONDS:
        return False

    signing_key = hashlib.sha1(secret.encode("utf-8")).hexdigest().encode("ascii")
    expected = hmac.new(
        signing_key,
        f"{timestamp}.".encode("ascii") + raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, parts.get("v1", ""))


def parse_received_at(value: object) -> datetime:
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            pass
    return datetime.now(timezone.utc)


def download_received_fax(url: str, file_id: str) -> None:
    parsed_url = urlparse(url)
    if parsed_url.scheme != "https":
        return
    try:
        response = httpx.get(url, timeout=30.0, follow_redirects=True)
        response.raise_for_status()
        RECEIVED_FAX_DIRECTORY.mkdir(parents=True, exist_ok=True)
        destination = RECEIVED_FAX_DIRECTORY / f"{file_id}.pdf"
        destination.write_bytes(response.content)
        fax.update_fax_event_document_path(file_id, str(destination))
    except (httpx.HTTPError, OSError):
        return


def process_solapi_event(
    event: dict[str, object],
    background_tasks: BackgroundTasks,
) -> None:
    file_id = event.get("fileId")
    document_url = event.get("url")
    if isinstance(file_id, str) and isinstance(document_url, str):
        page_count = event.get("pageCount")
        page_label = f"{page_count}페이지" if isinstance(page_count, int) else "문서"
        sender_number = str(event.get("from", "알 수 없음"))
        created = fax.save_provider_fax_event(
            direction=fax.FaxDirection.incoming,
            remote_number=sender_number,
            text=f"수신 팩스 {page_label}",
            event_status="received",
            created_at=parse_received_at(event.get("dateReceived")),
            provider_file_id=file_id,
            document_url=document_url,
        )
        if created:
            background_tasks.add_task(download_received_fax, document_url, file_id)
        return

    message_id = event.get("messageId")
    if event.get("type") == "FAX" and isinstance(message_id, str):
        status_code = str(event.get("statusCode", ""))
        event_status = {
            "4000": "sent",
            "5000": "failed",
        }.get(status_code, "processing")
        fax.update_fax_event_status(message_id, event_status)


@router.get("/solapi/status", response_model=SolapiConfigurationResponse)
def get_solapi_configuration_status() -> SolapiConfigurationResponse:
    return SolapiConfigurationResponse(
        api_key_configured=bool(os.getenv("SOLAPI_API_KEY", "").strip()),
        api_secret_configured=bool(os.getenv("SOLAPI_API_SECRET", "").strip()),
        fax_number_configured=bool(os.getenv("SOLAPI_FAX_NUMBER", "").strip()),
        webhook_secret_configured=bool(
            os.getenv("SOLAPI_WEBHOOK_SECRET", "").strip()
        ),
        webhook_path="/fax/webhooks/solapi",
    )


@router.post(
    "/send",
    response_model=SolapiFaxSendResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_solapi_fax(
    request: Request,
    recipient_number: str = Query(min_length=3, max_length=30),
    file_name: str = Query(min_length=1, max_length=255),
) -> SolapiFaxSendResponse:
    try:
        normalized_recipient = fax.validate_fax_number(recipient_number)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    document = await request.body()
    if not document:
        raise HTTPException(status_code=422, detail="발송할 문서가 비어 있습니다.")
    if len(document) > MAX_FAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="팩스 문서는 20MB 이하여야 합니다.")

    try:
        settings = SolapiSettings.from_environment()
    except SolapiConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    request_id = uuid.uuid4().hex

    def send() -> object:
        with SolapiClient(settings) as client:
            return client.send_fax(
                normalized_recipient,
                document,
                file_name,
                request_id=request_id,
            )

    try:
        result = await run_in_threadpool(send)
    except (SolapiApiError, ValueError) as error:
        fax.save_fax_event(
            direction=fax.FaxDirection.outgoing,
            remote_number=normalized_recipient,
            text=file_name,
            event_status="failed",
            created_at=datetime.now(timezone.utc),
        )
        raise HTTPException(status_code=502, detail=str(error)) from error

    created_at = datetime.now(timezone.utc)
    event_id = fax.save_fax_event(
        direction=fax.FaxDirection.outgoing,
        remote_number=normalized_recipient,
        text=file_name,
        event_status="queued",
        created_at=created_at,
        provider_message_id=result.message_id,
        provider_group_id=result.group_id,
        provider_file_id=result.file_id,
    )
    event = fax.get_fax_event(event_id)
    if event is None:
        raise HTTPException(status_code=500, detail="팩스 이벤트를 저장하지 못했습니다.")
    return SolapiFaxSendResponse(
        event=event,
        provider_group_id=result.group_id,
        provider_message_id=result.message_id,
    )


@router.post(
    "/webhooks/solapi",
    response_model=SolapiWebhookResponse,
)
async def receive_solapi_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> SolapiWebhookResponse:
    webhook_secret = os.getenv("SOLAPI_WEBHOOK_SECRET", "").strip()
    if not webhook_secret:
        raise HTTPException(
            status_code=503,
            detail="SOLAPI_WEBHOOK_SECRET이 설정되지 않았습니다.",
        )

    raw_body = await request.body()
    signature_header = request.headers.get("X-Solapi-Signature", "")
    if not verify_solapi_webhook_signature(
        webhook_secret,
        signature_header,
        raw_body,
    ):
        raise HTTPException(status_code=401, detail="웹훅 서명이 올바르지 않습니다.")

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as error:
        raise HTTPException(status_code=400, detail="웹훅 JSON이 올바르지 않습니다.") from error
    if not isinstance(payload, list):
        raise HTTPException(status_code=400, detail="웹훅 본문은 배열이어야 합니다.")

    accepted = 0
    for event in payload:
        if isinstance(event, dict):
            process_solapi_event(event, background_tasks)
            accepted += 1
    return SolapiWebhookResponse(accepted=accepted)
