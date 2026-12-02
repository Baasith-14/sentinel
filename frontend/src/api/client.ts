import type {
  AssessmentReport,
  AssessmentSummary,
  DashboardOverview,
  DatasetRecordItem,
  DatasetStats,
  DatasetVersionItem,
  DetectionRuleItem,
  OpportunityInput,
} from "../types/sentinel";

const BASE = "/api/v1";

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) detail = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const sentinelApi = {
  async health(): Promise<{ status: string; database: string; ml_model_ready: boolean }> {
    const res = await fetch(`${BASE}/health`);
    return handleJson(res);
  },

  async getDashboardOverview(): Promise<DashboardOverview> {
    const res = await fetch(`${BASE}/dashboard/overview`);
    return handleJson(res);
  },

  async analyzeJson(payload: OpportunityInput): Promise<AssessmentReport> {
    const res = await fetch(`${BASE}/assessments/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return handleJson(res);
  },

  async analyzeMultimodal(payload: OpportunityInput, files: File[]): Promise<AssessmentReport> {
    const form = new FormData();
    Object.entries(payload).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).trim() !== "") {
        form.append(k, String(v));
      }
    });
    files.forEach((f) => form.append("files", f));
    const res = await fetch(`${BASE}/assessments/analyze-multimodal`, {
      method: "POST",
      body: form,
    });
    return handleJson(res);
  },

  async listAssessments(params?: { search?: string; risk_category?: string }): Promise<AssessmentSummary[]> {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.risk_category) qs.set("risk_category", params.risk_category);
    const q = qs.toString();
    const res = await fetch(`${BASE}/assessments${q ? `?${q}` : ""}`);
    return handleJson(res);
  },

  async getAssessment(id: string): Promise<AssessmentReport> {
    const res = await fetch(`${BASE}/assessments/${encodeURIComponent(id)}`);
    return handleJson(res);
  },

  async deleteAssessment(id: string): Promise<void> {
    const res = await fetch(`${BASE}/assessments/${encodeURIComponent(id)}`, { method: "DELETE" });
    if (!res.ok) throw new Error(`Failed to delete assessment (${res.status})`);
  },

  async submitFeedback(id: string, verdict_accuracy: string, user_notes?: string): Promise<void> {
    const res = await fetch(`${BASE}/assessments/${encodeURIComponent(id)}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ verdict_accuracy, user_notes }),
    });
    await handleJson(res);
  },

  async getDatasetStats(): Promise<DatasetStats> {
    const res = await fetch(`${BASE}/datasets/stats`);
    return handleJson(res);
  },

  async getDatasetVersions(): Promise<DatasetVersionItem[]> {
    const res = await fetch(`${BASE}/datasets/versions`);
    return handleJson(res);
  },

  async getDatasetRecords(params?: {
    origin?: string;
    label?: string;
    search?: string;
  }): Promise<DatasetRecordItem[]> {
    const qs = new URLSearchParams();
    if (params?.origin) qs.set("origin", params.origin);
    if (params?.label) qs.set("label", params.label);
    if (params?.search) qs.set("search", params.search);
    const q = qs.toString();
    const res = await fetch(`${BASE}/datasets/records${q ? `?${q}` : ""}`);
    return handleJson(res);
  },

  async importDatasetFile(formData: FormData, adminKey: string): Promise<{
    version_tag: string;
    total_submitted: number;
    inserted: number;
    duplicates_skipped: number;
    invalid_rows: number;
    validation_errors: string[];
  }> {
    const res = await fetch(`${BASE}/datasets/import`, {
      method: "POST",
      headers: { "X-Admin-Key": adminKey },
      body: formData,
    });
    return handleJson(res);
  },

  async getDetectionRules(): Promise<DetectionRuleItem[]> {
    const res = await fetch(`${BASE}/knowledge-base/rules`);
    return handleJson(res);
  },

  async getMlModelCard(): Promise<Record<string, unknown>> {
    const res = await fetch(`${BASE}/knowledge-base/ml-model-card`);
    return handleJson(res);
  },
};
