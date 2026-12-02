import React, { useEffect, useState } from "react";
import { Search, Trash2, ExternalLink } from "lucide-react";
import { sentinelApi } from "../api/client";
import { RiskCategoryBadge } from "../components/RiskBadge";
import type { AssessmentSummary } from "../types/sentinel";

interface HistoryPageProps {
  onOpenReport: (id: string) => void;
}

const RISK_FILTERS = [
  "",
  "LOW CONCERN",
  "MODERATE CONCERN",
  "HIGH CONCERN",
  "CRITICAL WARNING",
  "INSUFFICIENT INFORMATION",
];

export const HistoryPage: React.FC<HistoryPageProps> = ({ onOpenReport }) => {
  const [items, setItems] = useState<AssessmentSummary[]>([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    sentinelApi
      .listAssessments({ search: search || undefined, risk_category: category || undefined })
      .then(setItems)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [category]);

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    await sentinelApi.deleteAssessment(id);
    setItems((prev) => prev.filter((x) => x.id !== id));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white">Assessment History</h1>
        <p className="text-sm text-slate-400 mt-1">
          Search, filter, reopen full evidence reports, or remove saved assessments.
        </p>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()}
            placeholder="Search by company, role title, or summary..."
            className="w-full rounded-lg border border-slate-800 bg-[#0B1120] pl-9 pr-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-emerald-500/50 focus:outline-none"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-lg border border-slate-800 bg-[#0B1120] px-3 py-2 text-sm text-slate-200 focus:border-emerald-500/50 focus:outline-none"
        >
          {RISK_FILTERS.map((f) => (
            <option key={f || "ALL"} value={f}>
              {f || "All Risk Categories"}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={load}
          className="px-4 py-2 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-sm font-medium hover:bg-emerald-500/25"
        >
          Search
        </button>
      </div>

      <div className="rounded-xl border border-slate-800 bg-[#0B1120] overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading saved assessments...</div>
        ) : items.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No matching assessments found.</div>
        ) : (
          <div className="divide-y divide-slate-800">
            {items.map((item) => (
              <div
                key={item.id}
                onClick={() => onOpenReport(item.id)}
                className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-900/50 cursor-pointer transition-colors"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-slate-100">
                      {item.opportunity_title || "Untitled Opportunity"}
                    </span>
                    {item.company_name && <span className="text-sm text-slate-400">— {item.company_name}</span>}
                  </div>
                  <div className="text-xs font-mono text-slate-500 mt-1">
                    {new Date(item.created_at).toLocaleString()} · {item.findings_count} finding(s) · Confidence:{" "}
                    {item.assessment_confidence} · Coverage: {Math.round(item.evidence_coverage * 100)}%
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs text-slate-300">{item.risk_score}/100</span>
                  <RiskCategoryBadge category={item.risk_category} />
                  <ExternalLink className="h-4 w-4 text-slate-500" />
                  <button
                    type="button"
                    onClick={(e) => handleDelete(e, item.id)}
                    title="Delete assessment"
                    className="p-1.5 rounded hover:bg-rose-500/15 text-slate-500 hover:text-rose-400"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
