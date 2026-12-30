import { useState } from "react";
import { ClipboardPaste, FileUp } from "lucide-react";
import { api } from "./api.js";

export default function Upload({ onUploaded }) {
  const [mode, setMode] = useState("file"); // file | paste
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [pasteName, setPasteName] = useState("contract.txt");
  const [pasteText, setPasteText] = useState("");
  const [error, setError] = useState("");

  async function processFile(file) {
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const doc = await api.uploadDocument(file);
      onUploaded(doc);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handlePasteSubmit(e) {
    e.preventDefault();
    if (!pasteText.trim()) return;
    setBusy(true);
    setError("");
    try {
      const doc = await api.pasteDocument(pasteName.trim() || "contract.txt", pasteText);
      setPasteText("");
      onUploaded(doc);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 rounded-lg border border-[#e3dfd4] bg-[#f6f4ef] p-0.5 text-xs">
        <button
          type="button"
          onClick={() => setMode("file")}
          className={`inline-flex items-center justify-center gap-1.5 rounded-md px-2 py-1.5 font-medium transition ${
            mode === "file" ? "bg-white text-[#142320] shadow-xs" : "text-[#5b6461] hover:text-[#142320]"
          }`}
        >
          <FileUp size={13} aria-hidden="true" />
          Upload file
        </button>
        <button
          type="button"
          onClick={() => setMode("paste")}
          className={`inline-flex items-center justify-center gap-1.5 rounded-md px-2 py-1.5 font-medium transition ${
            mode === "paste" ? "bg-white text-[#142320] shadow-xs" : "text-[#5b6461] hover:text-[#142320]"
          }`}
        >
          <ClipboardPaste size={13} aria-hidden="true" />
          Paste text
        </button>
      </div>

      {mode === "file" ? (
        <label
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            processFile(e.dataTransfer?.files?.[0]);
          }}
          className={`flex cursor-pointer flex-col items-center gap-2 rounded-xl border border-dashed px-4 py-6 text-center transition focus-within:ring-2 focus-within:ring-[#a67c2e] ${
            dragging
              ? "border-[#a67c2e] bg-[#fbf6ea]"
              : "border-[#cbc3b2] bg-[#faf8f4] hover:border-[#a67c2e] hover:bg-[#fbf6ea]/70"
          }`}
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#142320] text-[#f3e4c3]">
            <FileUp size={18} aria-hidden="true" />
          </div>
          <span className="text-xs font-semibold text-[#142320]">
            {busy ? "Processing & running OCR…" : "Drop file or click to browse"}
          </span>
          <span className="text-[11px] leading-snug text-[#5b6461]">
            PDF, DOCX, TXT, PNG/JPG/TIFF/WebP, MP3/WAV/M4A · Max 20 MB
          </span>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg,.webp,.tif,.tiff,.bmp,.mp3,.wav,.m4a,.ogg,.webm"
            onChange={(e) => {
              const f = e.target.files[0];
              e.target.value = "";
              processFile(f);
            }}
            disabled={busy}
            className="sr-only"
          />
        </label>
      ) : (
        <form onSubmit={handlePasteSubmit} className="space-y-2">
          <input
            type="text"
            value={pasteName}
            onChange={(e) => setPasteName(e.target.value)}
            placeholder="Document title (e.g. nda.txt)"
            className="w-full rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-2.5 py-1.5 text-xs text-[#182220] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
          />
          <textarea
            rows={4}
            value={pasteText}
            onChange={(e) => setPasteText(e.target.value)}
            placeholder="Paste contract or policy text here…"
            className="w-full resize-y rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-2.5 py-2 text-xs text-[#182220] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy || !pasteText.trim()}
            className="w-full rounded-lg bg-[#142320] px-3 py-2 text-xs font-medium text-white hover:bg-[#1f3530] disabled:opacity-50"
          >
            {busy ? "Saving…" : "Add contract text"}
          </button>
        </form>
      )}

      {error && (
        <p role="alert" className="text-xs font-medium text-[#b91c1c]">
          {error}
        </p>
      )}
    </div>
  );
}
