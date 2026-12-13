import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/layouts/AppLayout";
import { DashboardPage } from "@/pages/DashboardPage";
import { ChatPage } from "@/pages/ChatPage";
import { KnowledgePage } from "@/pages/KnowledgePage";
import { ClassifyPage } from "@/pages/ClassifyPage";
import { RouterPage } from "@/pages/RouterPage";
import { EvaluationPage } from "@/pages/EvaluationPage";
import { LoraPage } from "@/pages/LoraPage";
import { MonitoringPage } from "@/pages/MonitoringPage";

export function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/knowledge" element={<KnowledgePage />} />
        <Route path="/classify" element={<ClassifyPage />} />
        <Route path="/router" element={<RouterPage />} />
        <Route path="/evaluation" element={<EvaluationPage />} />
        <Route path="/lora" element={<LoraPage />} />
        <Route path="/monitoring" element={<MonitoringPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
