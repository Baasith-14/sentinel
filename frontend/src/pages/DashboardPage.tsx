import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Database,
  FileSearch,
  GlobeLock,
  Layers,
  Shield,
} from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { sentinelApi } from "../api/client";
import { RiskCategoryBadge } from "../components/RiskBadge";
import type { DashboardOverview, OpportunityInput } from "../types/sentinel";

interface DashboardPageProps {
  onNavigateAnalyze: (preset?: OpportunityInput) => void;
  onOpenReport: (id: string) => void;
}

const RISK_COLORS: Record<string, string> = {
  "LOW CONCERN": "#10B981",
  "MODERATE CONCERN": "#F59E0B",
  "HIGH CONCERN": "#F97316",
  "CRITICAL WARNING": "#F43F5E",
  "INSUFFICIENT INFORMATION": "#64748B",
};

const QUICK_TEST_CASES: { label: string; tag: string; payload: OpportunityInput }[] = [
  {
    label: "Upfront Fee + Impersonation",
    tag: "High-Risk Test",
    payload: {
      job_title: "Software Engineer Intern",
      company_name: "Infosys",
      recruiter_email: "infosys.hr.careers2026@gmail.com",
      website_url: "https://infosys-careers-portal.xyz",
      application_url: "https://forms.gle/demo-apply",
      message_text:
        "Congratulations! Selected without interview. Pay ₹2,500 registration fee within 6 hours or lose your slot. Share Aadhaar and PAN card immediately.",
    },
  },
  {
    label: "Legitimate Role (Negated Fee)",
    tag: "Negation Context Test",
    payload: {
      job_title: "Backend Engineering Intern",
      company_name: "Stripe",
      recruiter_email: "university@stripe.com",
      website_url: "https://stripe.com",
      application_url: "https://stripe.com/jobs",
      job_description:
        "Join our Backend Engineering Internship. Process includes a coding assessment and two technical interviews. Applicants are not required to pay any registration fee. Beware of scammers asking for fees — we never charge money.",
      compensation_info: "Paid internship (competitive monthly stipend)",
      location: "Bengaluru / Hybrid",
    },
  },
  {
    label: "Sparse / Minimal Details",
    tag: "Insufficient Info Test",
    payload: {
      job_title: "Summer Internship",
      message_text: "Hiring CSE interns. Message for details.",
    },
  },
];

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigateAnalyze, onOpenReport }) => {
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    sentinelApi
      .getDashboardOverview()
      .then(setOverview)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load dashboard overview"))
      .finally(() => setLoading(false));
  }, []);

  const chartData = overview
    ? Object.entries(overview.risk_distribution).map(([name, count]) => ({
        name: name.replace(" INFORMATION", " INFO"),
        fullName: name,
        count,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Intelligence Overview</h1>
          <p className="text-sm text-slate-400 mt-1">
            Live telemetry from persisted assessments and curated knowledge base records. No fabricated metrics.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigateAnalyze()}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-sm transition-colors"
        >
          <FileSearch className="h-4 w-4" />
          New Opportunity Assessment
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
          Backend error: {error}
        </div>
      )}

      {/* Real KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <div className="text-xs font-mono uppercase tracking-wider text-slate-400">Saved Assessments</div>
          <div className="mt-2 text-2xl font-semibold text-white">
            {loading ? "—" : overview?.total_assessments ?? 0}
          </div>
          <div className="mt-1 text-xs text-slate-500">Persisted opportunity screenings</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <div className="text-xs font-mono uppercase tracking-wider text-slate-400">Avg. Evidence Index</div>
          <div className="mt-2 text-2xl font-semibold text-white">
            {loading
              ? "—"
              : overview?.average_risk_score !== null && overview?.average_risk_score !== undefined
              ? `${overview.average_risk_score} / 100`
              : "No data yet"}
          </div>
          <div className="mt-1 text-xs text-slate-500">Mean heuristic score across runs</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <div className="text-xs font-mono uppercase tracking-wider text-slate-400">Findings Logged</div>
          <div className="mt-2 text-2xl font-semibold text-white">
            {loading ? "—" : overview?.total_findings ?? 0}
          </div>
          <div className="mt-1 text-xs text-slate-500">Evidence-backed risk indicators</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <div className="text-xs font-mono uppercase tracking-wider text-slate-400">Dataset Records</div>
          <div className="mt-2 text-2xl font-semibold text-emerald-400">
            {loading ? "—" : overview?.total_dataset_records ?? 0}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            NLP Advisory: {overview?.ml_model_ready ? "Trained & Ready" : "Idle"}
          </div>
        </div>
      </div>

      {/* Main Grid: Chart + Quick Entry */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-white">Assessment Risk Distribution</h2>
              <p className="text-xs text-slate-400">Computed strictly from saved assessment records</p>
            </div>
          </div>

          {chartData.length === 0 ? (
            <div className="h-56 flex flex-col items-center justify-center border border-dashed border-slate-800 rounded-lg text-center px-6">
              <Shield className="h-8 w-8 text-slate-600 mb-2" />
              <p className="text-sm text-slate-300">No assessments recorded yet</p>
              <p className="text-xs text-slate-500 mt-1">
                Submit an opportunity or run one of the benchmark test scenarios to populate real distribution data.
              </p>
            </div>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
                  <XAxis dataKey="name" tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fill: "#94A3B8", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0F172A",
                      borderColor: "#1E293B",
                      borderRadius: "8px",
                      fontSize: "12px",
                      color: "#E2E8F0",
                    }}
                  />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {chartData.map((entry) => (
                      <Cell key={entry.fullName} fill={RISK_COLORS[entry.fullName] || "#14B8A6"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Quick Scenario Launcher */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 flex flex-col">
          <h2 className="text-base font-semibold text-white">Quick Benchmark Entry</h2>
          <p className="text-xs text-slate-400 mt-1 mb-4">
            Pre-fill the analyzer with realistic test cases to inspect explainability and negation handling.
          </p>
          <div className="space-y-2.5 flex-1">
            {QUICK_TEST_CASES.map((tc) => (
              <button
                key={tc.label}
                type="button"
                onClick={() => onNavigateAnalyze(tc.payload)}
                className="w-full text-left rounded-lg border border-slate-800 hover:border-emerald-500/40 bg-[#070B14] p-3 transition-colors group"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-emerald-400">{tc.tag}</span>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-500 group-hover:text-emerald-400" />
                </div>
                <div className="text-sm font-medium text-slate-200 mt-1">{tc.label}</div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* System Capabilities + Recent Analyses */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-3">
          <h2 className="text-base font-semibold text-white">Core Screening Capabilities</h2>
          <div className="space-y-3 text-xs text-slate-300">
            <div className="flex gap-2.5">
              <Layers className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-medium text-white">Multi-Modal Extraction:</span> Contextually inspects text, PDF,
                DOCX, TXT, and image screenshots (with explicit OCR limitation reporting).
              </div>
            </div>
            <div className="flex gap-2.5">
              <GlobeLock className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-medium text-white">SSRF-Safe Read-Only Verification:</span> Inspects public URLs,
                DNS MX/RDAP metadata, and domain similarity without submitting forms.
              </div>
            </div>
            <div className="flex gap-2.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-medium text-white">Negation-Aware Risk Engine:</span> Separates genuine fee demands
                from protective statements like &ldquo;no registration fee required.&rdquo;
              </div>
            </div>
            <div className="flex gap-2.5">
              <Database className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-medium text-white">Data Provenance Hygiene:</span> Strictly distinguishes synthetic
                benchmarks from real, user-submitted, or external reference data.
              </div>
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 rounded-xl border border-slate-800 bg-[#0B1120] p-5">
          <h2 className="text-base font-semibold text-white mb-4">Recent Analyses</h2>
          {!overview || overview.recent_assessments.length === 0 ? (
            <div className="text-sm text-slate-500 py-8 text-center border border-dashed border-slate-800 rounded-lg">
              No saved analyses yet. Run your first screening from Analyze Opportunity.
            </div>
          ) : (
            <div className="divide-y divide-slate-800/80">
              {overview.recent_assessments.map((item) => (
                <div
                  key={item.id}
                  onClick={() => onOpenReport(item.id)}
                  className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 cursor-pointer hover:bg-slate-900/40 px-2 rounded transition-colors"
                >
                  <div>
                    <div className="text-sm font-medium text-slate-100">
                      {item.opportunity_title || "Untitled Opportunity"}{" "}
                      <span className="text-slate-400 font-normal">
                        {item.company_name ? `— ${item.company_name}` : ""}
                      </span>
                    </div>
                    <div className="text-xs text-slate-500 font-mono mt-0.5">
                      {new Date(item.created_at).toLocaleString()} · {item.findings_count} finding(s) ·{" "}
                      {Math.round(item.evidence_coverage * 100)}% evidence coverage
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-mono text-slate-300">{item.risk_score}/100</span>
                    <RiskCategoryBadge category={item.risk_category} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
