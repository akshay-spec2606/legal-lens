import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  FilePlus2,
  FileText,
  Gavel,
  LayoutDashboard,
  MessageSquare,
  Pause,
  Play,
  RefreshCw,
  Scale,
  ScanText,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "./api.js";
import CaseLawPanel from "./CaseLawPanel.jsx";
import ChatPanel from "./ChatPanel.jsx";
import ClauseList from "./ClauseList.jsx";
import GeneratorPanel from "./GeneratorPanel.jsx";
import LegalSourcesPanel from "./LegalSourcesPanel.jsx";
import RiskPanel from "./RiskPanel.jsx";
import Scene3D from "./Scene3D.jsx";
import Upload from "./Upload.jsx";

function HighlightedText({ text, highlight }) {
  const markRef = useRef(null);

  useEffect(() => {
    if (markRef.current) {
      markRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [highlight]);

  if (
    !highlight ||
    highlight.start_offset === null ||
    highlight.end_offset === null ||
    highlight.end_offset > text.length
  ) {
    return (
      <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-[#182220]">
        {text}
      </pre>
    );
  }

  const before = text.slice(0, highlight.start_offset);
  const match = text.slice(highlight.start_offset, highlight.end_offset);
  const after = text.slice(highlight.end_offset);

  return (
    <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-[#182220]">
      {before}
      <mark ref={markRef} className="rounded bg-[#f5df9d] px-0.5 text-[#142320]">
        {match}
      </mark>
      {after}
    </pre>
  );
}

const NAV_ITEMS = [
  { id: "overview", label: "Overview", Icon: LayoutDashboard },
  { id: "contracts", label: "Contracts", Icon: FileText },
  { id: "chat", label: "Compliance Chat", Icon: MessageSquare },
  { id: "generator", label: "Doc Generator", Icon: FilePlus2 },
  { id: "cases", label: "Case Law", Icon: Gavel },
  { id: "sources", label: "Legal Sources", Icon: BookOpen },
];

export default function App() {
  const [health, setHealth] = useState(null);
  const [stats, setStats] = useState(null);
  const [docs, setDocs] = useState([]);
  const [activeDoc, setActiveDoc] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [risk, setRisk] = useState(null);
  const [highlight, setHighlight] = useState(null);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [verifiedFilter, setVerifiedFilter] = useState("all");
  const [nav, setNav] = useState("overview");
  const [docSubTab, setDocSubTab] = useState("risk"); // risk | clauses | chat
  const [motionPaused, setMotionPaused] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ status: "offline" }));
    refreshAll();
  }, []);

  async function refreshAll() {
    try {
      const [list, s] = await Promise.all([api.listDocuments(), api.stats()]);
      setDocs(Array.isArray(list) ? list : []);
      setStats(s && typeof s === "object" ? s : null);
    } catch (err) {
      setDocs([]);
      setStats(null);
      setError(err.message);
    }
  }

  async function openDocument(id, goToContracts = true) {
    setError("");
    setHighlight(null);
    setCategoryFilter("");
    setVerifiedFilter("all");
    try {
      const doc = await api.getDocument(id);
      setActiveDoc(doc);
      if (goToContracts) setNav("contracts");

      if (doc.status === "extracted" && doc.text) {
        const [resResult, riskResult] = await Promise.allSettled([
          api.getResults(id),
          api.getRisk(id),
        ]);
        setAnalysis(resResult.status === "fulfilled" ? resResult.value : null);
        setRisk(riskResult.status === "fulfilled" ? riskResult.value : null);
      } else {
        setAnalysis(null);
        setRisk(null);
      }
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleUploaded(doc, navigateToContracts = true) {
    setActiveDoc(doc);
    setAnalysis(null);
    setRisk(null);
    setHighlight(null);
    setCategoryFilter("");
    setVerifiedFilter("all");
    setError("");
    if (navigateToContracts) setNav("contracts");
    if (doc.status === "extracted" && doc.text) {
      setBusy("analyze");
      try {
        // Automatically evaluate uploaded document so risks & correction prompt appear immediately.
        const res = await api.analyzeDocument(doc.id);
        setAnalysis(res);
        const r = await api.getRisk(doc.id);
        setRisk(r);
        if (navigateToContracts) setDocSubTab("risk");
      } catch {
        try {
          const r = await api.getRisk(doc.id);
          setRisk(r);
        } catch {
          setRisk(null);
        }
      } finally {
        setBusy("");
      }
    }
    await refreshAll();
  }

  async function handleDocumentCorrected() {
    await refreshAll();
  }

  async function handleAnalyze() {
    if (!activeDoc) return;
    setBusy("analyze");
    setError("");
    try {
      const res = await api.analyzeDocument(activeDoc.id);
      setAnalysis(res);
      setHighlight(res.clauses[0] || null);
      const r = await api.getRisk(activeDoc.id);
      setRisk(r);
      setDocSubTab("risk");
      await refreshAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleRetryOcr() {
    if (!activeDoc) return;
    setBusy("ocr");
    setError("");
    try {
      const updated = await api.retryOcr(activeDoc.id);
      setActiveDoc(updated);
      if (updated.status === "extracted" && updated.text) {
        const r = await api.getRisk(updated.id);
        setRisk(r);
      }
      await refreshAll();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function handleDelete(id) {
    setError("");
    try {
      await api.deleteDocument(id);
      if (activeDoc?.id === id) {
        setActiveDoc(null);
        setAnalysis(null);
        setRisk(null);
        setHighlight(null);
      }
      await refreshAll();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="relative min-h-screen overflow-x-clip bg-[#f6f4ef] text-[#182220]">
      <Scene3D paused={motionPaused} />

      <div className="relative z-10 flex min-h-screen flex-col">
        {/* Top Header */}
        <header className="sticky top-0 z-20 border-b border-[#e3dfd4] bg-[#ffffff]/90 backdrop-blur-md">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-3.5">
            <button
              type="button"
              onClick={() => setNav("overview")}
              className="flex items-center gap-3 text-left"
            >
              <div className="prism-mark" aria-hidden="true">
                <Scale size={18} />
              </div>
              <div>
                <h1 className="font-legal text-xl font-semibold leading-tight text-[#142320]">
                  LegalLens AI
                </h1>
                <p className="text-[11px] text-[#5b6461]">
                  Contract Intelligence · Compliance · Risk · Case Law
                </p>
              </div>
            </button>

            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              <button
                type="button"
                onClick={() => setMotionPaused((p) => !p)}
                className="inline-flex items-center gap-1 rounded-full border border-[#d8d3c6] bg-[#faf8f4] px-2.5 py-1 font-medium text-[#142320] hover:border-[#a67c2e]"
              >
                {motionPaused ? (
                  <>
                    <Play size={11} aria-hidden="true" />
                    Play 3D
                  </>
                ) : (
                  <>
                    <Pause size={11} aria-hidden="true" />
                    Pause 3D
                  </>
                )}
              </button>

              {health && (
                <>
                  <span
                    className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-medium ${
                      health.status === "ok"
                        ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                        : "border-red-200 bg-red-50 text-red-800"
                    }`}
                  >
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        health.status === "ok" ? "bg-emerald-600" : "bg-red-600"
                      }`}
                    />
                    {health.status === "ok" ? "API Ready" : "API Offline"}
                  </span>
                  <span className="rounded-full border border-[#e3dfd4] bg-[#faf8f4] px-2.5 py-1 text-[#142320]">
                    AI: {health.chat_engine === "gemini" ? health.gemini_model : "offline-rag"}
                  </span>
                  <span className="rounded-full border border-[#e3dfd4] bg-[#faf8f4] px-2.5 py-1 text-[#142320]">
                    OCR: {health.ocr_backends?.length ? health.ocr_backends.join(", ") : "none"}
                  </span>
                </>
              )}
            </div>
          </div>

          {/* Primary Navigation Bar */}
          <nav
            aria-label="Primary navigation"
            className="mx-auto flex max-w-7xl gap-1 overflow-x-auto border-t border-[#efece4] px-5 py-1.5"
          >
            {NAV_ITEMS.map(({ id, label, Icon }) => {
              const active = nav === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => setNav(id)}
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? "bg-[#142320] text-white"
                      : "text-[#475569] hover:bg-[#f0ede6] hover:text-[#142320]"
                  }`}
                >
                  <Icon size={14} aria-hidden="true" />
                  {label}
                </button>
              );
            })}
          </nav>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-5 py-6">
          {error && (
            <div
              role="alert"
              className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-800"
            >
              {error}
            </div>
          )}

          {/* OVERVIEW */}
          {nav === "overview" && (
            <div className="space-y-6">
              <section className="card-clean rounded-2xl p-6 md:p-8">
                <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#8a6522]">
                  Legal &amp; Compliance Platform
                </p>
                <h2 className="mt-2 max-w-2xl font-legal text-3xl font-semibold leading-tight text-[#142320]">
                  Analyze contracts, score compliance risks, and draft agreements with verified citations.
                </h2>
                <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-[#5b6461]">
                  Built for individuals and businesses across Indian Contract Law, Corporate &amp; Labor Law,
                  GDPR / DPDP privacy, UAE Corporate Tax, Intellectual Property, and Business Licensing—with
                  local OCR, deterministic risk scoring, PDF reports, multilingual voice chat, and landmark case search.
                </p>
                <div className="mt-5 flex flex-wrap gap-2.5">
                  <button
                    type="button"
                    onClick={() => setNav("contracts")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#142320] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#1f3530]"
                  >
                    <FileText size={14} aria-hidden="true" />
                    Open Contract Workspace
                  </button>
                  <button
                    type="button"
                    onClick={() => setNav("chat")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[#c9bfa7] bg-white px-4 py-2.5 text-xs font-semibold text-[#142320] hover:bg-[#faf8f4]"
                  >
                    <MessageSquare size={14} className="text-[#a67c2e]" aria-hidden="true" />
                    Ask Compliance Chatbot
                  </button>
                  <button
                    type="button"
                    onClick={() => setNav("generator")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[#c9bfa7] bg-white px-4 py-2.5 text-xs font-semibold text-[#142320] hover:bg-[#faf8f4]"
                  >
                    <FilePlus2 size={14} className="text-[#a67c2e]" aria-hidden="true" />
                    Generate Agreement
                  </button>
                </div>
              </section>

              {/* KPI Strip */}
              <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: "Documents Uploaded", value: stats?.total_documents ?? docs.length, sub: `${stats?.ocr_documents ?? 0} processed via OCR` },
                  { label: "Contracts Analyzed", value: stats?.analyzed_documents ?? 0, sub: `${stats?.high_risk_documents ?? 0} high/critical risk` },
                  { label: "Average Risk Score", value: stats?.avg_risk_score !== null && stats?.avg_risk_score !== undefined ? `${stats.avg_risk_score}/100` : "—", sub: "Deterministic, LLM-independent" },
                  { label: "Verified Quotes", value: stats ? `${stats.verified_clauses}/${stats.total_clauses}` : "0/0", sub: "Matched against source text" },
                ].map((m) => (
                  <div key={m.label} className="card-clean rounded-xl p-4">
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-[#5b6461]">
                      {m.label}
                    </p>
                    <p className="mt-1 font-legal text-3xl font-semibold text-[#142320]">
                      {m.value}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[#7c8582]">{m.sub}</p>
                  </div>
                ))}
              </section>

              {/* Feature Cards + Recent Docs */}
              <div className="grid gap-5 lg:grid-cols-[1fr_340px]">
                <section className="grid gap-4 sm:grid-cols-2">
                  {[
                    {
                      id: "contracts",
                      title: "OCR Contract Analysis & Risk",
                      desc: "PDF, DOCX, TXT, scanned images & audio. Verifies every quote, flags missing clauses & inconsistencies, exports ReportLab PDFs.",
                      Icon: ShieldAlert,
                    },
                    {
                      id: "chat",
                      title: "Multilingual Compliance Chat",
                      desc: "Real-time answers in EN, HI, AR, ES, FR with voice dictation (STT), read-aloud (TTS), and official statutory citations.",
                      Icon: MessageSquare,
                    },
                    {
                      id: "generator",
                      title: "Smart Document Generator",
                      desc: "Draft NDAs, MOUs, Partnership Agreements, MSAs & Privacy Policies tailored for India, UAE, EU/GDPR, and US jurisdictions.",
                      Icon: FilePlus2,
                    },
                    {
                      id: "cases",
                      title: "Case Law & Precedent Search",
                      desc: "NLP search across verified Supreme Court of India, CJEU GDPR, and common-law rulings with dispute argument tips.",
                      Icon: Gavel,
                    },
                  ].map(({ id, title, desc, Icon }) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setNav(id)}
                      className="card-clean card-hover flex flex-col items-start rounded-xl p-5 text-left"
                    >
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#f6f4ef] text-[#8a6522] border border-[#e3dfd4]">
                        <Icon size={18} aria-hidden="true" />
                      </div>
                      <h3 className="mt-3 font-legal text-base font-semibold text-[#142320]">
                        {title}
                      </h3>
                      <p className="mt-1 text-xs leading-relaxed text-[#5b6461]">{desc}</p>
                    </button>
                  ))}
                </section>

                <aside className="card-clean rounded-xl p-5">
                  <div className="mb-3 flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-[#5b6461]">
                      Recent Documents
                    </h3>
                    <button
                      type="button"
                      onClick={() => setNav("contracts")}
                      className="text-[11px] font-medium text-[#8a6522] hover:underline"
                    >
                      View all
                    </button>
                  </div>
                  {docs.length === 0 ? (
                    <p className="py-6 text-center text-xs text-[#5b6461]">
                      No documents yet. Upload a contract in the workspace to begin.
                    </p>
                  ) : (
                    <ul className="space-y-2">
                      {docs.slice(0, 5).map((d) => (
                        <li key={d.id}>
                          <button
                            type="button"
                            onClick={() => openDocument(d.id, true)}
                            className="w-full rounded-lg border border-[#efece4] bg-[#faf8f4] px-3 py-2 text-left transition hover:border-[#a67c2e]"
                          >
                            <p className="truncate text-xs font-medium text-[#142320]">
                              {d.filename}
                            </p>
                            <p className="mt-0.5 text-[11px] text-[#5b6461]">
                              {d.status === "needs_ocr"
                                ? "Needs OCR"
                                : d.has_analysis
                                  ? `${d.verified_count}/${d.clause_count} verified`
                                  : "Extracted"}
                              {d.ocr_used ? " · OCR" : ""}
                            </p>
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-[11px] text-emerald-900">
                    <p className="flex items-center gap-1.5 font-semibold">
                      <ShieldCheck size={13} aria-hidden="true" />
                      Privacy &amp; Security Posture
                    </p>
                    <p className="mt-1 leading-relaxed text-emerald-800">
                      Local OCR &amp; SQLite storage, SHA-256 tamper hashes, security headers,
                      and <code>store=False</code> on Gemini API calls.
                    </p>
                  </div>
                </aside>
              </div>
            </div>
          )}

          {/* CONTRACTS WORKSPACE */}
          {nav === "contracts" && (
            <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
              <aside className="space-y-4">
                <section className="card-clean rounded-2xl p-4">
                  <Upload onUploaded={handleUploaded} />
                </section>

                <section className="card-clean rounded-2xl p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <h2 className="text-xs font-semibold uppercase tracking-wide text-[#5b6461]">
                      Documents ({docs.length})
                    </h2>
                    <button
                      type="button"
                      onClick={refreshAll}
                      aria-label="Refresh document list"
                      className="rounded p-1 text-[#5b6461] hover:bg-[#f0ede6] hover:text-[#142320]"
                    >
                      <RefreshCw size={14} />
                    </button>
                  </div>

                  {docs.length === 0 ? (
                    <p className="text-xs text-[#5b6461]">
                      Uploaded contracts, images, and pasted text appear here.
                    </p>
                  ) : (
                    <ul className="space-y-2">
                      {docs.map((d) => {
                        const isActive = activeDoc?.id === d.id;
                        return (
                          <li
                            key={d.id}
                            className={`flex items-start gap-2 rounded-xl border p-2.5 transition ${
                              isActive
                                ? "border-[#a67c2e] bg-[#fcf9f2]"
                                : "border-[#efece4] bg-white hover:border-[#c9bfa7]"
                            }`}
                          >
                            <button
                              type="button"
                              onClick={() => openDocument(d.id, false)}
                              className="min-w-0 flex-1 text-left"
                            >
                              <p className="truncate text-xs font-medium text-[#142320]">
                                {d.filename}
                              </p>
                              <p className="mt-0.5 text-[11px] text-[#5b6461]">
                                {d.status === "needs_ocr"
                                  ? "Needs OCR"
                                  : d.has_analysis
                                    ? `${d.verified_count}/${d.clause_count} verified${d.ocr_used ? " · OCR" : ""}`
                                    : d.ocr_used
                                      ? "Extracted · OCR"
                                      : "Extracted"}
                              </p>
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDelete(d.id)}
                              aria-label={`Delete ${d.filename}`}
                              className="rounded p-1 text-[#7c8582] hover:bg-red-50 hover:text-red-700"
                            >
                              <Trash2 size={13} />
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </section>
              </aside>

              <section className="min-w-0 space-y-5">
                {!activeDoc ? (
                  <div className="card-clean flex flex-col items-center justify-center rounded-2xl px-6 py-20 text-center">
                    <FileText size={36} className="text-[#c9bfa7]" aria-hidden="true" />
                    <h2 className="mt-4 font-legal text-xl text-[#142320]">
                      Select or upload a document
                    </h2>
                    <p className="mt-1 max-w-md text-xs text-[#5b6461]">
                      Upload PDF, DOCX, TXT, scanned images (local RapidOCR), audio recordings,
                      or paste contract text directly on the left.
                    </p>
                  </div>
                ) : (
                  <>
                    <div className="card-clean rounded-2xl p-5">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <h2 className="truncate font-legal text-lg font-semibold text-[#142320]">
                            {activeDoc.filename}
                          </h2>
                          <p className="mt-0.5 text-xs text-[#5b6461]">
                            Status: <strong className="text-[#142320]">{activeDoc.status}</strong>
                            {activeDoc.page_count ? ` · ${activeDoc.page_count} page(s)` : ""}
                            {activeDoc.ocr_used ? ` · ${activeDoc.ocr_engine}` : ""}
                            {activeDoc.text ? ` · ${activeDoc.text.length.toLocaleString()} chars` : ""}
                            {activeDoc.content_hash ? ` · SHA-256 ${activeDoc.content_hash.slice(0, 10)}…` : ""}
                          </p>
                        </div>

                        <div className="flex flex-wrap gap-2">
                          {activeDoc.status === "needs_ocr" ? (
                            <button
                              type="button"
                              onClick={handleRetryOcr}
                              disabled={busy === "ocr"}
                              className="inline-flex items-center gap-1.5 rounded-lg bg-[#a67c2e] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#8a6522] disabled:opacity-60"
                            >
                              <ScanText size={14} aria-hidden="true" />
                              {busy === "ocr" ? "Processing…" : "Retry OCR / Transcribe"}
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={handleAnalyze}
                              disabled={busy === "analyze"}
                              className="inline-flex items-center gap-1.5 rounded-lg bg-[#142320] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#1f3530] disabled:opacity-60"
                            >
                              <Sparkles size={14} aria-hidden="true" />
                              {busy === "analyze"
                                ? "Analyzing…"
                                : analysis
                                  ? "Re-analyze Contract"
                                  : "Analyze & Score Risk"}
                            </button>
                          )}
                        </div>
                      </div>

                      {activeDoc.status === "needs_ocr" ? (
                        <p className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                          <AlertTriangle size={13} className="mr-1 inline" aria-hidden="true" />
                          {activeDoc.ocr_message ||
                            "No readable text found yet. Configure GEMINI_API_KEY for audio transcription or upload a clearer scan."}
                        </p>
                      ) : (
                        <>
                          {activeDoc.ocr_message && (
                            <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                              <AlertTriangle size={13} className="mr-1 inline" aria-hidden="true" />
                              {activeDoc.ocr_message}
                            </p>
                          )}
                          <div className="mt-4 max-h-60 overflow-auto rounded-xl border border-[#efece4] bg-[#faf8f4] p-4">
                            <HighlightedText text={activeDoc.text} highlight={highlight} />
                          </div>
                        </>
                      )}
                    </div>

                    {activeDoc.status === "extracted" && (
                      <>
                        <div
                          role="tablist"
                          aria-label="Document analysis tabs"
                          className="card-clean inline-flex rounded-xl p-1 text-xs"
                        >
                          {[
                            { id: "risk", label: risk ? `Risk & Compliance (${risk.score}/100)` : "Risk & Compliance", Icon: ShieldAlert },
                            { id: "clauses", label: analysis ? `Clauses (${analysis.total_clauses})` : "Clauses", Icon: FileText },
                            { id: "chat", label: "Ask About Document", Icon: MessageSquare },
                          ].map(({ id, label, Icon }) => (
                            <button
                              key={id}
                              type="button"
                              role="tab"
                              aria-selected={docSubTab === id}
                              onClick={() => setDocSubTab(id)}
                              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition ${
                                docSubTab === id
                                  ? "bg-[#142320] text-white"
                                  : "text-[#5b6461] hover:text-[#142320]"
                              }`}
                            >
                              <Icon size={13} aria-hidden="true" />
                              {label}
                            </button>
                          ))}
                        </div>

                        {docSubTab === "risk" && (
                          <div className="card-clean rounded-2xl p-5">
                            <RiskPanel
                              risk={risk}
                              documentId={activeDoc.id}
                              onDocumentCorrected={handleDocumentCorrected}
                              onOpenDocument={(id) => openDocument(id, true)}
                            />
                          </div>
                        )}

                        {docSubTab === "clauses" && (
                          <div className="card-clean rounded-2xl p-5">
                            {analysis ? (
                              <>
                                <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
                                  <div>
                                    <h3 className="font-legal text-base font-semibold text-[#142320]">
                                      Extracted Clauses ({analysis.total_clauses})
                                    </h3>
                                    <p className="mt-0.5 text-xs text-[#5b6461]">{analysis.summary}</p>
                                  </div>
                                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-medium text-emerald-800">
                                      {analysis.verified_clauses} verified
                                    </span>
                                    {analysis.unverified_clauses > 0 && (
                                      <span className="rounded-full border border-red-200 bg-red-50 px-2.5 py-0.5 font-medium text-red-800">
                                        {analysis.unverified_clauses} unverified
                                      </span>
                                    )}
                                  </div>
                                </div>
                                <ClauseList
                                  clauses={analysis.clauses}
                                  selectedId={highlight?.id || null}
                                  onSelect={setHighlight}
                                  categoryFilter={categoryFilter}
                                  onCategoryChange={setCategoryFilter}
                                  verifiedFilter={verifiedFilter}
                                  onVerifiedChange={setVerifiedFilter}
                                />
                              </>
                            ) : (
                              <p className="py-10 text-center text-xs text-[#5b6461]">
                                Click <strong>Analyze &amp; Score Risk</strong> above to extract and verify clauses.
                              </p>
                            )}
                          </div>
                        )}

                        {docSubTab === "chat" && (
                          <ChatPanel
                            documentId={activeDoc.id}
                            documentName={activeDoc.filename}
                            onJumpToQuote={setHighlight}
                            chatEngine={health?.chat_engine}
                            onDocumentUploaded={(doc) => {
                              setActiveDoc(doc);
                              refreshAll();
                            }}
                            onDocumentCorrected={handleDocumentCorrected}
                            onOpenDocument={(id) => openDocument(id, true)}
                            onSelectSession={(docId) => {
                              if (docId) {
                                openDocument(docId, false);
                              } else {
                                setActiveDoc(null);
                                setAnalysis(null);
                                setRisk(null);
                                setHighlight(null);
                                setNav("chat");
                              }
                            }}
                          />
                        )}
                      </>
                    )}
                  </>
                )}
              </section>
            </div>
          )}

          {/* COMPLIANCE CHAT */}
          {nav === "chat" && (
            <ChatPanel
              documentId={activeDoc?.id || null}
              documentName={activeDoc?.filename || ""}
              defaultShowHistory
              onJumpToQuote={(hl) => {
                setHighlight(hl);
                setNav("contracts");
              }}
              chatEngine={health?.chat_engine}
              onDocumentUploaded={(doc) => {
                setActiveDoc(doc);
                refreshAll();
              }}
              onDocumentCorrected={handleDocumentCorrected}
              onOpenDocument={(id) => openDocument(id, true)}
              onSelectSession={(docId) => {
                if (docId) {
                  openDocument(docId, false);
                } else {
                  setActiveDoc(null);
                  setAnalysis(null);
                  setRisk(null);
                  setHighlight(null);
                }
              }}
            />
          )}

          {/* DOCUMENT GENERATOR */}
          {nav === "generator" && (
            <GeneratorPanel onSavedToWorkspace={handleUploaded} />
          )}

          {/* CASE LAW */}
          {nav === "cases" && <CaseLawPanel />}

          {/* LEGAL SOURCES */}
          {nav === "sources" && <LegalSourcesPanel />}
        </main>

        <footer className="mt-8 border-t border-[#e3dfd4] bg-white/70 px-5 py-3 text-center text-[11px] text-[#5b6461]">
          LegalLens AI provides automated legal &amp; compliance information—not formal legal advice.
          Verify material agreements with a licensed attorney.
        </footer>
      </div>
    </div>
  );
}
