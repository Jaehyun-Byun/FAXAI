// (2026-11-30) @Gomchiiii FAXAI의 실팩스 발송을 포함한 전체 화면 라우팅을 정의하는 최상위 React 파일입니다.

import { Navigate, Route, Routes } from "react-router-dom";

import { AppNavigation } from "./components/AppNavigation";
import { ArchivePage } from "./pages/ArchivePage";
import { DashboardPage } from "./pages/DashboardPage";
import { DataRegistrationPage } from "./pages/DataRegistrationPage";
import { DeveloperPage } from "./pages/DeveloperPage";
import { FaxSendPage } from "./pages/FaxSendPage";
import { LetterGenerationPage } from "./pages/LetterGenerationPage";
import { MemoryReviewPage } from "./pages/MemoryReviewPage";
import { TerminalStatusPage } from "./pages/TerminalStatusPage";


export function App() {
  return (
    <div className="app-shell">
      <AppNavigation />
      <main className="app-content">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/data" element={<DataRegistrationPage />} />
          <Route path="/memories" element={<MemoryReviewPage />} />
          <Route path="/letters" element={<LetterGenerationPage />} />
          <Route path="/fax/send" element={<FaxSendPage />} />
          <Route path="/archive" element={<ArchivePage />} />
          <Route path="/terminal" element={<TerminalStatusPage />} />
          {import.meta.env.DEV && (
            <Route path="/dev" element={<DeveloperPage />} />
          )}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
