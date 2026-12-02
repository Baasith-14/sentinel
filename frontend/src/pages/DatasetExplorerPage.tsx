import React, { useEffect, useState } from "react";
import { Download, Search, ShieldCheck, Upload } from "lucide-react";
import { sentinelApi } from "../api/client";
import type {
  DatasetRecordItem,
  DatasetStats,
  DatasetVersionItem,
  DetectionRuleItem,
} from "../types/sentinel";

export const DatasetExplorerPage: React.FC = () => {
  const [stats, setStats] = useState<DatasetStats | null>(null);
  const [versions, setVersions] = useState<DatasetVersionItem[]>([]);
  const [records, setRecords] = useState<DatasetRecordItem[]>([]);
  const [rules, setRules] = useState<DetectionRuleItem[]>([]);
  const [originFilter, setOriginFilter] = useState("");
  const [labelFilter, setLabelFilter] = useState("");
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState<"records" | "rules" | "versions" | "import">("records");

  // Import state
  const [importFile, setImportFile] = useState<File | null>(null);
  const [versionTag, setVersionTag] = useState("v1.1-custom");
  const [datasetName, setDatasetName] = useState("Custom Imported Dataset");
  const [source, setSource] = useState("Research Import");
  const [dataOrigin, setDataOrigin] = useState("USER_SUBMITTED_DATA");
  const [adminKey, setAdminKey] = useState("");
  const [importMsg, setImportMsg] = useState<string | null>(null);

  const loadAll = () => {
    sentinelApi.getDatasetStats().then(setStats);
    sentinelApi.getDatasetVersions().then(setVersions);
    sentinelApi
      .getDatasetRecords({
        origin: originFilter || undefined,
        label: labelFilter || undefined,
        search: search || undefined,
      })
      .then(setRecords);
    sentinelApi.getDetectionRules().then(setRules);
  };

  useEffect(() => {
    loadAll();
  }, [originFilter, labelFilter]);

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setImportMsg(null);
    if (!importFile) {
      setImportMsg("Please select a .csv or .json dataset file.");
      return;
    }
    const formData = new FormData();
    formData.append("file", importFile);
    formData.append("version_tag", versionTag);
    formData.append("dataset_name", datasetName);
    formData.append("source", source);
    formData.append("data_origin", dataOrigin);

    try {
      const res = await sentinelApi.importDatasetFile(formData, adminKey);
      setImportMsg(
        `Imported ${res.inserted} record(s) into ${res.version_tag} (duplicates skipped: ${res.duplicates_skipped}, invalid rows: ${res.invalid_rows}).`
      );
      loadAll();
    } catch (err) {
      setImportMsg(`Import error: ${err instanceof Error ? err.message : "Failed"}`);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white">Dataset Explorer &amp; Knowledge Base</h1>
          <p className="text-sm text-slate-400 mt-1">
            Inspect labeled recruitment scenarios, data provenance tags, versioning, detection rules, and CSV/JSON import-export.
          </p>
        </div>

        <div className="flex gap-2">
          <a
            href="/api/v1/datasets/export?fmt=csv"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-700 bg-[#0B1120] text-xs font-medium text-slate-200 hover:border-emerald-500/40"
          >
            <Download className="h-3.5 w-3.5 text-emerald-400" /> Export CSV
          </a>
          <a
            href="/api/v1/datasets/export?fmt=json"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-700 bg-[#0B1120] text-xs font-medium text-slate-200 hover:border-emerald-500/40"
          >
            <Download className="h-3.5 w-3.5 text-emerald-400" /> Export JSON
          </a>
        </div>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-4">
            <div className="text-xs font-mono text-slate-400">TOTAL RECORDS</div>
            <div className="text-2xl font-semibold text-white mt-1">{stats.total_records}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-4">
            <div className="text-xs font-mono text-slate-400">DATASET VERSIONS</div>
            <div className="text-2xl font-semibold text-white mt-1">{stats.versions_count}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-4">
            <div className="text-xs font-mono text-slate-400">DETECTION RULES</div>
            <div className="text-2xl font-semibold text-emerald-400 mt-1">{stats.detection_rules_count}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-[#0B1120] p-4">
            <div className="text-xs font-mono text-slate-400">REF. COMPANIES</div>
            <div className="text-2xl font-semibold text-white mt-1">{stats.verified_companies_count}</div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-800 pb-2 overflow-x-auto">
        {[
          { id: "records", label: "Dataset Records" },
          { id: "rules", label: "Detection Rules" },
          { id: "versions", label: "Versions & Provenance" },
          { id: "import", label: "Admin Import" },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id as typeof tab)}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              tab === t.id ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30" : "text-slate-400 hover:text-white"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "records" && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && loadAll()}
                placeholder="Filter dataset samples..."
                className="w-full rounded-lg border border-slate-800 bg-[#0B1120] pl-9 pr-3 py-2 text-sm text-slate-100"
              />
            </div>
            <select
              value={originFilter}
              onChange={(e) => setOriginFilter(e.target.value)}
              className="rounded-lg border border-slate-800 bg-[#0B1120] px-3 py-2 text-xs text-slate-200"
            >
              <option value="">All Data Origins</option>
              <option value="SYNTHETIC_DATA">SYNTHETIC_DATA</option>
              <option value="EXTERNAL_REFERENCE_DATA">EXTERNAL_REFERENCE_DATA</option>
              <option value="USER_SUBMITTED_DATA">USER_SUBMITTED_DATA</option>
              <option value="REAL_DATA">REAL_DATA</option>
            </select>
            <select
              value={labelFilter}
              onChange={(e) => setLabelFilter(e.target.value)}
              className="rounded-lg border border-slate-800 bg-[#0B1120] px-3 py-2 text-xs text-slate-200"
            >
              <option value="">All Labels</option>
              <option value="LEGITIMATE">LEGITIMATE</option>
              <option value="SUSPICIOUS">SUSPICIOUS</option>
              <option value="IMPERSONATED">IMPERSONATED</option>
              <option value="CONTRADICTORY">CONTRADICTORY</option>
              <option value="INSUFFICIENT_INFO">INSUFFICIENT_INFO</option>
            </select>
          </div>

          <div className="space-y-3">
            {records.map((r) => (
              <div key={r.id} className="rounded-xl border border-slate-800 bg-[#0B1120] p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-medium text-sm text-white">{r.title}</div>
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                    <span className="px-2 py-0.5 rounded border border-amber-500/30 bg-amber-500/10 text-amber-300">
                      {r.data_origin}
                    </span>
                    <span className="px-2 py-0.5 rounded border border-slate-700 text-slate-200">{r.label}</span>
                    <span className="text-slate-400">{r.category}</span>
                  </div>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{r.content_text}</p>
                <div className="text-[11px] font-mono text-slate-500 flex flex-wrap gap-3">
                  <span>Source: {r.source_reference}</span>
                  <span>Version: {r.version_tag}</span>
                  {r.domain && <span>Domain: {r.domain}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "rules" && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {rules.map((rule) => (
            <div key={rule.rule_code} className="rounded-xl border border-slate-800 bg-[#0B1120] p-4 space-y-2 text-xs">
              <div className="flex items-center justify-between font-mono">
                <span className="text-emerald-400">{rule.rule_code}</span>
                <span className="text-slate-300">{rule.severity}</span>
              </div>
              <div className="text-sm font-semibold text-white">{rule.name}</div>
              <div className="text-slate-400">{rule.category}</div>
              <p className="text-slate-300 leading-relaxed">{rule.description}</p>
              <div className="text-[11px] font-mono text-slate-400">
                Negation-Aware: {rule.negation_aware ? "YES" : "NO"}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "versions" && (
        <div className="space-y-3">
          {versions.map((v) => (
            <div key={v.id} className="rounded-xl border border-slate-800 bg-[#0B1120] p-4 text-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-white">
                  {v.name} ({v.version_tag})
                </span>
                <span className="font-mono text-emerald-400">{v.data_origin}</span>
              </div>
              <div className="text-slate-400">
                Source: {v.source} · License: {v.license} · Records: {v.record_count}
              </div>
              {v.processing_notes && <p className="text-slate-300">{v.processing_notes}</p>}
            </div>
          ))}
        </div>
      )}

      {tab === "import" && (
        <form onSubmit={handleImport} className="rounded-xl border border-slate-800 bg-[#0B1120] p-5 space-y-4 max-w-2xl">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            Admin Dataset Import (CSV / JSON with Deduplication &amp; Validation)
          </div>
          {importMsg && (
            <div className="rounded border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
              {importMsg}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block text-slate-300 mb-1">Admin API Key (X-Admin-Key)</label>
              <input
                type="password"
                value={adminKey}
                onChange={(e) => setAdminKey(e.target.value)}
                placeholder="Configured ADMIN_API_KEY"
                className="w-full rounded border border-slate-800 bg-[#070B14] px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-300 mb-1">Data Origin Tag</label>
              <select
                value={dataOrigin}
                onChange={(e) => setDataOrigin(e.target.value)}
                className="w-full rounded border border-slate-800 bg-[#070B14] px-3 py-2 text-slate-100"
              >
                <option value="USER_SUBMITTED_DATA">USER_SUBMITTED_DATA</option>
                <option value="SYNTHETIC_DATA">SYNTHETIC_DATA</option>
                <option value="EXTERNAL_REFERENCE_DATA">EXTERNAL_REFERENCE_DATA</option>
                <option value="REAL_DATA">REAL_DATA</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-300 mb-1">Version Tag</label>
              <input
                type="text"
                value={versionTag}
                onChange={(e) => setVersionTag(e.target.value)}
                className="w-full rounded border border-slate-800 bg-[#070B14] px-3 py-2 text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-300 mb-1">Dataset Name</label>
              <input
                type="text"
                value={datasetName}
                onChange={(e) => setDatasetName(e.target.value)}
                className="w-full rounded border border-slate-800 bg-[#070B14] px-3 py-2 text-slate-100"
              />
            </div>
          </div>
          <div className="text-xs">
            <label className="block text-slate-300 mb-1">Source Attribution</label>
            <input
              type="text"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="w-full rounded border border-slate-800 bg-[#070B14] px-3 py-2 text-slate-100"
            />
          </div>
          <div className="text-xs">
            <label className="block text-slate-300 mb-1">CSV or JSON File</label>
            <input
              type="file"
              accept=".csv,.json"
              onChange={(e) => setImportFile(e.target.files?.[0] || null)}
              className="text-slate-300"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-semibold text-xs hover:bg-emerald-400"
          >
            <Upload className="h-3.5 w-3.5" /> Validate &amp; Import Dataset
          </button>
        </form>
      )}
    </div>
  );
};
