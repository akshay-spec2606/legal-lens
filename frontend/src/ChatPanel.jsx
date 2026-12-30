import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Download,
  ExternalLink,
  FileCheck2,
  FileSearch,
  FileText,
  Globe,
  History,
  MessageSquare,
  Mic,
  MicOff,
  Paperclip,
  Plus,
  Search,
  Send,
  Trash2,
  Volume2,
  VolumeX,
  Wand2,
  X,
} from "lucide-react";
import { api } from "./api.js";

const DOMAINS = [
  { id: "all", label: "All Domains" },
  { id: "contract", label: "Contract Law" },
  { id: "corporate", label: "Corporate Law" },
  { id: "labor", label: "Labor Law" },
  { id: "privacy", label: "GDPR / DPDP" },
  { id: "tax", label: "UAE Corporate Tax" },
  { id: "ip", label: "Intellectual Property" },
  { id: "licensing", label: "Business Licensing" },
  { id: "healthcare", label: "HIPAA" },
];

const LANGUAGES = [
  { id: "en", label: "English", speech: "en-US" },
  { id: "hi", label: "हिन्दी (Hindi)", speech: "hi-IN" },
  { id: "ar", label: "العربية (Arabic)", speech: "ar-AE" },
  { id: "es", label: "Español", speech: "es-ES" },
  { id: "fr", label: "Français", speech: "fr-FR" },
];

const DOC_PROMPTS = [
  "Summarize the key clauses in this contract",
  "Is the non-compete clause enforceable in India?",
  "What are the termination and notice obligations?",
  "What privacy or data breach obligations apply here?",
];

const GENERAL_PROMPTS = [
  "What are the UAE Corporate Tax rates and free zone rules?",
  "What does GDPR Article 28 & 72-hour breach notice require?",
  "Are post-termination non-compete clauses valid in India?",
  "What does UAE Labor Law require for probation & gratuity?",
];

export default function ChatPanel({
  documentId,
  documentName,
  onJumpToQuote,
  chatEngine,
  onDocumentUploaded,
  onDocumentCorrected,
  onOpenDocument,
  onSelectSession,
  defaultShowHistory = false,
}) {
  const [messages, setMessages] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [showHistory, setShowHistory] = useState(defaultShowHistory);
  const [historyQuery, setHistoryQuery] = useState("");
  const [input, setInput] = useState("");
  const [domain, setDomain] = useState("all");
  const [language, setLanguage] = useState("en");
  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [listenSeconds, setListenSeconds] = useState(0);
  const [speakingId, setSpeakingId] = useState("");
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [pendingFile, setPendingFile] = useState(null);
  const [correctingDocId, setCorrectingDocId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const recognitionRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const listenTimerRef = useRef(null);
  const baseInputRef = useRef("");
  const finalTranscriptRef = useRef("");
  const fileInputRef = useRef(null);
  const endRef = useRef(null);
  const skipNextReloadRef = useRef(false);

  async function refreshSessions() {
    try {
      const rows = await api.getChatSessions();
      setSessions(rows || []);
    } catch {
      /* ignore transient session list failure */
    }
  }

  useEffect(() => {
    refreshSessions();
  }, []);

  useEffect(() => {
    if (skipNextReloadRef.current) {
      skipNextReloadRef.current = false;
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .getChatHistory(documentId)
      .then((rows) => {
        if (!cancelled) setMessages(rows || []);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [documentId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending, uploading, correctingDocId]);

  function stopAllVoice() {
    if (listenTimerRef.current) {
      clearInterval(listenTimerRef.current);
      listenTimerRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {
        /* ignore */
      }
      recognitionRef.current = null;
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      try {
        mediaRecorderRef.current.stop();
      } catch {
        /* ignore */
      }
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
    setListening(false);
    setListenSeconds(0);
  }

  useEffect(() => {
    return () => {
      stopAllVoice();
      window.speechSynthesis?.cancel();
    };
  }, []);

  useEffect(() => {
    // Restarting speech in a new language cleanly stops any active session.
    if (listening) stopAllVoice();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language]);

  function handleStageFile(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setError("");
    // Stage the file above the composer so it waits for the user's question or Send click.
    setPendingFile(file);
  }

  function formatFileSize(bytes) {
    if (!bytes && bytes !== 0) return "";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  async function sendWithStagedFile(file, questionText) {
    setError("");
    setUploading(true);
    setPendingFile(null);
    setInput("");

    const stamp = Date.now();
    const userDisplay = questionText
      ? `📎 ${file.name}\n${questionText}`
      : `Evaluate attached file: ${file.name}`;
    setMessages((prev) => [
      ...prev,
      {
        id: `attach-user-${stamp}`,
        role: "user",
        content: userDisplay,
        citations: [],
      },
    ]);

    try {
      const doc = await api.uploadDocument(file);
      skipNextReloadRef.current = true;
      onDocumentUploaded?.(doc);

      if (doc.status !== "extracted" || !doc.text?.trim()) {
        setMessages((prev) => [
          ...prev,
          {
            id: `attach-ocr-${stamp}`,
            role: "assistant",
            content:
              doc.ocr_message ||
              `I saved "${doc.filename}", but no readable text could be extracted yet. Try uploading a clearer scan or PDF.`,
            insufficient_evidence: true,
            citations: [],
            engine: "ocr",
          },
        ]);
        return;
      }

      // If the user typed a specific question, answer it directly against the uploaded file
      // AND run background evaluation only when asked to evaluate/check risk/blank prompt.
      const asksForEval =
        !questionText ||
        /\b(evaluat|review|analyz|analys|risk|audit|check|assess|missing|inconsisten|correct|fix)\b/i.test(
          questionText
        );

      if (questionText && !asksForEval) {
        const res = await api.sendChat(questionText, doc.id, domain, language);
        setMessages((prev) => [
          ...prev,
          {
            id: res.message_id,
            role: "assistant",
            content: res.answer,
            insufficient_evidence: res.insufficient_evidence,
            citations: res.citations || [],
            engine: res.engine,
            model: res.model,
            fallback_reason: res.fallback_reason,
          },
        ]);
        return;
      }

      // Persist evaluation directly into chat history so it survives refresh.
      const evalMsg = await api.evaluateInChat(doc.id, questionText);
      const risk = await api.getRisk(doc.id);
      const hasRisks = risk.score > 0 || risk.findings.length > 0;

      setMessages((prev) => [
        ...prev,
        {
          id: evalMsg.message_id,
          role: "assistant",
          content: evalMsg.answer,
          insufficient_evidence: false,
          citations: [],
          engine: evalMsg.engine,
          evaluation: {
            docId: doc.id,
            filename: doc.filename,
            score: risk.score,
            band: risk.band,
            hasRisks,
            missingCount: risk.missing_clauses.length,
          },
        },
      ]);
      await refreshSessions();

      // If the user also included a specific question alongside evaluation, answer it right after.
      if (questionText && !/^evaluat(e|ing)\b/i.test(questionText)) {
        const res = await api.sendChat(questionText, doc.id, domain, language);
        setMessages((prev) => [
          ...prev,
          {
            id: res.message_id,
            role: "assistant",
            content: res.answer,
            insufficient_evidence: res.insufficient_evidence,
            citations: res.citations || [],
            engine: res.engine,
            model: res.model,
            fallback_reason: res.fallback_reason,
          },
        ]);
      }
    } catch (err) {
      setPendingFile(file);
      setInput(questionText);
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  async function handleCorrectFromChat(targetDocId, evalMsgId) {
    if (!targetDocId || correctingDocId) return;
    setError("");
    setCorrectingDocId(targetDocId);
    try {
      const res = await api.correctDocument(targetDocId);
      onDocumentCorrected?.(res);

      setMessages((prev) =>
        prev.map((m) =>
          m.id === evalMsgId && m.evaluation
            ? { ...m, evaluation: { ...m.evaluation, corrected: true } }
            : m
        )
      );

      const summaryLines = [
        `I corrected the entire document and saved it as "${res.corrected_document.filename}".`,
        `• Risk score improved: ${res.original_score}/100 (${res.original_band}) → ${res.corrected_risk.score}/100 (${res.corrected_risk.band})`,
        `• Changes applied: ${res.changes_made.length}`,
      ];
      if (res.changes_made.length > 0) {
        summaryLines.push("\nWhat was corrected:");
        res.changes_made.slice(0, 8).forEach((ch) => {
          summaryLines.push(`• [${ch.action.toUpperCase()}] ${ch.title}`);
        });
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `corrected-${Date.now()}`,
          role: "assistant",
          content: summaryLines.join("\n"),
          insufficient_evidence: false,
          citations: [],
          engine: res.engine,
          correctionResult: res,
        },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setCorrectingDocId("");
    }
  }

  async function submitQuestion(text) {
    if (listening) stopAllVoice();
    const q = (text ?? input).trim();
    if (sending || uploading) return;

    // If a file is staged, wait until Send to upload and run the user's question / evaluation.
    if (pendingFile) {
      await sendWithStagedFile(pendingFile, q);
      return;
    }

    if (!q) return;

    // Allow users to say "correct it", "fix it", "apply corrections", etc. in natural chat.
    const wantsCorrection =
      /\b(correct\s+(?:it|this|the\s+doc(?:ument)?|all|whole)|fix\s+(?:it|this|the\s+doc(?:ument)?|the\s+risks?)|apply\s+corrections?)\b/i.test(
        q
      );
    if (wantsCorrection && documentId) {
      setError("");
      setInput("");
      setMessages((prev) => [
        ...prev,
        { id: `tmp-${Date.now()}`, role: "user", content: q, citations: [] },
      ]);
      await handleCorrectFromChat(documentId, null);
      return;
    }

    setError("");
    setInput("");
    setSending(true);

    const tempId = `tmp-${Date.now()}`;
    setMessages((prev) => [...prev, { id: tempId, role: "user", content: q, citations: [] }]);

    try {
      const res = await api.sendChat(q, documentId, domain, language);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: "assistant",
          content: res.answer,
          insufficient_evidence: res.insufficient_evidence,
          citations: res.citations || [],
          engine: res.engine,
          model: res.model,
          fallback_reason: res.fallback_reason,
        },
      ]);
      await refreshSessions();
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== tempId));
      setInput(q);
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  function startTimer() {
    setListenSeconds(0);
    if (listenTimerRef.current) clearInterval(listenTimerRef.current);
    listenTimerRef.current = setInterval(() => {
      setListenSeconds((s) => s + 1);
    }, 1000);
  }

  async function startMediaRecorderFallback() {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("Voice input is not supported in this browser. Try Chrome, Edge, or Safari.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;
      const chunks = [];
      const recorder = new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) chunks.push(ev.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        mediaStreamRef.current = null;
        mediaRecorderRef.current = null;
        setListening(false);
        if (listenTimerRef.current) {
          clearInterval(listenTimerRef.current);
          listenTimerRef.current = null;
        }
        setListenSeconds(0);

        if (chunks.length === 0) return;
        const mime = recorder.mimeType || "audio/webm";
        const blob = new Blob(chunks, { type: mime });
        setTranscribing(true);
        try {
          const res = await api.transcribeAudio(blob, mime.includes("ogg") ? "voice.ogg" : "voice.webm");
          if (res?.text) {
            setInput((prev) => (prev.trim() ? `${prev.trim()} ${res.text}` : res.text));
          }
        } catch (err) {
          setError(err.message);
        } finally {
          setTranscribing(false);
        }
      };

      recorder.start();
      setListening(true);
      startTimer();
    } catch (err) {
      if (err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError") {
        setError("Microphone permission denied. Allow microphone access in your browser site settings and retry.");
      } else if (err?.name === "NotFoundError") {
        setError("No microphone was found on this device.");
      } else {
        setError(`Could not access microphone: ${err?.message || "unknown error"}`);
      }
      setListening(false);
    }
  }

  async function toggleVoiceInput() {
    if (transcribing) return;
    if (listening) {
      stopAllVoice();
      return;
    }

    setError("");
    if (!window.isSecureContext) {
      setError("Voice input requires http://localhost, http://127.0.0.1, or HTTPS.");
      return;
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      await startMediaRecorderFallback();
      return;
    }

    // Ensure mic permission is granted first so errors are clear & immediate.
    if (navigator.mediaDevices?.getUserMedia) {
      try {
        const probe = await navigator.mediaDevices.getUserMedia({ audio: true });
        probe.getTracks().forEach((t) => t.stop());
      } catch (err) {
        if (err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError") {
          setError("Microphone permission denied. Allow microphone access in your browser settings and try again.");
        } else if (err?.name === "NotFoundError") {
          setError("No microphone detected on this device.");
        } else {
          setError(`Could not start microphone: ${err?.message || "unknown error"}`);
        }
        return;
      }
    }

    const rec = new SpeechRec();
    const langCfg = LANGUAGES.find((l) => l.id === language) || LANGUAGES[0];
    rec.lang = langCfg.speech;
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;

    baseInputRef.current = input.trim();
    finalTranscriptRef.current = "";

    rec.onstart = () => {
      setListening(true);
      startTimer();
    };

    rec.onresult = (e) => {
      let interim = "";
      let newFinals = finalTranscriptRef.current;
      for (let i = e.resultIndex; i < e.results.length; i += 1) {
        const text = e.results[i][0]?.transcript || "";
        if (e.results[i].isFinal) {
          newFinals = `${newFinals} ${text}`.trim();
        } else {
          interim = `${interim} ${text}`.trim();
        }
      }
      finalTranscriptRef.current = newFinals;
      const combined = [baseInputRef.current, newFinals, interim]
        .filter(Boolean)
        .join(" ")
        .trim();
      setInput(combined);
    };

    rec.onerror = async (e) => {
      const code = e?.error || "";
      if (listenTimerRef.current) {
        clearInterval(listenTimerRef.current);
        listenTimerRef.current = null;
      }
      setListening(false);
      setListenSeconds(0);
      recognitionRef.current = null;

      if (code === "aborted") return;
      if (code === "not-allowed" || code === "service-not-allowed") {
        setError("Microphone permission denied. Enable microphone access in your browser site settings.");
      } else if (code === "audio-capture") {
        setError("No microphone was found or it is already in use by another app.");
      } else if (code === "no-speech") {
        setError("No speech detected. Check your microphone input level and speak clearly.");
      } else if (code === "language-not-supported") {
        setError(`Speech recognition does not support ${langCfg.label} in this browser. Switch language to English or use Chrome/Edge.`);
      } else if (code === "network") {
        // Browser cloud speech service unreachable; try MediaRecorder + backend Gemini fallback.
        setError("Browser speech service unreachable—switching to local audio recording…");
        await startMediaRecorderFallback();
      } else {
        setError(`Voice input error (${code || "unknown"}). Please try again.`);
      }
    };

    rec.onend = () => {
      if (listenTimerRef.current) {
        clearInterval(listenTimerRef.current);
        listenTimerRef.current = null;
      }
      recognitionRef.current = null;
      setListening(false);
      setListenSeconds(0);
    };

    recognitionRef.current = rec;
    try {
      rec.start();
    } catch (err) {
      recognitionRef.current = null;
      setListening(false);
      setError(`Could not start speech recognition: ${err?.message || "try again"}`);
    }
  }

  function toggleSpeak(msg) {
    if (!("speechSynthesis" in window)) {
      setError("Text-to-speech is not supported in this browser.");
      return;
    }
    if (speakingId === msg.id) {
      window.speechSynthesis.cancel();
      setSpeakingId("");
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(msg.content);
    const langCfg = LANGUAGES.find((l) => l.id === language) || LANGUAGES[0];
    utter.lang = langCfg.speech;
    utter.onend = () => setSpeakingId("");
    utter.onerror = () => setSpeakingId("");
    setSpeakingId(msg.id);
    window.speechSynthesis.speak(utter);
  }

  async function handleClear() {
    setError("");
    try {
      await api.clearChatHistory(documentId);
      setMessages([]);
      await refreshSessions();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeleteSession(e, sessionDocId) {
    e.stopPropagation();
    setError("");
    try {
      await api.clearChatHistory(sessionDocId);
      if ((sessionDocId || null) === (documentId || null)) {
        setMessages([]);
      }
      await refreshSessions();
    } catch (err) {
      setError(err.message);
    }
  }

  function formatSessionTime(iso) {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      return d.toLocaleString([], {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return "";
    }
  }

  const starters = documentId ? DOC_PROMPTS : GENERAL_PROMPTS;
  const isRtl = language === "ar";
  const filteredSessions = sessions.filter((s) => {
    const q = historyQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      s.title.toLowerCase().includes(q) ||
      s.last_message.toLowerCase().includes(q)
    );
  });

  return (
    <div
      className={`grid gap-4 ${
        showHistory ? "lg:grid-cols-[270px_1fr]" : "grid-cols-1"
      }`}
    >
      {showHistory && (
        <aside className="card-clean flex max-h-[610px] flex-col rounded-2xl p-3.5">
          <div className="mb-2.5 flex items-center justify-between gap-2">
            <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[#5b6461]">
              <History size={13} className="text-[#a67c2e]" aria-hidden="true" />
              Chat History ({sessions.length})
            </h3>
            <button
              type="button"
              onClick={() => setShowHistory(false)}
              aria-label="Hide chat history"
              className="rounded p-1 text-[#5b6461] hover:bg-[#f0ede6] hover:text-[#142320]"
            >
              <X size={13} />
            </button>
          </div>

          <button
            type="button"
            onClick={() => onSelectSession?.(null)}
            className={`mb-2.5 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
              !documentId
                ? "border-[#a67c2e] bg-[#fcf8ee] text-[#142320]"
                : "border-[#e3dfd4] bg-[#faf8f4] text-[#142320] hover:border-[#a67c2e]"
            }`}
          >
            <Plus size={13} aria-hidden="true" />
            General Compliance Chat
          </button>

          <label className="relative mb-2.5">
            <Search
              size={12}
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[#7c8582]"
              aria-hidden="true"
            />
            <input
              type="search"
              value={historyQuery}
              onChange={(e) => setHistoryQuery(e.target.value)}
              placeholder="Search history…"
              className="w-full rounded-lg border border-[#e3dfd4] bg-[#faf8f4] py-1.5 pl-7 pr-2.5 text-[11px] text-[#182220] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
            />
          </label>

          <div className="flex-1 space-y-1.5 overflow-y-auto pr-0.5">
            {filteredSessions.length === 0 ? (
              <p className="py-6 text-center text-[11px] text-[#7c8582]">
                {sessions.length === 0
                  ? "No saved conversations yet."
                  : "No matching conversations."}
              </p>
            ) : (
              filteredSessions.map((s) => {
                const isActive = (s.document_id || null) === (documentId || null);
                return (
                  <div
                    key={s.key}
                    className={`flex items-start gap-1.5 rounded-xl border p-2.5 transition ${
                      isActive
                        ? "border-[#a67c2e] bg-[#fcf8ee]"
                        : "border-[#efece4] bg-white hover:border-[#c9bfa7]"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => onSelectSession?.(s.document_id)}
                      className="min-w-0 flex-1 text-left"
                    >
                      <p className="truncate text-xs font-semibold text-[#142320]">
                        {s.title}
                      </p>
                      <p className="mt-0.5 line-clamp-2 text-[10px] leading-snug text-[#5b6461]">
                        {s.last_message}
                      </p>
                      <p className="mt-1 text-[10px] text-[#7c8582]">
                        {s.message_count} msg{s.message_count === 1 ? "" : "s"} ·{" "}
                        {formatSessionTime(s.updated_at)}
                      </p>
                    </button>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteSession(e, s.document_id)}
                      aria-label={`Delete conversation ${s.title}`}
                      className="rounded p-1 text-[#7c8582] hover:bg-red-50 hover:text-red-700"
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </aside>
      )}

      <div className="card-clean flex flex-col rounded-2xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#efece4] px-5 py-3.5">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  const next = !showHistory;
                  setShowHistory(next);
                  if (next) refreshSessions();
                }}
                aria-label={showHistory ? "Hide chat history" : "Show chat history"}
                className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-medium transition ${
                  showHistory
                    ? "border-[#a67c2e] bg-[#fcf8ee] text-[#142320]"
                    : "border-[#e3dfd4] bg-[#faf8f4] text-[#5b6461] hover:border-[#a67c2e] hover:text-[#142320]"
                }`}
              >
                <History size={12} aria-hidden="true" />
                History
              </button>
              <MessageSquare size={16} className="text-[#a67c2e]" aria-hidden="true" />
              <h3 className="font-legal text-base font-semibold text-[#142320]">
                Legal Compliance Assistant
              </h3>
              {chatEngine && (
                <span className="rounded-full border border-[#e3dfd4] bg-[#f6f4ef] px-2 py-0.5 text-[10px] font-semibold text-[#142320]">
                  {chatEngine === "gemini" ? "Gemini" : "Offline RAG"}
                </span>
              )}
            </div>
          <p className="mt-0.5 truncate text-xs text-[#5b6461]">
            {documentId
              ? `Grounded in ${documentName} + multi-domain statutory sources`
              : "Attach a contract with the paperclip icon to evaluate & auto-correct, or ask any compliance question"}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Legal domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-2 py-1.5 text-xs text-[#182220]"
          >
            {DOMAINS.map((d) => (
              <option key={d.id} value={d.id}>
                {d.label}
              </option>
            ))}
          </select>

          <label className="inline-flex items-center gap-1 rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-2 py-1 text-xs text-[#182220]">
            <Globe size={12} className="text-[#a67c2e]" aria-hidden="true" />
            <select
              aria-label="Response language"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="bg-transparent text-xs focus:outline-none"
            >
              {LANGUAGES.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.label}
                </option>
              ))}
            </select>
          </label>

          {messages.length > 0 && (
            <button
              type="button"
              onClick={handleClear}
              className="inline-flex items-center gap-1 rounded-lg border border-[#e3dfd4] bg-white px-2.5 py-1.5 text-xs text-[#5b6461] hover:border-red-200 hover:bg-red-50 hover:text-red-700"
            >
              <Trash2 size={12} aria-hidden="true" />
              Clear
            </button>
          )}
        </div>
      </div>

      <div
        dir={isRtl ? "rtl" : "ltr"}
        className="max-h-[450px] min-h-[290px] space-y-4 overflow-y-auto px-5 py-4"
      >
        {loading ? (
          <p className="py-10 text-center text-xs text-[#5b6461]">Loading conversation…</p>
        ) : messages.length === 0 ? (
          <div className="space-y-4 py-4">
            <p className="text-center text-xs text-[#5b6461]">
              Use the <strong>paperclip button</strong> to upload a contract/scan for instant AI
              evaluation &amp; one-click correction, speak with the microphone, or pick a question below.
            </p>
            <div className="grid gap-2.5 sm:grid-cols-2">
              {starters.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => submitQuestion(prompt)}
                  className="card-hover rounded-xl border border-[#e3dfd4] bg-[#faf8f4] px-3.5 py-2.5 text-left text-xs text-[#182220] hover:border-[#a67c2e]"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) =>
            msg.role === "user" ? (
              <div key={msg.id} className="flex justify-end">
                <div className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-[#142320] px-4 py-2.5 text-xs leading-relaxed text-white">
                  {msg.content}
                </div>
              </div>
            ) : (
              <div key={msg.id} className="flex justify-start">
                <div className="max-w-[92%] space-y-2.5 rounded-2xl rounded-bl-sm border border-[#e3dfd4] bg-[#faf8f4] px-4 py-3 text-xs leading-relaxed text-[#182220]">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {msg.insufficient_evidence && (
                        <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-900">
                          <AlertCircle size={11} aria-hidden="true" />
                          Insufficient evidence
                        </span>
                      )}
                      {msg.evaluation && (
                        <span
                          className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                            msg.evaluation.score >= 60
                              ? "border-red-200 bg-red-50 text-red-800"
                              : msg.evaluation.score >= 30
                                ? "border-amber-200 bg-amber-50 text-amber-800"
                                : "border-emerald-200 bg-emerald-50 text-emerald-800"
                          }`}
                        >
                          <AlertTriangle size={11} aria-hidden="true" />
                          Risk {msg.evaluation.score}/100 · {msg.evaluation.band}
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleSpeak(msg)}
                      aria-label={speakingId === msg.id ? "Stop reading aloud" : "Read answer aloud"}
                      className="rounded-md p-1 text-[#5b6461] hover:bg-white hover:text-[#142320]"
                    >
                      {speakingId === msg.id ? <VolumeX size={13} /> : <Volume2 size={13} />}
                    </button>
                  </div>

                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {/* Inline Correction Prompt Action */}
                  {msg.evaluation?.hasRisks && !msg.evaluation.corrected && (
                    <div className="flex flex-wrap items-center gap-2 border-t border-[#e3dfd4] pt-2.5">
                      <button
                        type="button"
                        onClick={() => handleCorrectFromChat(msg.evaluation.docId, msg.id)}
                        disabled={correctingDocId === msg.evaluation.docId}
                        className="inline-flex items-center gap-1.5 rounded-lg bg-[#142320] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#1f3530] disabled:opacity-60"
                      >
                        <Wand2 size={13} aria-hidden="true" />
                        {correctingDocId === msg.evaluation.docId
                          ? "Correcting Entire Document…"
                          : "Correct Whole Document"}
                      </button>
                      <button
                        type="button"
                        onClick={() => onOpenDocument?.(msg.evaluation.docId)}
                        className="inline-flex items-center gap-1 rounded-lg border border-[#c9bfa7] bg-white px-3 py-2 text-xs font-medium text-[#142320] hover:bg-[#fbf6ea]"
                      >
                        Open Risk Report
                      </button>
                    </div>
                  )}

                  {/* Inline Corrected Document Result Card */}
                  {msg.correctionResult && (
                    <div className="space-y-2 border-t border-emerald-200 pt-2.5">
                      <div className="flex flex-wrap items-center gap-2 text-[11px]">
                        <FileCheck2 size={14} className="text-emerald-700" aria-hidden="true" />
                        <span className="rounded bg-red-50 px-1.5 py-0.5 font-medium text-red-800 border border-red-200">
                          {msg.correctionResult.original_score}/100 ({msg.correctionResult.original_band})
                        </span>
                        <ArrowRight size={12} className="text-emerald-700" aria-hidden="true" />
                        <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-semibold text-emerald-800 border border-emerald-300">
                          {msg.correctionResult.corrected_risk.score}/100 ({msg.correctionResult.corrected_risk.band})
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        <button
                          type="button"
                          onClick={() => onOpenDocument?.(msg.correctionResult.corrected_document.id)}
                          className="rounded-lg bg-[#142320] px-3 py-1.5 text-[11px] font-medium text-white hover:bg-[#1f3530]"
                        >
                          Open Corrected Doc
                        </button>
                        <a
                          href={api.downloadDocxUrl(msg.correctionResult.corrected_document.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#c9bfa7] bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#142320] hover:bg-[#faf8f4]"
                        >
                          <Download size={11} aria-hidden="true" />
                          Download DOCX
                        </a>
                        <a
                          href={api.reportUrl(msg.correctionResult.corrected_document.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#c9bfa7] bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#142320] hover:bg-[#faf8f4]"
                        >
                          <Download size={11} aria-hidden="true" />
                          PDF Report
                        </a>
                      </div>
                    </div>
                  )}

                  {msg.fallback_reason && (
                    <p className="text-[11px] text-amber-800">{msg.fallback_reason}</p>
                  )}

                  {msg.citations?.length > 0 && (
                    <div className="space-y-1.5 border-t border-[#e3dfd4] pt-2">
                      <p className="text-[10px] font-semibold uppercase tracking-wide text-[#5b6461]">
                        Citations
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {msg.citations.map((c, idx) =>
                          c.kind === "law" && c.url ? (
                            <a
                              key={`${msg.id}-law-${idx}`}
                              href={c.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              title={`${c.snippet} (effective ${c.effective_date || "N/A"})`}
                              className="inline-flex items-center gap-1 rounded-lg border border-[#d8d3c6] bg-white px-2 py-1 text-[11px] text-[#8a6522] hover:border-[#a67c2e]"
                            >
                              <BookOpen size={11} aria-hidden="true" />
                              {c.label}
                              <ExternalLink size={10} aria-hidden="true" />
                            </a>
                          ) : (
                            <button
                              key={`${msg.id}-doc-${idx}`}
                              type="button"
                              onClick={() =>
                                onJumpToQuote?.({
                                  id: `${msg.id}-doc-${idx}`,
                                  start_offset: c.start_offset,
                                  end_offset: c.end_offset,
                                })
                              }
                              title={c.snippet}
                              className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] text-emerald-900 hover:bg-emerald-100"
                            >
                              <FileSearch size={11} aria-hidden="true" />
                              {c.label}
                            </button>
                          )
                        )}
                      </div>
                    </div>
                  )}

                  {msg.engine && (
                    <p className="text-[10px] text-[#7c8582]">
                      {msg.engine}
                      {msg.model ? ` · ${msg.model}` : ""}
                    </p>
                  )}
                </div>
              </div>
            )
          )
        )}

        {(sending || uploading || correctingDocId) && (
          <div className="flex justify-start">
            <div className="rounded-2xl rounded-bl-sm border border-[#e3dfd4] bg-[#faf8f4] px-4 py-2.5 text-xs text-[#5b6461]">
              {uploading
                ? "Uploading, running OCR & evaluating risks…"
                : correctingDocId
                  ? "Applying AI corrections to the entire document…"
                  : "Analyzing sources…"}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {error && (
        <p role="alert" className="mx-5 mb-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
          {error}
        </p>
      )}

      {(listening || transcribing) && (
        <div className="mx-4 mt-3 flex items-center justify-between gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-900">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-red-600 motion-safe:animate-pulse" aria-hidden="true" />
            <span className="font-medium">
              {transcribing
                ? "Transcribing recorded audio…"
                : `Listening (${Math.floor(listenSeconds / 60)}:${String(listenSeconds % 60).padStart(2, "0")}) — speak clearly`}
            </span>
          </div>
          {listening && (
            <button
              type="button"
              onClick={stopAllVoice}
              className="rounded-md border border-red-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-red-800 hover:bg-red-100"
            >
              Stop
            </button>
          )}
        </div>
      )}

      {pendingFile && (
        <div className="mx-4 mt-3 flex items-center justify-between gap-2 rounded-lg border border-[#c9bfa7] bg-[#fcf8ee] px-3 py-2 text-xs">
          <div className="flex min-w-0 items-center gap-2">
            <FileText size={14} className="shrink-0 text-[#a67c2e]" aria-hidden="true" />
            <span className="truncate font-medium text-[#142320]">{pendingFile.name}</span>
            <span className="shrink-0 text-[11px] text-[#5b6461]">
              {formatFileSize(pendingFile.size)} · ready to send
            </span>
          </div>
          <button
            type="button"
            onClick={() => setPendingFile(null)}
            aria-label={`Remove ${pendingFile.name}`}
            className="rounded p-0.5 text-[#5b6461] hover:bg-white hover:text-red-700"
          >
            <X size={13} />
          </button>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitQuestion();
        }}
        className="flex items-end gap-2 border-t border-[#efece4] p-4"
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg,.webp,.tif,.tiff,.bmp,.mp3,.wav,.m4a,.ogg,.webm"
          onChange={handleStageFile}
          className="sr-only"
          aria-hidden="true"
        />
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          title="Attach contract, scan, text, or audio (waits until you send)"
          aria-label="Attach file"
          className={`inline-flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-lg border transition disabled:opacity-50 ${
            pendingFile
              ? "border-[#a67c2e] bg-[#fbf6ea] text-[#8a6522]"
              : "border-[#e3dfd4] bg-[#faf8f4] text-[#142320] hover:border-[#a67c2e] hover:bg-[#fbf6ea]"
          }`}
        >
          <Paperclip size={15} />
        </button>

        <button
          type="button"
          onClick={toggleVoiceInput}
          aria-label={listening ? "Stop voice dictation" : "Start voice dictation"}
          className={`inline-flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-lg border transition ${
            listening
              ? "border-red-300 bg-red-50 text-red-700"
              : "border-[#e3dfd4] bg-[#faf8f4] text-[#142320] hover:border-[#a67c2e]"
          }`}
        >
          {listening ? <MicOff size={15} /> : <Mic size={15} />}
        </button>

        <textarea
          rows={1}
          dir={isRtl ? "rtl" : "ltr"}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submitQuestion();
            }
          }}
          disabled={sending || uploading}
          placeholder={
            listening
              ? "Listening… speak your question"
              : pendingFile
                ? `Ask a question about ${pendingFile.name}, or click Send to evaluate…`
                : documentId
                  ? "Ask about this contract, or attach a new file…"
                  : "Attach a file, or ask about contracts, labor, GDPR, UAE tax…"
          }
          aria-label="Message Legal Compliance Assistant"
          className="max-h-28 flex-1 resize-y rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-3.5 py-2.5 text-xs text-[#182220] placeholder:text-[#7c8582] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
        />

        <button
          type="submit"
          disabled={sending || uploading || (!input.trim() && !pendingFile)}
          aria-label="Send message"
          className="inline-flex h-[38px] items-center gap-1.5 rounded-lg bg-[#142320] px-4 text-xs font-medium text-white hover:bg-[#1f3530] disabled:opacity-50"
        >
          <Send size={14} aria-hidden="true" />
          Send
        </button>
      </form>
      </div>
    </div>
  );
}
