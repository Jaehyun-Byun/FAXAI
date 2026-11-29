// (2026-11-30) @Gomchiiii SOLAPI 설정 상태를 확인하고 사용자가 선택한 문서를 실제 팩스로 발송하는 화면입니다.

import { FormEvent, useEffect, useState } from "react";

import "./FaxSendPage.css";


type SolapiConfiguration = {
  api_key_configured: boolean;
  api_secret_configured: boolean;
  fax_number_configured: boolean;
  webhook_secret_configured: boolean;
  webhook_path: string;
};

type FaxSendResult = {
  event: {
    id: number;
    remote_number: string;
    status: string;
  };
  provider_group_id: string;
  provider_message_id: string;
};

const API_BASE_URL = "http://127.0.0.1:8000";
const SOLAPI_STATUS_API_URL = `${API_BASE_URL}/fax/solapi/status`;
const FAX_SEND_API_URL = `${API_BASE_URL}/fax/send`;

const configurationItems = [
  { key: "api_key_configured", label: "API Key" },
  { key: "api_secret_configured", label: "API Secret" },
  { key: "fax_number_configured", label: "SOLAPI 팩스 전용 발신번호" },
  { key: "webhook_secret_configured", label: "Webhook Secret" },
] as const;

export function FaxSendPage() {
  const [configuration, setConfiguration] =
    useState<SolapiConfiguration | null>(null);
  const [recipientNumber, setRecipientNumber] = useState("");
  const [document, setDocument] = useState<File | null>(null);
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [sendResult, setSendResult] = useState<FaxSendResult | null>(null);

  useEffect(() => {
    async function loadConfiguration() {
      try {
        const response = await fetch(SOLAPI_STATUS_API_URL);
        if (!response.ok) {
          throw new Error();
        }
        setConfiguration((await response.json()) as SolapiConfiguration);
      } catch {
        setErrorMessage("SOLAPI 설정 상태를 확인하지 못했습니다.");
      }
    }

    void loadConfiguration();
  }, []);

  const isReady =
    configuration !== null &&
    configurationItems.every((item) => configuration[item.key]);

  async function sendFax(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");
    setSendResult(null);

    if (!document) {
      setErrorMessage("발송할 문서를 선택해 주세요.");
      return;
    }
    if (!isReady) {
      setErrorMessage("SOLAPI 필수 설정을 먼저 완료해 주세요.");
      return;
    }
    if (recipientNumber.replace(/\D/g, "").startsWith("050")) {
      setErrorMessage(
        "SOLAPI 웹팩스는 모바일팩스를 포함한 050X 대역 번호를 지원하지 않습니다.",
      );
      return;
    }
    if (
      !window.confirm(
        `${recipientNumber} 번호로 ${document.name} 문서를 실제 발송할까요? 발송 요금이 부과될 수 있습니다.`,
      )
    ) {
      return;
    }

    setIsSending(true);
    try {
      const query = new URLSearchParams({
        recipient_number: recipientNumber,
        file_name: document.name,
      });
      const response = await fetch(`${FAX_SEND_API_URL}?${query.toString()}`, {
        method: "POST",
        headers: {
          "Content-Type": document.type || "application/octet-stream",
        },
        body: document,
      });
      const payload = (await response.json()) as
        | FaxSendResult
        | { detail?: string };
      if (!response.ok) {
        throw new Error(
          "detail" in payload && payload.detail
            ? payload.detail
            : "팩스 발송 요청에 실패했습니다.",
        );
      }
      setSendResult(payload as FaxSendResult);
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "팩스 발송 요청에 실패했습니다.",
      );
    } finally {
      setIsSending(false);
    }
  }

  return (
    <div className="page fax-send-page">
      <header className="page-header">
        <p className="eyebrow">FAX SEND</p>
        <h1>팩스 발송</h1>
        <p className="description">
          문서를 선택하고 SOLAPI를 통해 실제 팩스로 발송합니다.
        </p>
      </header>

      <section className="panel solapi-configuration">
        <div className="configuration-heading">
          <div>
            <h2>SOLAPI 연결 준비</h2>
            <p>비밀값은 표시하지 않고 설정 여부만 확인합니다.</p>
          </div>
          <strong className={isReady ? "ready" : "not-ready"}>
            {isReady ? "발송 가능" : "설정 필요"}
          </strong>
        </div>
        <div className="configuration-grid">
          {configurationItems.map((item) => {
            const configured = configuration?.[item.key] ?? false;
            return (
              <div className="configuration-item" key={item.key}>
                <span>{item.label}</span>
                <strong className={configured ? "configured" : "missing"}>
                  {configured ? "설정됨" : "미설정"}
                </strong>
              </div>
            );
          })}
        </div>
      </section>

      <form className="panel fax-send-form" onSubmit={sendFax}>
        <label>
          <span>수신 팩스번호</span>
          <input
            type="tel"
            required
            maxLength={30}
            placeholder="예: 02-1234-5678"
            value={recipientNumber}
            onChange={(event) => setRecipientNumber(event.target.value)}
          />
        </label>

        <label>
          <span>발송 문서</span>
          <input
            type="file"
            required
            accept=".pdf,.tif,.tiff,.jpg,.hwp,.doc,.docx,.xls,.xlsx,.ppt,.pptx"
            onChange={(event) => setDocument(event.target.files?.[0] ?? null)}
          />
          <small>PDF 등 SOLAPI 지원 형식, 최대 20MB</small>
        </label>

        <button type="submit" disabled={!isReady || isSending}>
          {isSending ? "실제 발송 요청 중..." : "실제 팩스 발송"}
        </button>
        <small className="fax-recipient-notice">
          SOLAPI 웹팩스는 050X 대역 수신번호를 지원하지 않습니다.
        </small>
      </form>

      {errorMessage && <p className="fax-send-error">{errorMessage}</p>}

      {sendResult && (
        <section className="panel fax-send-result">
          <strong>팩스 발송이 접수되었습니다.</strong>
          <p>
            전송 결과는 단말 상태 화면에서 확인할 수 있습니다. 접수 상태는
            아직 최종 수신 성공을 의미하지 않습니다.
          </p>
          <dl>
            <div>
              <dt>내부 기록</dt>
              <dd>#{sendResult.event.id}</dd>
            </div>
            <div>
              <dt>SOLAPI 메시지 ID</dt>
              <dd>{sendResult.provider_message_id}</dd>
            </div>
          </dl>
        </section>
      )}
    </div>
  );
}
