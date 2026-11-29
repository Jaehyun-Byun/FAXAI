<!-- (2026-11-30) @Gomchiiii SOLAPI 실팩스의 구조·권한·발송·수신·문제 해결 절차를 설명하는 운영 문서입니다. -->

# SOLAPI 팩스 연동

## 한눈에 보는 구조

```text
웹 팩스 발송 화면
  → FastAPI /fax/send
  → SOLAPI 문서 업로드
  → SOLAPI 팩스 발송
  → SINGLE-REPORT 웹훅으로 성공/실패 갱신

외부 팩스
  → SOLAPI 구독 수신번호
  → FAX-RECEIVE 웹훅
  → data/faxes/incoming 문서 저장
  → 웹 단말 상태 화면 표시
```

웹에서 발송 버튼을 누르기 전 확인창이 나오며, 확인 후에는 실제 요금이 발생할 수 있습니다. 자동 테스트는 외부 SOLAPI를 모킹하므로 실제 발송하지 않습니다.

## 환경변수

프로젝트 루트의 `.env`에 다음 값을 설정합니다. 기존 로컬 설정과의 호환을 위해 `solapi.env`도 읽지만, 실제 비밀값은 Git에 커밋하지 않습니다.

```env
SOLAPI_API_KEY=
SOLAPI_API_SECRET=
SOLAPI_FAX_NUMBER=
SOLAPI_WEBHOOK_SECRET=
```

설정 상태는 `GET /fax/solapi/status`에서 값 노출 없이 확인할 수 있습니다.

API Key는 다음 권한을 포함해 발급합니다. 권한이 빠진 기존 키는 SOLAPI 콘솔에서 필요한 권한을 선택해 다시 발급합니다.

- `message:read`
- `message:write`
- `message:send-fax`
- `storage:read`
- `storage:write`

팩스 발신에 사용하는 `SOLAPI_FAX_NUMBER`는 SOLAPI에 팩스 전용으로 등록된 번호여야 합니다. 다른 사업자의 모바일팩스 수신번호는 테스트 수신처로 사용할 수 있지만 이 값에 넣지 않습니다.

> 현재 확인된 제한: SOLAPI 웹팩스는 `050X` 대역으로 발송하지 않습니다. 따라서 모바일팩스 `0504` 번호는 수신 테스트 대상이 될 수 없습니다.

## 발송

가장 안전한 사용 방법은 웹앱의 **팩스 발송** 메뉴입니다.

1. API와 웹을 실행합니다.
2. <http://localhost:5173/fax/send>에 접속합니다.
3. 네 가지 설정 상태가 모두 `설정됨`인지 확인합니다.
4. `050X`가 아닌 실제 팩스 수신번호를 입력합니다.
5. 20MB 이하 문서를 선택합니다.
6. **실제 팩스 발송**을 누르고 최종 확인창에서 번호와 파일을 다시 확인합니다.
7. **단말 상태** 화면에서 `발송 접수 → 발송 중 → 발송 완료/실패`를 확인합니다.

지원 문서에는 PDF, TIF/TIFF, JPG, HWP, DOC/DOCX, XLS/XLSX, PPT/PPTX 등이 포함됩니다.

### API 직접 호출

`POST /fax/send`에 문서 원본을 요청 본문으로 전송합니다.

- Query `recipient_number`: 수신 팩스번호
- Query `file_name`: 확장자를 포함한 파일명
- Body: PDF 등 SOLAPI가 지원하는 팩스 문서의 바이너리

예시:

```powershell
Invoke-WebRequest `
  -Method Post `
  -Uri "http://127.0.0.1:8000/fax/send?recipient_number=0212345678&file_name=letter.pdf" `
  -ContentType "application/pdf" `
  -InFile ".\letter.pdf"
```

실제 요청은 과금될 수 있으므로 번호와 문서를 확인한 뒤 실행합니다.

SOLAPI 웹팩스는 `050X` 대역 수신번호를 지원하지 않습니다. 일반 지역번호 팩스 등 지원되는 번호가 필요합니다.

### 명령줄 실발송

운영 점검용 스크립트는 명시적 확인 문자열 없이는 실행되지 않습니다.

```powershell
cd services\api
..\..\.venv\Scripts\python.exe scripts\send_solapi_test_fax.py `
  --recipient 0212345678 `
  --confirm SEND_ONE_PAGE_TEST_FAX
cd ..\..
```

이 명령은 한 페이지 테스트 문서를 실제로 발송하므로 요금이 발생할 수 있습니다.

## 수신 웹훅

SOLAPI 콘솔에 다음 공개 HTTPS 주소를 등록합니다.

```text
https://<공개 도메인>/fax/webhooks/solapi
```

등록 이벤트:

- `FAX-RECEIVE`
- `SINGLE-REPORT`

웹훅의 `secret`에는 `.env`의 `SOLAPI_WEBHOOK_SECRET`과 동일한 값을 입력합니다. 서버는 `X-Solapi-Signature`를 검증하고, 동일한 수신 파일 이벤트는 한 번만 저장합니다. 수신 문서는 로컬 MVP에서 `data/faxes/incoming`에 내려받으며 이 디렉터리는 Git에서 제외됩니다.

로컬 주소 `127.0.0.1`은 SOLAPI가 호출할 수 없습니다. 수신 자동화를 사용하려면 배포된 공개 HTTPS 서버나 HTTPS 터널이 필요합니다. 공개 주소가 바뀌면 SOLAPI 웹훅 URL도 수정해야 합니다.

## 기존 수신함 동기화

웹훅 연결 전에 도착한 팩스나 웹훅을 놓친 팩스는 웹의 **단말 상태** 화면에서 **수신함 동기화**를 눌러 가져옵니다. 서버는 SOLAPI `GET /fax/v1/received-faxes`를 페이지 끝까지 조회하고 `fileId`를 기준으로 기존 기록과 중복 제거합니다.

동기화 API를 직접 호출하려면 다음 명령을 사용합니다.

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8000/fax/solapi/sync-inbox
```

새로 저장된 문서는 `data/faxes/incoming`에 다운로드되며 단말 상태 화면의 **수신 문서 열기**로 확인할 수 있습니다. SOLAPI가 TIFF로 제공한 수신 문서는 원본 `.tif`를 보존하면서 브라우저에서 열 수 있는 `.pdf`로 자동 변환합니다. 조회에는 API Key의 `message:read` 권한이 필요합니다.

## 상태와 오류 해석

| 상태·코드 | 의미 | 대응 |
| --- | --- | --- |
| `queued` | SOLAPI 접수 완료 | 최종 성공이 아니므로 기다립니다. |
| `processing` | 통신사 처리 중 | 단말 상태 화면의 다음 갱신을 기다립니다. |
| `sent`, `4000` | 최종 발송 성공 | 수신측에서 문서를 확인합니다. |
| `failed` | 최종 발송 실패 | SOLAPI 메시지 로그를 확인합니다. |
| `1011 / 050X` | 050 대역 미지원 | 일반 팩스번호로 변경합니다. |
| `3046 / 487` | 상대가 팩스 호출에 응답하지 않음 | 번호·수신 서비스 상태를 확인한 뒤 수동 재시도합니다. |
| `403` 권한 없음 | API 키 권한 부족 | 필요한 권한을 포함해 키를 다시 발급합니다. |
| `RequestTimeTooSkewed` | 기기 시간이 SOLAPI와 크게 다름 | 운영체제 시간 자동 동기화를 켭니다. |

실패 팩스는 자동 재시도하지 않습니다. 중복 과금을 피하기 위해 사용자가 실패 원인을 확인한 뒤 다시 발송합니다.

## 보안 원칙

- `SOLAPI_API_SECRET`과 `SOLAPI_WEBHOOK_SECRET`을 채팅, 소스코드, Git에 넣지 않습니다.
- `.env`와 `solapi.env`는 Git에서 제외됩니다.
- 웹훅은 원본 요청 바이트와 `X-Solapi-Signature`로 검증합니다.
- 수신 문서와 로컬 DB에는 개인정보가 포함될 수 있으므로 공개 저장소에 올리지 않습니다.
- API 키가 노출되면 SOLAPI 콘솔에서 즉시 폐기하고 다시 발급합니다.
