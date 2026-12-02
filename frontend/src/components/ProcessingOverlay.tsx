import React, { useEffect, useState } from "react";
import { ShieldCheck } from "lucide-react";

const AWARENESS_QUOTES: string[] = [
  "Legitimate employers invest in hiring you — they never charge registration, onboarding, or kit fees.",
  "Always verify a recruiter's email domain against the organization's official website before sharing documents.",
  "Artificial urgency like 'pay within 6 hours or lose your slot' is a hallmark of social engineering.",
  "HTTPS encryption only secures transit; it does not verify that a recruitment domain belongs to a real company.",
  "Never share Aadhaar, PAN, SSN, passport copies, or banking credentials before a verified interview and contract.",
  "Promises of 'direct selection without interview' bypass standard hiring checks used by genuine companies.",
  "Shortened links and anonymous messaging-only interviews obscure accountability — confirm openings on official portals.",
  "Verify brand lookalike domains character-by-character; subtle substitutions often mask impersonation sites.",
  "An unfamiliar small business is not automatically fraudulent, but unverified claims warrant independent checks.",
  "Paying for a mandatory training certificate as a condition of employment is a common disguised recruitment fee.",
  "If a job description promises extreme daily pay for minimal typing skills, pause and benchmark market rates.",
  "When in doubt, contact the organization directly using the phone number or email on its official website.",
];

const QUEUE_STORAGE_KEY = "sentinel_quote_queue_v1";
const LAST_QUOTE_KEY = "sentinel_last_quote_v1";

function pickNextUniqueQuote(): string {
  try {
    const last = localStorage.getItem(LAST_QUOTE_KEY);
    let queue: string[] = JSON.parse(localStorage.getItem(QUEUE_STORAGE_KEY) || "[]");
    if (!Array.isArray(queue) || queue.length === 0) {
      queue = [...AWARENESS_QUOTES].sort(() => Math.random() - 0.5);
      if (last && queue[0] === last && queue.length > 1) {
        [queue[0], queue[queue.length - 1]] = [queue[queue.length - 1], queue[0]];
      }
    }
    const next = queue.shift() || AWARENESS_QUOTES[0];
    localStorage.setItem(QUEUE_STORAGE_KEY, JSON.stringify(queue));
    localStorage.setItem(LAST_QUOTE_KEY, next);
    return next;
  } catch {
    return AWARENESS_QUOTES[Math.floor(Math.random() * AWARENESS_QUOTES.length)];
  }
}

const PIPELINE_STEPS = [
  "Extracting text, documents, and visual evidence...",
  "Running SSRF-safe URL and domain verification...",
  "Evaluating contextual risk indicators and negation scope...",
  "Synthesizing evidence-backed report and preventive guidance...",
];

export const ProcessingOverlay: React.FC<{ visible: boolean }> = ({ visible }) => {
  const [quote, setQuote] = useState<string>("");
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    if (!visible) return;
    setQuote(pickNextUniqueQuote());
    setStepIndex(0);

    const stepTimer = window.setInterval(() => {
      setStepIndex((prev) => (prev + 1) % PIPELINE_STEPS.length);
    }, 1800);

    const quoteTimer = window.setInterval(() => {
      setQuote(pickNextUniqueQuote());
    }, 5500);

    return () => {
      window.clearInterval(stepTimer);
      window.clearInterval(quoteTimer);
    };
  }, [visible]);

  if (!visible) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#050912]/75 backdrop-blur-md px-4"
    >
      <div className="w-full max-w-md rounded-2xl border border-emerald-500/30 bg-[#0B1120]/95 p-7 shadow-2xl shadow-black/60 text-center space-y-5">
        <div className="mx-auto relative h-16 w-16 flex items-center justify-center">
          <div className="absolute inset-0 rounded-full border-2 border-emerald-500/20" />
          <div className="absolute inset-0 rounded-full border-2 border-transparent border-t-emerald-400 animate-spin" />
          <div className="h-11 w-11 rounded-full bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center">
            <ShieldCheck className="h-5 w-5 text-emerald-400" />
          </div>
        </div>

        <div className="space-y-1.5">
          <h3 className="text-base font-semibold tracking-wide text-white">Your Data is Processing...</h3>
          <p className="text-xs font-mono text-emerald-300/90 min-h-[18px] transition-opacity">
            {PIPELINE_STEPS[stepIndex]}
          </p>
        </div>

        <div className="border-t border-slate-800/90 pt-4">
          <p className="text-[11px] italic text-slate-400 leading-relaxed">&ldquo;{quote}&rdquo;</p>
        </div>
      </div>
    </div>
  );
};
