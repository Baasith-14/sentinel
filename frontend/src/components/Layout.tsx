import React from "react";
import {
  Activity,
  Database,
  FileSearch,
  History,
  Info,
  ShieldCheck,
  ShieldAlert,
} from "lucide-react";

export type NavTab = "dashboard" | "analyze" | "results" | "history" | "dataset" | "about";

interface LayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  hasActiveReport: boolean;
  apiHealthy: boolean | null;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
  { id: "dashboard", label: "Dashboard", icon: Activity },
  { id: "analyze", label: "Analyze Opportunity", icon: FileSearch },
  { id: "results", label: "Assessment Results", icon: ShieldAlert },
  { id: "history", label: "History", icon: History },
  { id: "dataset", label: "Dataset Explorer", icon: Database },
  { id: "about", label: "About SENTINEL", icon: Info },
];

export const Layout: React.FC<LayoutProps> = ({
  activeTab,
  onSelectTab,
  hasActiveReport,
  apiHealthy,
  children,
}) => {
  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex flex-col lg:flex-row">
      {/* Sidebar */}
      <aside className="lg:w-64 lg:shrink-0 border-b lg:border-b-0 lg:border-r border-slate-800/80 bg-[#0A101D] flex flex-col">
        <div className="px-5 py-5 border-b border-slate-800/80 flex items-center justify-between lg:justify-start gap-3">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center">
              <ShieldCheck className="h-5 w-5 text-emerald-400" />
            </div>
            <div>
              <div className="font-semibold tracking-wider text-sm text-slate-100">SENTINEL</div>
              <div className="text-[11px] font-mono text-slate-400">Recruitment Threat Intel</div>
            </div>
          </div>
        </div>

        <nav className="p-3 flex lg:flex-col gap-1 overflow-x-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const disabled = item.id === "results" && !hasActiveReport;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                disabled={disabled}
                onClick={() => onSelectTab(item.id)}
                className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                  active
                    ? "bg-emerald-500/12 text-emerald-300 border border-emerald-500/30"
                    : disabled
                    ? "text-slate-600 cursor-not-allowed border border-transparent"
                    : "text-slate-300 hover:bg-slate-800/60 hover:text-white border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="mt-auto hidden lg:block p-4 border-t border-slate-800/80 space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-400">Engine Status</span>
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px]">
              <span
                className={`h-2 w-2 rounded-full ${
                  apiHealthy === true
                    ? "bg-emerald-400"
                    : apiHealthy === false
                    ? "bg-rose-400"
                    : "bg-amber-400"
                }`}
              />
              {apiHealthy === true ? "ONLINE" : apiHealthy === false ? "OFFLINE" : "CHECKING"}
            </span>
          </div>
          <p className="text-[11px] text-slate-500 leading-relaxed">
            Read-only verification engine. Evidence-backed assessments only; never fabricates company records.
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">{children}</div>
      </main>
    </div>
  );
};
