import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FileCheck2,
  ShieldCheck,
  Wand2,
  XCircle,
} from "lucide-react";
import { api } from "./api.js";

const BAND_STYLES = {
  Low: { text: "text-emerald-800", bg: "bg-emerald-50", border: "border-emerald-200", bar: "bg-emerald-700" },
  Moderate: { text: "text-amber-800", bg: "bg-amber-50", border: "border-amber-200", bar: "bg-amber-600" },
  High: { text: "text-red-800", bg: "bg-red-50", border: "border-red-200", bar: "bg-red-700" },
  Critical: { text: "text-red-900", bg: "bg-red-100", border: "border-red-300", bar: "bg-red-800" },
};

const SEV_STYLES = {
  low: "bg-stone-100 text-stone-700 border-stone-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  high: "bg-red-50 text-red-800 border-red-200",
  critical: "bg-red-100 text-red-900 border-red-300",
};

export default function RiskPanel({ risk, documentId, onDocumentCorrected, onOpenDocument }) {
  const [copiedId, setCopiedId] = useState("");
  const [hashResult, setHashResult] = useState(null);
  const [verifying, setVerifying] = useState(false);
  const [correcting, setCorrecting] = useState(false);
  const [correction, setCorrection] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setCorrection(null);
    setHashResult(null);
    setError("");
  }, [documentId]);

  if (!risk) {
    return (
      <p className="py-10 text-center text-sm text-[#5b6461]">
        Run contract evaluation to compute the deterministic risk &amp; compliance report.
      </p>
    );
  }

  const bandStyle = BAND_STYLES[risk.band] || BAND_STYLES.Moderate;
  const hasRisks = risk.score > 0 || (risk.findings && risk.findings.length > 0);

  async function copyRedline(id, text) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(""), 1500);
    } catch {
      /* ignore clipboard error */
    }
  }

  async function handleVerifyHash() {
    setVerifying(true);
    try {
      const res = await api.verifyHash(documentId);
      setHashResult(res);
    } finally {
      setVerifying(false);
    }
  }

  async function handleCorrectAll() {
    setCorrecting(true);
    setError("");
    try {
      const res = await api.correctDocument(documentId);
      setCorrection(res);
      onDocumentCorrected?.(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setCorrecting(false);
    }
  }

  return (
    <div className="space-y-5">
      {/* AI Correction Prompt Banner */}
      {hasRisks && !correction && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#c9bfa7] bg-[#fcf8ee] p-4">
          <div className="min-w-0 flex-1">
            <p className="flex items-center gap-1.5 text-xs font-semibold text-[#142320]">
              <AlertTriangle size={14} className="text-[#a67c2e]" aria-hidden="true" />
              Risks detected ({risk.score}/100 · {risk.band} Risk) — Would you like AI to correct the entire document?
            </p>
            <p className="mt-1 text-xs text-[#5b6461]">
              Automatically rewrites risky clauses, resolves inconsistencies, appends missing
              essential clauses ({risk.missing_clauses.length}), saves a new corrected copy, and re-scores risk.
            </p>
          </div>
          <button
            type="button"
            onClick={handleCorrectAll}
            disabled={correcting}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[#142320] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#1f3530] disabled:opacity-60"
          >
            <Wand2 size={14} aria-hidden="true" />
            {correcting ? "Correcting Document…" : "Correct Whole Document"}
          </button>
        </div>
      )}

      {error && (
        <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
          {error}
        </p>
      )}

      {/* Before → After Correction Summary */}
      {correction && (
        <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="flex items-center gap-1.5 text-xs font-semibold text-emerald-900">
                <FileCheck2 size={15} aria-hidden="true" />
                Full Document Corrected ({correction.changes_made.length} change(s) · {correction.engine})
              </p>
              <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-md bg-white px-2 py-0.5 font-medium text-red-800 border border-red-200">
                  Before: {correction.original_score}/100 ({correction.original_band})
                </span>
                <ArrowRight size={13} className="text-emerald-700" aria-hidden="true" />
                <span className="rounded-md bg-white px-2 py-0.5 font-semibold text-emerald-800 border border-emerald-300">
                  After: {correction.corrected_risk.score}/100 ({correction.corrected_risk.band})
                </span>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => onOpenDocument?.(correction.corrected_document.id)}
                className="rounded-lg bg-[#142320] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#1f3530]"
              >
                Open Corrected Doc
              </button>
              <a
                href={api.downloadDocxUrl(correction.corrected_document.id)}
                className="inline-flex items-center gap-1 rounded-lg border border-[#c9bfa7] bg-white px-2.5 py-1.5 text-xs font-medium text-[#142320] hover:bg-[#faf8f4]"
              >
                <Download size={12} aria-hidden="true" />
                DOCX
              </a>
              <a
                href={api.reportUrl(correction.corrected_document.id)}
                className="inline-flex items-center gap-1 rounded-lg border border-[#c9bfa7] bg-white px-2.5 py-1.5 text-xs font-medium text-[#142320] hover:bg-[#faf8f4]"
              >
                <Download size={12} aria-hidden="true" />
                PDF Report
              </a>
            </div>
          </div>

          {correction.fallback_reason && (
            <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-900">
              {correction.fallback_reason}
            </p>
          )}

          {correction.changes_made.length > 0 && (
            <ul className="max-h-72 space-y-2 overflow-y-auto pr-1 text-xs">
              {correction.changes_made.map((ch, idx) => (
                <li
                  key={`${ch.title}-${idx}`}
                  className="rounded-lg border border-emerald-200/80 bg-white px-3 py-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-[#142320]">{ch.title}</span>
                    <span className="rounded bg-[#f6f4ef] px-1.5 py-0.5 text-[10px] font-semibold uppercase text-[#8a6522]">
                      {ch.action}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-[#5b6461]">{ch.reason}</p>
                  {ch.before && (
                    <div className="mt-2 grid gap-1.5 sm:grid-cols-2 text-[11px]">
                      <div className="rounded border border-red-200 bg-red-50/70 px-2 py-1.5 text-red-900">
                        <span className="block text-[9px] font-semibold uppercase text-red-700">Before</span>
                        {ch.before}
                      </div>
                      <div className="rounded border border-emerald-200 bg-emerald-50/70 px-2 py-1.5 text-emerald-950">
                        <span className="block text-[9px] font-semibold uppercase text-emerald-700">After</span>
                        {ch.after}
                      </div>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Score Summary */}
      <div className="grid gap-4 md:grid-cols-[240px_1fr]">
        <div className={`rounded-xl border p-4 ${bandStyle.bg} ${bandStyle.border}`}>
          <p className="text-[11px] font-semibold uppercase tracking-wide text-[#5b6461]">
            Risk Score (Deterministic)
          </p>
          <div className="mt-1 flex items-baseline gap-1.5">
            <span className={`font-legal text-4xl font-semibold ${bandStyle.text}`}>
              {risk.score}
            </span>
            <span className="text-sm text-[#5b6461]">/ 100</span>
          </div>
          <p className={`mt-1 text-xs font-semibold ${bandStyle.text}`}>
            {risk.band} Risk
          </p>
          <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-white/80">
            <div
              className={`h-full rounded-full transition-all ${bandStyle.bar}`}
              style={{ width: `${risk.score}%` }}
            />
          </div>
          <p className="mt-2 text-[10px] text-[#5b6461]">
            Raw weighted sum {risk.raw_score} · Rounded before banding
          </p>
        </div>

        <div className="flex flex-col justify-between gap-3 rounded-xl border border-[#e3dfd4] bg-[#faf8f4] p-4">
          <div>
            <p className="text-xs leading-relaxed text-[#182220]">{risk.summary}</p>
            <p className="mt-1 text-[11px] text-[#5b6461]">
              Risk scoring runs purely on auditable rules, completely independent of LLM outputs.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={api.reportUrl(documentId)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#142320] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#1f3530]"
            >
              <Download size={14} aria-hidden="true" />
              PDF Report
            </a>
            <a
              href={api.downloadDocxUrl(documentId)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#c9bfa7] bg-white px-3 py-2 text-xs font-medium text-[#142320] hover:bg-[#fbf6ea]"
            >
              <Download size={14} className="text-[#a67c2e]" aria-hidden="true" />
              Export DOCX
            </a>
            <button
              type="button"
              onClick={handleVerifyHash}
              disabled={verifying}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#c9bfa7] bg-white px-3 py-2 text-xs font-medium text-[#142320] hover:bg-[#fbf6ea] disabled:opacity-60"
            >
              <ShieldCheck size={14} className="text-[#a67c2e]" aria-hidden="true" />
              {verifying ? "Verifying…" : "Verify SHA-256"}
            </button>
          </div>

          {hashResult && (
            <div
              className={`rounded-lg border px-3 py-2 text-[11px] ${
                hashResult.verified
                  ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                  : "border-red-200 bg-red-50 text-red-900"
              }`}
            >
              <strong>
                {hashResult.verified ? "Integrity Verified (Untampered)" : "Hash Mismatch"}
              </strong>{" "}
              · SHA-256: <code className="break-all text-[10px]">{hashResult.computed_hash}</code>
            </div>
          )}
        </div>
      </div>

      {/* Compliance Checklist */}
      <div className="rounded-xl border border-[#e3dfd4] bg-white p-4">
        <h4 className="text-xs font-semibold uppercase tracking-wide text-[#5b6461]">
          Compliance Checklist
        </h4>
        <ul className="mt-3 grid gap-2 sm:grid-cols-2">
          {risk.compliance_checklist.map((item) => {
            const Icon =
              item.status === "pass"
                ? CheckCircle2
                : item.status === "warn"
                  ? AlertTriangle
                  : XCircle;
            const col =
              item.status === "pass"
                ? "text-emerald-700"
                : item.status === "warn"
                  ? "text-amber-700"
                  : "text-red-700";
            return (
              <li
                key={item.item}
                className="flex items-center justify-between gap-2 rounded-lg border border-[#efece4] bg-[#faf8f4] px-3 py-2 text-xs"
              >
                <span className="text-[#182220]">{item.item}</span>
                <span className={`inline-flex items-center gap-1 text-[10px] font-semibold uppercase ${col}`}>
                  <Icon size={13} aria-hidden="true" />
                  {item.status}
                </span>
              </li>
            );
          })}
        </ul>
      </div>

      {/* Inconsistencies */}
      {risk.inconsistencies?.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-amber-900">
            Detected Legal Inconsistencies ({risk.inconsistencies.length})
          </h4>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-amber-950">
            {risk.inconsistencies.map((issue) => (
              <li key={issue}>{issue}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Findings & Automated Negotiation Redlines */}
      <div>
        <h4 className="mb-3 text-xs font-semibold uppercase tracking-wide text-[#5b6461]">
          Risk Findings &amp; Negotiation Redlines ({risk.findings.length})
        </h4>
        {risk.findings.length === 0 ? (
          <p className="rounded-xl border border-dashed border-[#d8d3c6] p-6 text-center text-xs text-[#5b6461]">
            No risk findings or missing clauses were flagged by the deterministic ruleset.
          </p>
        ) : (
          <ul className="space-y-3">
            {risk.findings.map((f) => (
              <li key={f.id} className="rounded-xl border border-[#e3dfd4] bg-white p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h5 className="text-sm font-semibold text-[#142320]">{f.title}</h5>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase ${
                      SEV_STYLES[f.severity] || SEV_STYLES.medium
                    }`}
                  >
                    {f.severity} · +{f.weight}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-[#475569]">{f.explanation}</p>
                {f.law_ref && (
                  <p className="mt-1 text-[11px] font-medium text-[#8a6522]">
                    Statutory Ref: {f.law_ref}
                  </p>
                )}
                <p className="mt-2 text-xs text-[#142320]">
                  <strong>Recommendation:</strong> {f.recommendation}
                </p>
                <div className="mt-2.5 flex items-start justify-between gap-2 rounded-lg border border-[#e3dfd4] bg-[#faf8f4] p-2.5">
                  <div className="min-w-0">
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-[#8a6522]">
                      Suggested Redline / Counter-Clause
                    </p>
                    <p className="mt-0.5 text-xs text-[#182220]">{f.negotiation_redline}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => copyRedline(f.id, f.negotiation_redline)}
                    aria-label="Copy suggested redline"
                    className="shrink-0 rounded-md border border-[#d8d3c6] bg-white p-1.5 text-[#5b6461] hover:text-[#142320]"
                  >
                    {copiedId === f.id ? <Check size={13} className="text-emerald-700" /> : <Copy size={13} />}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
