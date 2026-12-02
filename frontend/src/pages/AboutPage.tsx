import React, { useEffect, useState } from "react";
import { Cpu, Lock, ShieldCheck, TriangleAlert } from "lucide-react";
import { sentinelApi } from "../api/client";

export const AboutPage: React.FC = () => {
  const [modelCard, setModelCard] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    sentinelApi.getMlModelCard().then(setModelCard).catch(() => {});
  }, []);

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-semibold text-white">About SENTINEL</h1>
        <p className="text-sm text-slate-400 mt-1">
          Explainable Multi-Modal AI Framework for Detecting and Preventing Internship &amp; Employment Scams.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Architecture &amp; Detection Methodology
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            SENTINEL operates a modular, evidence-first analysis pipeline: multi-modal ingestion (text, PDF, DOCX, TXT,
            and OCR-enabled screenshots), read-only SSRF-protected URL inspection, independent company verification via
            DNS MX / RDAP / reference records, contextual negation-aware detection across 8 recruitment risk categories,
            and explainable evidence scoring.
          </p>
          <ul className="text-xs text-slate-400 space-y-1">
            <li>• Distinguishes suspicious evidence, confirmed contradictions, unverified claims, and missing info.</li>
            <li>• Evaluates local negation scope so protective disclaimers do not create false positives.</li>
            <li>• Classifies sparse inputs as INSUFFICIENT INFORMATION rather than defaulting to LOW CONCERN.</li>
          </ul>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Lock className="h-4 w-4 text-emerald-400" />
            Security &amp; Responsible Analysis Guarantees
          </div>
          <ul className="text-xs text-slate-300 space-y-1.5 leading-relaxed">
            <li>• Strictly read-only: never submits forms, uploads user resumes, creates accounts, or contacts recruiters.</li>
            <li>• SSRF protection blocks loopback, RFC1918 private, link-local, metadata IPs, and non-HTTP schemes on initial request and redirects.</li>
            <li>• File upload validation restricts extensions, byte sizes, and image dimensions without executing content.</li>
            <li>• Never fabricates company records or claims website verification when a target could not be reached.</li>
          </ul>
        </div>
      </div>

      {/* Live ML Model Card */}
      <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Cpu className="h-4 w-4 text-emerald-400" />
          Modular Machine Learning Transparency Card
        </div>
        {modelCard ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
            <div className="rounded bg-[#070B14] border border-slate-800 p-3">
              <div className="text-slate-500">Model Version</div>
              <div className="font-mono text-slate-200 mt-0.5">{String(modelCard.model_version ?? "—")}</div>
            </div>
            <div className="rounded bg-[#070B14] border border-slate-800 p-3">
              <div className="text-slate-500">Architecture</div>
              <div className="font-mono text-slate-200 mt-0.5">{String(modelCard.architecture ?? "—")}</div>
            </div>
            <div className="rounded bg-[#070B14] border border-slate-800 p-3">
              <div className="text-slate-500">Holdout Accuracy / F1</div>
              <div className="font-mono text-emerald-300 mt-0.5">
                {String(modelCard.holdout_accuracy ?? "N/A")} / {String(modelCard.holdout_macro_f1 ?? "N/A")}
              </div>
            </div>
            <div className="sm:col-span-2 lg:col-span-3 rounded bg-[#070B14] border border-slate-800 p-3 text-slate-300">
              <span className="font-semibold text-amber-300">Limitations: </span>
              {String(modelCard.limitations ?? "")}
            </div>
          </div>
        ) : (
          <div className="text-xs text-slate-500">Loading model card metadata...</div>
        )}
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 space-y-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-amber-200">
          <TriangleAlert className="h-4 w-4 text-amber-400" />
          System Limitations &amp; Research Direction
        </div>
        <p className="text-xs text-slate-300 leading-relaxed">
          The heuristic Evidence Index is not a statistically calibrated probability of real-world fraud. Many legitimate
          early-stage startups lack public registration records or use third-party forms, so unverified status alone is
          never treated as proof of fraud. Future research directions include transformer-based scam intent embeddings
          trained on verified multi-institutional incident corpora and multimodal visual offer-letter layout forensics.
        </p>
      </div>
    </div>
  );
};
