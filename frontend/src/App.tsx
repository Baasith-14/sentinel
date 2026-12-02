import React, { useEffect, useState } from "react";
import { sentinelApi } from "./api/client";
import { Layout, type NavTab } from "./components/Layout";
import { AboutPage } from "./pages/AboutPage";
import { AnalyzePage } from "./pages/AnalyzePage";
import { DashboardPage } from "./pages/DashboardPage";
import { DatasetExplorerPage } from "./pages/DatasetExplorerPage";
import { HistoryPage } from "./pages/HistoryPage";
import { ResultsPage } from "./pages/ResultsPage";
import type { AssessmentReport, OpportunityInput } from "./types/sentinel";

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>("dashboard");
  const [activeReport, setActiveReport] = useState<AssessmentReport | null>(null);
  const [analyzeDraft, setAnalyzeDraft] = useState<OpportunityInput | null>(null);
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    sentinelApi
      .health()
      .then((res) => setApiHealthy(res.status === "ok"))
      .catch(() => setApiHealthy(false));
  }, []);

  const handleNavigateAnalyze = (preset?: OpportunityInput) => {
    setAnalyzeDraft(preset ?? null);
    setActiveTab("analyze");
  };

  const handleOpenReport = async (id: string) => {
    try {
      const report = await sentinelApi.getAssessment(id);
      setActiveReport(report);
      setActiveTab("results");
    } catch {
      // handled silently if deleted
    }
  };

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      hasActiveReport={activeReport !== null}
      apiHealthy={apiHealthy}
    >
      {activeTab === "dashboard" && (
        <DashboardPage onNavigateAnalyze={handleNavigateAnalyze} onOpenReport={handleOpenReport} />
      )}
      {activeTab === "analyze" && (
        <AnalyzePage
          initialDraft={analyzeDraft}
          onAnalysisComplete={(report) => {
            setActiveReport(report);
            setActiveTab("results");
          }}
        />
      )}
      {activeTab === "results" && activeReport && <ResultsPage report={activeReport} />}
      {activeTab === "history" && <HistoryPage onOpenReport={handleOpenReport} />}
      {activeTab === "dataset" && <DatasetExplorerPage />}
      {activeTab === "about" && <AboutPage />}
    </Layout>
  );
}

export default App;
