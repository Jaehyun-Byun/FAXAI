<!-- (2026-11-30) @Gomchiiii FAXAI를 새 Windows 개발기기에 설치하고 비밀값·로컬 데이터를 안전하게 이전하는 절차를 설명합니다. -->

# 새 개발기기 설치 및 이전

이 문서는 저장소를 처음 받는 사람도 FAXAI를 실행하고 SOLAPI 팩스를 연결할 수 있도록 작성되었습니다. 명령은 Windows PowerShell 기준입니다.

## 1. Git으로 자동 전달되는 것

- React 웹앱 소스
- FastAPI 백엔드 소스
- SOLAPI 연동 코드
- 테스트와 운영 점검 스크립트
- 환경변수 이름만 적힌 `.env.example`

## 2. Git으로 전달되지 않는 것

- `solapi.env`, `.env`의 API Key와 Secret
- `.venv`, `node_modules`
- `data/*.db`의 가족·편지·팩스 기록
- `data/faxes/`의 수신 문서
- 빌드 결과 `dist`

비밀키와 개인정보를 보호하기 위한 의도적인 구성입니다.

## 3. 필수 프로그램 설치

- Git
- Node.js 22 이상
- npm
- Python 3.12를 설치할 수 있는 `uv`

설치 여부를 확인합니다.

```powershell
git --version
node --version
npm --version
uv --version
```

## 4. 저장소 설치

```powershell
git clone <저장소 주소>
cd FAXAI
npm.cmd install
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r services\api\requirements.txt
```

`node_modules`와 `.venv`는 이전 기기에서 복사하지 않고 새 기기에서 다시 설치합니다.

## 5. SOLAPI 설정 만들기

```powershell
Copy-Item .env.example solapi.env
```

`solapi.env`를 열어 다음 값을 입력합니다.

```env
SOLAPI_API_KEY=새 기기에서 사용할 API Key
SOLAPI_API_SECRET=API Secret
SOLAPI_FAX_NUMBER=SOLAPI에 구독·등록된 팩스 전용번호
SOLAPI_WEBHOOK_SECRET=웹훅 등록 시 사용한 랜덤 문자열
```

API Secret을 안전하게 이전할 수 없다면 기존 키를 옮기지 말고 SOLAPI 콘솔에서 새 키를 발급합니다. 필요한 권한은 다음과 같습니다.

- `message:read`
- `message:write`
- `message:send-fax`
- `storage:read`
- `storage:write`

새 웹훅 Secret이 필요하면 다음 명령으로 생성할 수 있습니다.

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Secret을 변경하면 SOLAPI에 등록한 웹훅 Secret도 같은 값으로 변경해야 합니다.

## 6. 실행

PowerShell 창 두 개를 엽니다.

첫 번째 창에서 API를 실행합니다.

```powershell
cd FAXAI
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir services\api
```

두 번째 창에서 웹을 실행합니다.

```powershell
cd FAXAI
npm.cmd run dev:web
```

브라우저에서 <http://localhost:5173>을 엽니다.

## 7. 설정 점검

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/fax/solapi/status
```

첫 번째 응답은 `status: ok`, 두 번째 응답의 네 가지 `configured` 값은 모두 `true`여야 합니다. 이 API는 실제 키 값을 표시하지 않습니다.

그다음 자동 테스트와 웹 빌드를 실행합니다. 자동 테스트는 실제 팩스를 발송하지 않습니다.

```powershell
cd services\api
..\..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
cd ..\..
npm.cmd run build:web
```

## 8. 로컬 데이터까지 옮길 때

기존 기록이 필요하지 않으면 이 단계는 생략합니다.

1. 이전 기기와 새 기기에서 API 서버를 모두 종료합니다.
2. 이전 기기의 `data` 폴더를 암호화된 USB나 안전한 전송 수단으로 복사합니다.
3. 새 기기 저장소의 `data` 폴더에 덮어씁니다.
4. API를 실행하고 대시보드·보관함·단말 상태를 확인합니다.

DB 파일을 서버 실행 중에 복사하면 기록이 불완전할 수 있습니다. `data` 폴더는 개인정보가 포함될 수 있으므로 Git이나 공개 클라우드 링크로 공유하지 않습니다.

## 9. 수신 웹훅 다시 연결하기

개발기기나 배포 주소가 바뀌면 SOLAPI 콘솔의 웹훅 URL도 확인합니다.

```text
https://<현재 공개 HTTPS 주소>/fax/webhooks/solapi
```

필요 이벤트:

- `FAX-RECEIVE`
- `SINGLE-REPORT`

로컬 개발 서버만 실행한 상태에서는 외부 SOLAPI가 `127.0.0.1`로 접근할 수 없습니다. 수신 자동화 테스트에는 공개 HTTPS 배포 주소 또는 HTTPS 터널이 필요합니다.

## 10. 실제 발송 전 체크리스트

- 발신번호가 SOLAPI 팩스 전용번호인가?
- 수신번호가 `050X` 대역이 아닌가?
- 문서가 맞고 20MB 이하인가?
- 테스트가 아니라면 개인정보 포함 여부를 확인했는가?
- 실제 과금에 동의했는가?

웹의 **팩스 발송** 화면은 최종 확인창 이후에만 실제 발송합니다. 최종 성공 여부는 **단말 상태** 화면에서 확인합니다.
