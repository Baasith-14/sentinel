import React from "react";
import type { RiskCategory, SeverityLevel } from "../types/sentinel";

const RISK_STYLES: Record<RiskCategory, string> = {
  "LOW CONCERN": "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  "MODERATE CONCERN": "bg-amber-500/10 text-amber-300 border-amber-500/30",
  "HIGH CONCERN": "bg-orange-500/10 text-orange-300 border-orange-500/30",
  "CRITICAL WARNING": "bg-rose-500/15 text-rose-300 border-rose-500/40",
  "INSUFFICIENT INFORMATION": "bg-slate-500/15 text-slate-300 border-slate-500/40",
};

const SEVERITY_STYLES: Record<SeverityLevel, string> = {
  LOW: "bg-slate-500/15 text-slate-300 border-slate-600/40",
  MEDIUM: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  HIGH: "bg-orange-500/15 text-orange-300 border-orange-500/40",
  CRITICAL: "bg-rose-500/15 text-rose-300 border-rose-500/40",
};

export const RiskCategoryBadge: React.FC<{ category: RiskCategory; size?: "sm" | "md" }> = ({
  category,
  size = "sm",
}) => {
  const cls = RISK_STYLES[category] ?? RISK_STYLES["INSUFFICIENT INFORMATION"];
  return (
    <span
      className={`inline-flex items-center rounded border font-mono font-medium tracking-wide ${cls} ${
        size === "md" ? "px-3 py-1 text-xs" : "px-2 py-0.5 text-[11px]"
      }`}
    >
      {category}
    </span>
  );
};

export const SeverityBadge: React.FC<{ severity: SeverityLevel }> = ({ severity }) => {
  const cls = SEVERITY_STYLES[severity] ?? SEVERITY_STYLES.LOW;
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] font-semibold ${cls}`}>
      {severity}
    </span>
  );
};
