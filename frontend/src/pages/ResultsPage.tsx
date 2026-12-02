import React, { useMemo, useState } from "react";
import {
  AlertOctagon,
  Building2,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Download,
  ExternalLink,
  FileText,
  Globe,
  HelpCircle,
  PauseCircle,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { sentinelApi } from "../api/client";
import { RiskCategoryBadge, SeverityBadge } from "../components/RiskBadge";
import type { AssessmentReport, Finding, SeverityLevel } from "../types/sentinel";

interface ResultsPageProps {
  report: AssessmentReport;
}

const SEVERITY_ORDER: Record<SeverityLevel, number> = {
  CRITICAL: 0,
  HIGH: 1,
  MEDIUM: 2,
  LOW: 3,
};

const SEVERITY_COLORS: Record<SeverityLevel, string> = {
  CRITICAL: "#F43F5E",
  HIGH: "#F97316",
  MEDIUM: "#F59E0B",
  LOW: "#64748B",
};

const SHORT_CATEGORY_LABEL: Record<string, string> = {
  "Recruitment Payment Risk": "Payment",
  "Identity and Impersonation Risk": "Impersonation",
  "Recruitment Process Risk": "Process",
  "Manipulation and Pressure Risk": "Urgency/Pressure",
  "Information and Privacy Risk": "Privacy/PII",
  "Compensation and Opportunity Risk": "Compensation",
  "Technical and Digital Risk": "Technical/URL",
  "Communication Risk": "Communication",
};

function scoreColor(score: number): string {
  if (score >= 65) return "#F43F5E";
  if (score >= 40) return "#F97316";
  if (score >= 20) return "#F59E0B";
  return "#10B981";
}

const ScoreRing: React.FC<{ score: number }> = ({ score }) => {
  const clamped = Math.max(0, Math.min(100, score));
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;
  const stroke = scoreColor(clamped);

  return (
    <div className="relative h-32 w-32 flex items-center justify-center shrink-0">
      <svg className="h-32 w-32 -rotate-90" viewBox="0 0 128 128">
        <circle cx="64" cy="64" r={radius} fill="none" stroke="#1E293B" strokeWidth="10" />
        <circle
          cx="64"
          cy="64"
          r={radius}
          fill="none"
          stroke={stroke}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-mono text-2xl font-bold text-white leading-none">{clamped}</span>
        <span className="font-mono text-[10px] text-slate-400 mt-1">/ 100 INDEX</span>
      </div>
    </div>
  );
};

const FindingRow: React.FC<{
  finding: Finding;
  expanded: boolean;
  onToggle: () => void;
}> = ({ finding, expanded, onToggle }) => {
  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#070B14] overflow-hidden transition-colors hover:border-slate-700">
      <button
        type="button"
        onClick={onToggle}
        className="w-full px-4 py-3 flex items-center justify-between gap-3 text-left"
      >
        <div className="min-w-0 flex-1 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-[11px] text-slate-500">{finding.finding_id}</span>
            <SeverityBadge severity={finding.severity} />
            <span className="font-medium text-sm text-slate-100">{finding.title}</span>
            <span className="text-[11px] font-mono text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded">
              {SHORT_CATEGORY_LABEL[finding.category] || finding.category}
            </span>
          </div>
          {!expanded && (
            <p className="text-xs text-slate-400 truncate font-mono">
              [{finding.source}] &ldquo;{finding.evidence}&rdquo;
            </p>
          )}
        </div>
        {expanded ? (
          <ChevronUp className="h-4 w-4 text-slate-400 shrink-0" />
        ) : (
          <ChevronDown className="h-4 w-4 text-slate-400 shrink-0" />
        )}
      </button>

      {expanded && (
        <div className="px-4 pb-4 pt-2 border-t border-slate-800/80 space-y-3 text-xs">
          <div className="rounded-lg bg-slate-900/80 border border-slate-800 p-3">
            <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mb-1">
              Verbatim Evidence · Source: {finding.source}
            </div>
            <blockquote className="font-mono text-xs text-amber-200/95 break-words">
              &ldquo;{finding.evidence}&rdquo;
            </blockquote>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <div className="font-semibold text-slate-300 mb-0.5">What Was Detected</div>
              <p className="text-slate-400 leading-relaxed">{finding.explanation}</p>
            </div>
            <div>
              <div className="font-semibold text-slate-300 mb-0.5">Why It Matters</div>
              <p className="text-slate-400 leading-relaxed">{finding.why_it_matters}</p>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pt-2 border-t border-slate-800/60">
            <div className="text-emerald-300">
              <span className="font-semibold">Action:</span> {finding.recommended_action}
            </div>
            <span className="font-mono text-slate-400 shrink-0">Confidence: {finding.confidence}</span>
          </div>
        </div>
      )}
    </div>
  );
};

export const ResultsPage: React.FC<ResultsPageProps> = ({ report }) => {
  const [feedbackSent, setFeedbackSent] = useState<string | null>(null);
  const [notes, setNotes] = useState("");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [detailTab, setDetailTab] = useState<"verification" | "guidance" | "evidence">("verification");
  const [activeEpistemicBucket, setActiveEpistemicBucket] = useState<
    null | "suspicious" | "contradictions" | "unverified" | "missing"
  >(null);

  const {
    risk_assessment,
    company_verification,
    application_verification,
    recommended_actions,
    before_you_proceed,
    ml_signal,
  } = report;

  const sortedFindings = useMemo(
    () =>
      [...report.findings].sort(
        (a, b) => (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9)
      ),
    [report.findings]
  );

  // Only expand the #1 highest-severity finding by default so results stay clean and scannable
  const [expandedIds, setExpandedIds] = useState<Set<string>>(() =>
    sortedFindings.length > 0 ? new Set([sortedFindings[0].finding_id]) : new Set()
  );

  const filteredFindings = useMemo(
    () =>
      severityFilter === "ALL"
        ? sortedFindings
        : sortedFindings.filter((f) => f.severity === severityFilter),
    [sortedFindings, severityFilter]
  );

  const categoryChartData = useMemo(
    () =>
      Object.entries(risk_assessment.category_breakdown)
        .map(([cat, count]) => ({
          name: SHORT_CATEGORY_LABEL[cat] || cat,
          fullName: cat,
          count,
        }))
        .sort((a, b) => b.count - a.count),
    [risk_assessment.category_breakdown]
  );

  const severityChartData = useMemo(() => {
    const counts: Record<SeverityLevel, number> = { CRITICAL: 0, HIGH: 0, MEDIUM: 0, LOW: 0 };
    report.findings.forEach((f) => {
      counts[f.severity] = (counts[f.severity] || 0) + 1;
    });
    return (Object.keys(counts) as SeverityLevel[])
      .filter((k) => counts[k] > 0)
      .map((k) => ({ name: k, value: counts[k], color: SEVERITY_COLORS[k] }));
  }, [report.findings]);

  const topIssue = sortedFindings[0] ?? null;

  const toggleFinding = (id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const expandAll = () => setExpandedIds(new Set(filteredFindings.map((f) => f.finding_id)));
  const collapseAll = () => setExpandedIds(new Set());

  const downloadJson = () => {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sentinel-report-${report.id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFeedback = async (verdict: string) => {
    try {
      await sentinelApi.submitFeedback(report.id, verdict, notes || undefined);
      setFeedbackSent(verdict);
    } catch {
      // silent fallback
    }
  };

  const epistemicTiles = [
    {
      key: "suspicious" as const,
      label: "Suspicious Signals",
      count: risk_assessment.distinction.suspicious_activity_evidence.length,
      items: risk_assessment.distinction.suspicious_activity_evidence,
      tone: "text-rose-300 border-rose-500/30 bg-rose-500/5",
    },
    {
      key: "contradictions" as const,
      label: "Contradictions",
      count: risk_assessment.distinction.confirmed_factual_inconsistencies.length,
      items: risk_assessment.distinction.confirmed_factual_inconsistencies,
      tone: "text-orange-300 border-orange-500/30 bg-orange-500/5",
    },
    {
      key: "unverified" as const,
      label: "Unverified Claims",
      count: risk_assessment.distinction.unverified_claims.length,
      items: risk_assessment.distinction.unverified_claims,
      tone: "text-amber-300 border-amber-500/30 bg-amber-500/5",
    },
    {
      key: "missing" as const,
      label: "Missing Info",
      count: risk_assessment.distinction.missing_information.length,
      items: risk_assessment.distinction.missing_information,
      tone: "text-slate-300 border-slate-700 bg-slate-900/50",
    },
  ];

  const activeBucketData = epistemicTiles.find((t) => t.key === activeEpistemicBucket);

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <RiskCategoryBadge category={risk_assessment.risk_category} size="md" />
            <span className="text-xs font-mono text-slate-400">ID: {report.id.slice(0, 8)}</span>
            <span className="text-xs font-mono text-slate-500">
              {new Date(report.created_at).toLocaleString()}
            </span>
          </div>
          <h1 className="text-2xl font-semibold text-white mt-2">
            {report.opportunity_title || "Recruitment Opportunity Assessment"}
            {report.company_name ? <span className="text-slate-400 font-normal"> · {report.company_name}</span> : null}
          </h1>
        </div>

        <button
          type="button"
          onClick={downloadJson}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-700 hover:border-emerald-500/40 bg-[#0B1120] text-xs font-medium text-slate-200 self-start"
        >
          <Download className="h-3.5 w-3.5 text-emerald-400" />
          Export Report (JSON)
        </button>
      </div>

      {/* Top Executive Verdict + Primary Root Issue Spotlight */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-3">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5 flex-1">
            <div className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">
              Concise Intelligence Verdict
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">{report.executive_summary}</p>
          </div>
          {recommended_actions.should_pause_application && (
            <div className="lg:max-w-sm rounded-lg border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 flex items-start gap-2.5 shrink-0">
              <PauseCircle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
              <div className="text-xs text-amber-100 leading-snug">
                <span className="font-semibold">Pause Recommended:</span> {recommended_actions.pause_reason}
              </div>
            </div>
          )}
        </div>

        {topIssue ? (
          <div className="rounded-lg border border-rose-500/30 bg-[#070B14] px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2 min-w-0">
              <Sparkles className="h-3.5 w-3.5 text-rose-400 shrink-0" />
              <span className="font-mono text-slate-400">PRIMARY RISK DRIVER:</span>
              <SeverityBadge severity={topIssue.severity} />
              <span className="font-semibold text-white truncate">{topIssue.title}</span>
              <span className="text-slate-400 hidden sm:inline">({topIssue.source})</span>
            </div>
            <span className="font-mono text-[11px] text-amber-300 truncate max-w-md">
              &ldquo;{topIssue.evidence}&rdquo;
            </span>
          </div>
        ) : (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/5 px-3.5 py-2.5 flex items-center gap-2 text-xs text-emerald-200">
            <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0" />
            <span>No direct fraud or manipulation indicators triggered in supplied evidence.</span>
          </div>
        )}
      </div>

      {/* Analytics Visual Strip (3 Cards: Radial Gauge | Category BarChart | Severity Donut + Epistemic Matrix) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Card 1: Risk Score Gauge + Confidence/Coverage */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 flex flex-col justify-between gap-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Risk Score &amp; Coverage</h2>
            <span className="font-mono text-[11px] text-slate-400">{risk_assessment.assessment_confidence} CONF.</span>
          </div>

          <div className="flex items-center gap-5">
            <ScoreRing score={risk_assessment.risk_score} />
            <div className="flex-1 space-y-3 text-xs">
              <div>
                <div className="flex justify-between text-slate-400 mb-1">
                  <span>Evidence Coverage</span>
                  <span className="font-mono text-slate-100">
                    {Math.round(risk_assessment.evidence_coverage * 100)}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div
                    className="h-full rounded-full bg-emerald-400"
                    style={{ width: `${Math.round(risk_assessment.evidence_coverage * 100)}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-slate-400 mb-1">
                  <span>Company Verification</span>
                  <span className="font-mono text-slate-100">{company_verification.verification_status}</span>
                </div>
              </div>

              {risk_assessment.negated_contexts_detected.length > 0 && (
                <div className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1.5 font-mono text-[11px] text-emerald-300">
                  {risk_assessment.negated_contexts_detected.length} negated anti-fee clause(s) honored
                </div>
              )}
            </div>
          </div>

          <p className="text-[11px] text-slate-500 leading-relaxed border-t border-slate-800/80 pt-2.5">
            Heuristic Evidence Index (0–100); not a calibrated fraud probability.
          </p>
        </div>

        {/* Card 2: Risk Vector Breakdown Chart */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-sm font-semibold text-white">Threat Vector Breakdown</h2>
              <p className="text-[11px] text-slate-400">Findings grouped by risk category</p>
            </div>
            <span className="font-mono text-xs text-slate-300">{report.findings.length} total</span>
          </div>

          {categoryChartData.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-800 text-center p-4">
              <CheckCircle2 className="h-7 w-7 text-emerald-400/80 mb-1.5" />
              <div className="text-xs text-slate-300">Zero risk categories triggered</div>
            </div>
          ) : (
            <div className="flex-1 min-h-[175px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={categoryChartData}
                  layout="vertical"
                  margin={{ top: 4, right: 16, left: 6, bottom: 0 }}
                >
                  <XAxis type="number" allowDecimals={false} tick={{ fill: "#94A3B8", fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={96}
                    tick={{ fill: "#CBD5E1", fontSize: 11 }}
                    axisLine={false}
                    tickLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0F172A",
                      borderColor: "#1E293B",
                      borderRadius: "8px",
                      fontSize: "12px",
                      color: "#E2E8F0",
                    }}
                  />
                  <Bar dataKey="count" radius={[0, 5, 5, 0]}>
                    {categoryChartData.map((entry, idx) => (
                      <Cell key={entry.name} fill={idx === 0 ? "#F43F5E" : idx === 1 ? "#F97316" : "#14B8A6"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        {/* Card 3: Severity Donut + Interactive Epistemic Signal Matrix */}
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 flex flex-col justify-between gap-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Severity &amp; Evidence Signals</h2>
            {severityChartData.length > 0 && (
              <div className="h-14 w-14">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={severityChartData} dataKey="value" innerRadius={14} outerRadius={26} paddingAngle={3}>
                      {severityChartData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            {epistemicTiles.map((tile) => {
              const selected = activeEpistemicBucket === tile.key;
              return (
                <button
                  key={tile.key}
                  type="button"
                  onClick={() => setActiveEpistemicBucket(selected ? null : tile.key)}
                  className={`text-left rounded-lg border p-2.5 transition-all ${tile.tone} ${
                    selected ? "ring-1 ring-emerald-400" : "hover:brightness-110"
                  }`}
                >
                  <div className="font-mono text-lg font-bold leading-none">{tile.count}</div>
                  <div className="text-[11px] mt-1 opacity-90">{tile.label}</div>
                </button>
              );
            })}
          </div>

          <div className="text-[11px] text-slate-500">
            Click any signal tile above to inspect its itemized breakdown without clutter.
          </div>
        </div>
      </div>

      {/* On-Demand Epistemic Drawer */}
      {activeBucketData && (
        <div className="rounded-xl border border-emerald-500/30 bg-[#0B1120] p-4 space-y-2 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-mono uppercase text-emerald-300 font-semibold">
              {activeBucketData.label} ({activeBucketData.count})
            </span>
            <button
              type="button"
              onClick={() => setActiveEpistemicBucket(null)}
              className="text-slate-400 hover:text-white font-mono text-[11px]"
            >
              Close
            </button>
          </div>
          {activeBucketData.items.length === 0 ? (
            <p className="text-slate-400">No items in this category.</p>
          ) : (
            <ul className="space-y-1 text-slate-300 max-h-44 overflow-y-auto pr-1">
              {activeBucketData.items.map((x, idx) => (
                <li key={idx}>• {x}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Compact Findings Explorer (Sorted by Severity, Collapsed by Default except #1) */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-emerald-400" />
            Key Findings ({filteredFindings.length}
            {severityFilter !== "ALL" ? ` of ${report.findings.length}` : ""})
          </h2>

          {report.findings.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {(["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"] as const).map((sev) => (
                <button
                  key={sev}
                  type="button"
                  onClick={() => setSeverityFilter(sev)}
                  className={`px-2.5 py-1 rounded text-[11px] font-mono transition-colors ${
                    severityFilter === sev
                      ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                      : "bg-[#070B14] text-slate-400 border border-slate-800 hover:text-white"
                  }`}
                >
                  {sev}
                </button>
              ))}
              <button
                type="button"
                onClick={expandedIds.size === filteredFindings.length ? collapseAll : expandAll}
                className="ml-1 px-2.5 py-1 rounded border border-slate-700 text-[11px] font-mono text-slate-300 hover:text-white"
              >
                {expandedIds.size === filteredFindings.length ? "Collapse All" : "Expand All"}
              </button>
            </div>
          )}
        </div>

        {filteredFindings.length === 0 ? (
          <div className="rounded-lg border border-slate-800 bg-[#070B14] p-4 text-xs text-slate-300 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
            <span>No findings match the current filter.</span>
          </div>
        ) : (
          <div className="space-y-2.5">
            {filteredFindings.map((f) => (
              <FindingRow
                key={f.finding_id}
                finding={f}
                expanded={expandedIds.has(f.finding_id)}
                onToggle={() => toggleFinding(f.finding_id)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Segmented Workspace Tabs to Keep Page Clean & Executive */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] overflow-hidden">
        <div className="flex border-b border-slate-800 bg-[#090E1A] overflow-x-auto">
          {[
            { id: "verification" as const, label: "Company & URL Verification" },
            { id: "guidance" as const, label: "Before You Proceed & Action Plan" },
            { id: "evidence" as const, label: "Extracted Evidence & ML Signal" },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setDetailTab(t.id)}
              className={`px-5 py-3 text-xs sm:text-sm font-medium border-b-2 transition-colors whitespace-nowrap ${
                detailTab === t.id
                  ? "border-emerald-400 text-emerald-300 bg-[#0B1120]"
                  : "border-transparent text-slate-400 hover:text-white"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="p-5">
          {detailTab === "verification" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Company Verification */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Building2 className="h-4 w-4 text-emerald-400" />
                    Company Identity Verification
                  </h3>
                  <span className="font-mono text-xs px-2.5 py-0.5 rounded border border-slate-700 text-slate-200">
                    {company_verification.verification_status}
                  </span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{company_verification.summary_statement}</p>

                <div className="space-y-2.5 text-xs">
                  {[
                    { title: "1. VERIFIED", items: company_verification.verified_information, cls: "text-emerald-400" },
                    { title: "2. PARTIALLY VERIFIED", items: company_verification.partially_verified_information, cls: "text-teal-300" },
                    { title: "3. UNVERIFIED", items: company_verification.unverified_information, cls: "text-amber-300" },
                    { title: "4. CONTRADICTORY", items: company_verification.contradictory_information, cls: "text-rose-300" },
                    { title: "5. NOT AVAILABLE", items: company_verification.information_not_available, cls: "text-slate-400" },
                  ]
                    .filter((b) => b.items.length > 0)
                    .map((bucket) => (
                      <div key={bucket.title} className="rounded-lg bg-[#070B14] border border-slate-800 p-3">
                        <div className={`font-mono text-[10px] mb-1 ${bucket.cls}`}>{bucket.title}</div>
                        <ul className="space-y-1 text-slate-300">
                          {bucket.items.map((item, i) => (
                            <li key={i}>• {item}</li>
                          ))}
                        </ul>
                      </div>
                    ))}
                </div>

                {company_verification.sources_checked.length > 0 && (
                  <div className="space-y-1.5 text-xs">
                    <div className="text-[10px] font-mono uppercase text-slate-400">Sources Checked</div>
                    {company_verification.sources_checked.map((s, i) => (
                      <div key={i} className="rounded bg-[#070B14] border border-slate-800 px-3 py-2 flex justify-between gap-3">
                        <span className="text-slate-300">{s.source_name}</span>
                        <span className="font-mono text-[11px] text-emerald-400">{s.status}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Application & URL Verification */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Globe className="h-4 w-4 text-emerald-400" />
                    Application &amp; URL Inspection
                  </h3>
                  <span className="font-mono text-xs px-2.5 py-0.5 rounded border border-slate-700 text-slate-200">
                    {application_verification.verification_status}
                  </span>
                </div>

                <div className="rounded-lg bg-[#070B14] border border-slate-800 p-3 text-xs space-y-1.5">
                  <div>
                    <span className="text-slate-400">Domain Association: </span>
                    <span className="text-slate-200">{application_verification.domain_association}</span>
                  </div>
                  <div>
                    <span className="text-slate-400">Requested Data: </span>
                    <span className="text-slate-200">{application_verification.information_requested.join("; ")}</span>
                  </div>
                </div>

                {report.url_verifications.map((u, idx) => (
                  <div key={idx} className="rounded-lg bg-[#070B14] border border-slate-800 p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-emerald-300 flex items-center gap-1">
                        <ExternalLink className="h-3 w-3" /> {u.url_role}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {u.accessible ? `HTTP ${u.status_code}` : "NOT VERIFIED"}
                      </span>
                    </div>
                    <div className="font-mono text-[11px] text-slate-300 break-all">{u.submitted_url}</div>
                    {u.technical_flags.length > 0 && (
                      <ul className="text-amber-300/90 space-y-0.5 pt-1">
                        {u.technical_flags.map((tf, i) => (
                          <li key={i}>• {tf}</li>
                        ))}
                      </ul>
                    )}
                    {u.error_note && <div className="text-slate-400 italic">{u.error_note}</div>}
                  </div>
                ))}

                <p className="text-[11px] text-slate-500">{application_verification.read_only_guarantee}</p>
              </div>
            </div>
          )}

          {detailTab === "guidance" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="space-y-3 text-xs">
                <h3 className="text-sm font-semibold text-white">Prioritized Action Checklist</h3>
                <div className="rounded-lg bg-[#070B14] border border-slate-800 p-3.5">
                  <div className="font-mono text-emerald-400 mb-1">WHAT TO VERIFY</div>
                  <ul className="space-y-1 text-slate-300">
                    {recommended_actions.what_to_verify.map((x, i) => (
                      <li key={i}>• {x}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg bg-[#070B14] border border-slate-800 p-3.5">
                  <div className="font-mono text-rose-400 mb-1">WHAT TO AVOID</div>
                  <ul className="space-y-1 text-slate-300">
                    {recommended_actions.what_to_avoid.map((x, i) => (
                      <li key={i}>• {x}</li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg bg-[#070B14] border border-slate-800 p-3.5">
                  <div className="font-mono text-amber-300 mb-1">ASK THE RECRUITER</div>
                  <ul className="space-y-1 text-slate-300">
                    {recommended_actions.what_to_ask_recruiter.map((x, i) => (
                      <li key={i}>• {x}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <AlertOctagon className="h-4 w-4 text-amber-400" />
                  Before You Proceed
                </h3>
                <div className="space-y-2">
                  {before_you_proceed.personalized_guidance.map((g, i) => (
                    <div key={i} className="rounded-lg border border-slate-800 bg-[#070B14] p-3 text-xs">
                      <div className="flex justify-between font-mono text-[11px] mb-1">
                        <span className="text-emerald-300">{g.trigger}</span>
                        <span className="text-slate-400">{g.priority}</span>
                      </div>
                      <p className="text-slate-300">{g.guidance}</p>
                    </div>
                  ))}
                </div>
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-100 leading-relaxed">
                  {before_you_proceed.mandatory_caution_notice}
                </div>
              </div>
            </div>
          )}

          {detailTab === "evidence" && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="space-y-2.5">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <FileText className="h-4 w-4 text-emerald-400" />
                  Extracted Modalities ({report.evidence_records.length})
                </h3>
                <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                  {report.evidence_records.map((ev, i) => (
                    <div key={i} className="rounded-lg border border-slate-800 bg-[#070B14] p-3 text-xs space-y-1">
                      <div className="flex justify-between font-mono text-[11px]">
                        <span className="text-slate-200">{ev.source_label}</span>
                        <span className="text-emerald-400">{ev.extraction_status}</span>
                      </div>
                      {ev.extracted_text && (
                        <p className="text-slate-400 line-clamp-2 font-mono text-[11px]">{ev.extracted_text}</p>
                      )}
                      {ev.limitations_note && <p className="text-amber-300/90 italic">{ev.limitations_note}</p>}
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <Cpu className="h-4 w-4 text-emerald-400" />
                  Advisory NLP Signal &amp; Feedback
                </h3>
                <div className="rounded-lg border border-slate-800 bg-[#070B14] p-3.5 text-xs space-y-1.5">
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Model:</span>
                    <span className="text-slate-200">{ml_signal.model_version}</span>
                  </div>
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Advisory Output:</span>
                    <span className="text-emerald-300">
                      {ml_signal.model_available
                        ? `${ml_signal.advisory_label} (${ml_signal.advisory_score})`
                        : "Not Triggered"}
                    </span>
                  </div>
                  {ml_signal.top_contributing_terms.length > 0 && (
                    <div className="text-slate-400">
                      Top Terms:{" "}
                      <span className="font-mono text-slate-300">{ml_signal.top_contributing_terms.join(", ")}</span>
                    </div>
                  )}
                  <p className="text-[11px] text-amber-300/80 pt-1">{ml_signal.limitation_note}</p>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex items-center gap-1.5 text-slate-300 font-medium">
                    <HelpCircle className="h-3.5 w-3.5 text-emerald-400" />
                    Log Assessment Feedback
                  </div>
                  {feedbackSent ? (
                    <div className="text-emerald-300 font-mono">Feedback recorded ({feedbackSent}).</div>
                  ) : (
                    <>
                      <input
                        type="text"
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="Optional reviewer note..."
                        className="w-full rounded border border-slate-800 bg-[#070B14] px-2.5 py-1.5 text-xs text-slate-200"
                      />
                      <div className="flex flex-wrap gap-2">
                        {["ACCURATE", "TOO_HIGH", "TOO_LOW", "UNCERTAIN"].map((v) => (
                          <button
                            key={v}
                            type="button"
                            onClick={() => handleFeedback(v)}
                            className="px-2.5 py-1 rounded border border-slate-700 hover:border-emerald-500/40 text-[11px] font-mono text-slate-300"
                          >
                            {v}
                          </button>
                        ))}
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
