const API_BASE = (import.meta.env.VITE_API_BASE || "").replace(/\/+$/, "");

function apiUrl(path) {
  return `${API_BASE}${path}`;
}

async function request(url, options) {
  const res = await fetch(apiUrl(url), options);
  if (res.status === 204) return null;

  const contentType = res.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const json = isJson ? await res.json().catch(() => null) : null;

  if (!res.ok) {
    const msg =
      json && typeof json.detail === "string"
        ? json.detail
        : "Request failed. Check that the backend is running.";
    throw new Error(msg);
  }

  if (!isJson || json === null) {
    throw new Error(
      "Backend API is not connected yet. Set VITE_API_BASE in Vercel Environment Variables to your deployed FastAPI backend URL."
    );
  }

  return json;
}

export const api = {
  health: () => request("/api/health"),
  stats: () => request("/api/documents/stats"),
  listDocuments: () => request("/api/documents"),
  getDocument: (id) => request(`/api/documents/${encodeURIComponent(id)}`),
  deleteDocument: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}`, { method: "DELETE" }),
  uploadDocument: (file) => {
    const body = new FormData();
    body.append("file", file);
    return request("/api/documents/upload", { method: "POST", body });
  },
  pasteDocument: (filename, text) =>
    request("/api/documents/paste", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename, text }),
    }),
  retryOcr: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/ocr`, { method: "POST" }),
  analyzeDocument: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/analyze`, { method: "POST" }),
  getResults: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/results`),
  getRisk: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/risk`),
  correctDocument: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/correct`, { method: "POST" }),
  verifyHash: (id) =>
    request(`/api/documents/${encodeURIComponent(id)}/verify-hash`, { method: "POST" }),
  reportUrl: (id) => apiUrl(`/api/documents/${encodeURIComponent(id)}/report`),
  downloadDocxUrl: (id) => apiUrl(`/api/documents/${encodeURIComponent(id)}/download-docx`),

  getLegalSources: (q = "", domain = "all", jurisdiction = "all") => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (domain && domain !== "all") params.set("domain", domain);
    if (jurisdiction && jurisdiction !== "all") params.set("jurisdiction", jurisdiction);
    const qs = params.toString();
    return request(qs ? `/api/legal/sources?${qs}` : "/api/legal/sources");
  },

  searchCases: (q = "", domain = "all", jurisdiction = "all") => {
    const params = new URLSearchParams();
    if (q.trim()) params.set("q", q.trim());
    if (domain && domain !== "all") params.set("domain", domain);
    if (jurisdiction && jurisdiction !== "all") params.set("jurisdiction", jurisdiction);
    const qs = params.toString();
    return request(qs ? `/api/cases/search?${qs}` : "/api/cases/search");
  },

  listTemplates: () => request("/api/templates"),
  generateTemplate: (payload) =>
    request("/api/templates/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  exportTemplateDocx: async (payload) => {
    const res = await fetch(apiUrl("/api/templates/export-docx"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error("Failed to export DOCX file.");
    return res.blob();
  },

  getChatSessions: () => request("/api/chat/sessions"),
  evaluateInChat: (documentId, prompt = "") =>
    request("/api/chat/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id: documentId, prompt: prompt || null }),
    }),
  getChatHistory: (documentId = null) =>
    request(
      documentId
        ? `/api/chat/history?document_id=${encodeURIComponent(documentId)}`
        : "/api/chat/history"
    ),
  clearChatHistory: (documentId = null) =>
    request(
      documentId
        ? `/api/chat/history?document_id=${encodeURIComponent(documentId)}`
        : "/api/chat/history",
      { method: "DELETE" }
    ),
  sendChat: (question, documentId = null, domain = "all", language = "en") =>
    request("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        document_id: documentId || null,
        domain,
        language,
      }),
    }),
  transcribeAudio: (blob, filename = "voice.webm") => {
    const body = new FormData();
    body.append("file", blob, filename);
    return request("/api/chat/transcribe", { method: "POST", body });
  },
};
