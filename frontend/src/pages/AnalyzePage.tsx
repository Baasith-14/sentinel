import React, { useEffect, useState } from "react";
import { FileUp, Loader2, ShieldAlert, Trash2, UploadCloud } from "lucide-react";
import { sentinelApi } from "../api/client";
import { ProcessingOverlay } from "../components/ProcessingOverlay";
import type { AssessmentReport, OpportunityInput } from "../types/sentinel";

interface AnalyzePageProps {
  initialDraft?: OpportunityInput | null;
  onAnalysisComplete: (report: AssessmentReport) => void;
}

const EMPTY_FORM: OpportunityInput = {
  job_title: "",
  company_name: "",
  job_description: "",
  message_text: "",
  offer_letter_details: "",
  recruiter_name: "",
  recruiter_email: "",
  recruitment_email: "",
  phone_number: "",
  website_url: "",
  application_url: "",
  social_url: "",
  compensation_info: "",
  location: "",
  application_requirements: "",
  payment_requirements: "",
};

const ALLOWED_EXT = [".pdf", ".txt", ".docx", ".png", ".jpg", ".jpeg", ".webp"];

export const AnalyzePage: React.FC<AnalyzePageProps> = ({ initialDraft, onAnalysisComplete }) => {
  const [form, setForm] = useState<OpportunityInput>(EMPTY_FORM);
  const [files, setFiles] = useState<File[]>([]);
  const [mode, setMode] = useState<"quick" | "full">("full");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialDraft) {
      setForm({ ...EMPTY_FORM, ...initialDraft });
      setMode("full");
    }
  }, [initialDraft]);

  const updateField = (key: keyof OpportunityInput, val: string) => {
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  const handleFileAdd = (selected: FileList | null) => {
    if (!selected) return;
    setError(null);
    const next: File[] = [...files];
    for (const f of Array.from(selected)) {
      const dot = f.name.lastIndexOf(".");
      const ext = dot >= 0 ? f.name.slice(dot).toLowerCase() : "";
      if (!ALLOWED_EXT.includes(ext)) {
        setError(`Unsupported file '${f.name}'. Allowed: ${ALLOWED_EXT.join(", ")}`);
        continue;
      }
      if (f.size > 10 * 1024 * 1024) {
        setError(`File '${f.name}' exceeds the 10 MB limit.`);
        continue;
      }
      if (next.length < 5) next.push(f);
    }
    setFiles(next);
  };

  const filledCount = Object.values(form).filter((v) => v && v.trim().length > 0).length + files.length;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (filledCount === 0) {
      setError("Please provide at least one piece of information (text, URL, company, or uploaded evidence).");
      return;
    }
    setSubmitting(true);
    try {
      const cleaned: OpportunityInput = {};
      (Object.keys(form) as (keyof OpportunityInput)[]).forEach((k) => {
        const val = form[k];
        if (val && val.trim()) cleaned[k] = val.trim();
      });

      const report =
        files.length > 0
          ? await sentinelApi.analyzeMultimodal(cleaned, files)
          : await sentinelApi.analyzeJson(cleaned);
      onAnalysisComplete(report);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis request failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <ProcessingOverlay visible={submitting} />
      <form onSubmit={handleSubmit} className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-white">Analyze Recruitment Opportunity</h1>
          <p className="text-sm text-slate-400 mt-1">
            All fields are optional. Submit partial clues, messages, URLs, documents, or screenshots — SENTINEL
            explicitly distinguishes verified evidence from missing data.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-800 bg-[#0B1120] p-1 self-start">
          <button
            type="button"
            onClick={() => setMode("quick")}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              mode === "quick" ? "bg-emerald-500/15 text-emerald-300" : "text-slate-400 hover:text-white"
            }`}
          >
            Quick Message / URL
          </button>
          <button
            type="button"
            onClick={() => setMode("full")}
            className={`px-3 py-1.5 rounded-md text-xs font-medium transition-colors ${
              mode === "full" ? "bg-emerald-500/15 text-emerald-300" : "text-slate-400 hover:text-white"
            }`}
          >
            Full Multi-Modal Intake
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3.5 text-sm text-rose-200 flex items-start gap-2.5">
          <ShieldAlert className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {/* Primary Text & Message Evidence */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300 font-mono">
            1. Recruitment Messages &amp; Description
          </h2>
          <span className="text-xs font-mono text-slate-400">{filledCount} input signal(s) provided</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Job or Internship Title</label>
            <input
              type="text"
              value={form.job_title || ""}
              onChange={(e) => updateField("job_title", e.target.value)}
              placeholder="e.g., Software Engineering Intern"
              className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Claimed Company Name</label>
            <input
              type="text"
              value={form.company_name || ""}
              onChange={(e) => updateField("company_name", e.target.value)}
              placeholder="e.g., Stripe, Kestrel Civic Lab"
              className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Copied Message / Email / WhatsApp / Telegram Text
          </label>
          <textarea
            rows={4}
            value={form.message_text || ""}
            onChange={(e) => updateField("message_text", e.target.value)}
            placeholder="Paste recruitment messages, chat texts, or emails verbatim..."
            className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
          />
        </div>

        {mode === "full" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Job / Internship Description</label>
              <textarea
                rows={4}
                value={form.job_description || ""}
                onChange={(e) => updateField("job_description", e.target.value)}
                placeholder="Paste the full job advertisement or role responsibilities..."
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Offer Letter Details (if received)</label>
              <textarea
                rows={4}
                value={form.offer_letter_details || ""}
                onChange={(e) => updateField("offer_letter_details", e.target.value)}
                placeholder="Paste offer letter text, terms, joining conditions, or deposit clauses..."
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
          </div>
        )}
      </div>

      {/* URLs & Recruiter Identity */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-4">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300 font-mono">
          2. Contact Identity &amp; Links (Read-Only SSRF-Safe Inspection)
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Company Website URL</label>
            <input
              type="text"
              value={form.website_url || ""}
              onChange={(e) => updateField("website_url", e.target.value)}
              placeholder="https://company.com"
              className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm font-mono text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Application Portal URL</label>
            <input
              type="text"
              value={form.application_url || ""}
              onChange={(e) => updateField("application_url", e.target.value)}
              placeholder="https://company.com/careers/apply"
              className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm font-mono text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Recruiter Email</label>
            <input
              type="text"
              value={form.recruiter_email || ""}
              onChange={(e) => updateField("recruiter_email", e.target.value)}
              placeholder="hr@company.com"
              className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm font-mono text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
            />
          </div>
        </div>

        {mode === "full" && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Recruiter Name</label>
              <input
                type="text"
                value={form.recruiter_name || ""}
                onChange={(e) => updateField("recruiter_name", e.target.value)}
                placeholder="Optional"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Recruitment Alias Email</label>
              <input
                type="text"
                value={form.recruitment_email || ""}
                onChange={(e) => updateField("recruitment_email", e.target.value)}
                placeholder="careers@company.com"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm font-mono text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Social / LinkedIn Profile URL</label>
              <input
                type="text"
                value={form.social_url || ""}
                onChange={(e) => updateField("social_url", e.target.value)}
                placeholder="https://linkedin.com/company/..."
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm font-mono text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
          </div>
        )}
      </div>

      {/* Compensation, Requirements & File Uploads */}
      {mode === "full" && (
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-4">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300 font-mono">
            3. Terms, Requirements &amp; Document / Screenshot Evidence
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Salary / Stipend Info</label>
              <input
                type="text"
                value={form.compensation_info || ""}
                onChange={(e) => updateField("compensation_info", e.target.value)}
                placeholder="e.g., ₹20,000/month or Unpaid"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Location</label>
              <input
                type="text"
                value={form.location || ""}
                onChange={(e) => updateField("location", e.target.value)}
                placeholder="e.g., Remote / Bengaluru"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Phone Number (Optional)</label>
              <input
                type="text"
                value={form.phone_number || ""}
                onChange={(e) => updateField("phone_number", e.target.value)}
                placeholder="Not logged in raw form"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Application Requirements</label>
              <input
                type="text"
                value={form.application_requirements || ""}
                onChange={(e) => updateField("application_requirements", e.target.value)}
                placeholder="e.g., Resume + GitHub, or Aadhaar/Bank details requested"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Payment Requirements (if any)</label>
              <input
                type="text"
                value={form.payment_requirements || ""}
                onChange={(e) => updateField("payment_requirements", e.target.value)}
                placeholder="e.g., ₹1,500 deposit, or None"
                className="w-full rounded-lg border border-slate-800 bg-[#070B14] px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-emerald-500/50 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-2">
              Upload Evidence (PDF, DOCX, TXT, or Screenshots PNG/JPG/WEBP — max 5 files, 10 MB each)
            </label>
            <label className="flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-700 hover:border-emerald-500/50 bg-[#070B14] p-5 cursor-pointer transition-colors">
              <UploadCloud className="h-6 w-6 text-emerald-400 mb-1.5" />
              <span className="text-xs text-slate-300">Click to select documents or recruitment screenshots</span>
              <input
                type="file"
                multiple
                accept=".pdf,.txt,.docx,.png,.jpg,.jpeg,.webp"
                onChange={(e) => handleFileAdd(e.target.files)}
                className="hidden"
              />
            </label>
            {files.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {files.map((f, idx) => (
                  <div
                    key={`${f.name}-${idx}`}
                    className="inline-flex items-center gap-2 rounded-md border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs text-slate-200"
                  >
                    <FileUp className="h-3.5 w-3.5 text-emerald-400" />
                    <span>{f.name}</span>
                    <button
                      type="button"
                      onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                      className="text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      <div className="flex items-center justify-between pt-2">
        <button
          type="button"
          onClick={() => {
            setForm(EMPTY_FORM);
            setFiles([]);
            setError(null);
          }}
          className="px-4 py-2 rounded-lg border border-slate-700 text-xs font-medium text-slate-300 hover:bg-slate-800"
        >
          Clear Form
        </button>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-60 text-slate-950 font-semibold text-sm transition-colors"
        >
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          {submitting ? "Processing..." : "Run SENTINEL Assessment"}
        </button>
      </div>
    </form>
    </>
  );
};
