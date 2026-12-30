import { useEffect, useState } from "react";
import {
  Check,
  Copy,
  Download,
  Eye,
  FilePlus2,
  Pencil,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { api } from "./api.js";

const JURISDICTIONS = ["India", "UAE", "EU/GDPR", "US/General"];
const CURRENCIES = ["INR", "USD", "AED", "EUR", "GBP"];

const DEFAULT_FORM = {
  template_id: "msa",
  jurisdiction: "India",
  city: "Bengaluru",
  effective_date: new Date().toISOString().slice(0, 10),
  party_a: "Acme Technologies Pvt. Ltd.",
  party_a_role: "",
  party_a_address: "",
  party_a_signatory: "",
  party_b: "Northstar Consulting LLP",
  party_b_role: "",
  party_b_address: "",
  party_b_signatory: "",
  contact_email: "legal@example.com",
  term_months: 12,
  notice_period_days: 30,
  cure_period_days: 15,
  auto_renewal: false,
  purpose: "evaluating and executing a strategic technology collaboration",
  currency: "INR",
  contract_value: "",
  payment_terms: "Net 30 days from valid GST/tax invoice",
  late_interest_rate: "",
  profit_share_a: 50,
  profit_share_b: 50,
  nda_type: "mutual",
  confidentiality_years: 3,
  ip_ownership: "client",
  liability_cap: "12 months' fees",
  dispute_mode: "arbitration",
  non_solicitation_months: 0,
  include_data_protection: true,
  include_force_majeure: true,
  include_stamp_duty: true,
  special_terms: "",
  use_gemini: false,
};

const INPUT_CLS =
  "w-full rounded-lg border border-[#e3dfd4] bg-[#faf8f4] px-2.5 py-1.5 text-xs text-[#182220] placeholder:text-[#8c9491] focus:border-[#a67c2e] focus:bg-white focus:outline-none";

function Field({ label, children, hint }) {
  return (
    <label className="block space-y-1">
      <span className="block text-[10px] font-semibold uppercase tracking-wide text-[#5b6461]">
        {label}
      </span>
      {children}
      {hint && <span className="block text-[10px] text-[#7c8582]">{hint}</span>}
    </label>
  );
}

export default function GeneratorPanel({ onSavedToWorkspace }) {
  const [templates, setTemplates] = useState([]);
  const [form, setForm] = useState(DEFAULT_FORM);
  const [generated, setGenerated] = useState(null);
  const [editedTitle, setEditedTitle] = useState("");
  const [editedBody, setEditedBody] = useState("");
  const [editingBody, setEditingBody] = useState(false);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listTemplates()
      .then((rows) => setTemplates(rows || []))
      .catch((err) => setError(err.message));
  }, []);

  function update(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function buildPayload() {
    return {
      ...form,
      effective_date: form.effective_date || null,
      term_months: Number(form.term_months) || 12,
      notice_period_days: Math.max(0, Number(form.notice_period_days) || 0),
      cure_period_days: Math.max(0, Number(form.cure_period_days) || 0),
      confidentiality_years: Math.max(1, Number(form.confidentiality_years) || 3),
      non_solicitation_months: Math.max(0, Number(form.non_solicitation_months) || 0),
      profit_share_a: Math.max(0, Math.min(100, Number(form.profit_share_a) || 0)),
      profit_share_b: Math.max(0, Math.min(100, Number(form.profit_share_b) || 0)),
    };
  }

  async function handleGenerate(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api.generateTemplate(buildPayload());
      setGenerated(res);
      setEditedTitle(res.title);
      setEditedBody(res.content);
      setEditingBody(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const isEdited =
    Boolean(generated) &&
    (editedBody !== generated.content || editedTitle !== generated.title);

  async function handleDownloadDocx() {
    setError("");
    try {
      const payload = buildPayload();
      if (generated && editedBody.trim()) {
        payload.custom_title = editedTitle.trim() || generated.title;
        payload.custom_content = editedBody;
      }
      const blob = await api.exportTemplateDocx(payload);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${form.template_id}-${form.jurisdiction.toLowerCase().replace("/", "-")}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCopy() {
    if (!generated) return;
    try {
      await navigator.clipboard.writeText(editedBody);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* ignore */
    }
  }

  async function handleSaveToWorkspace() {
    if (!generated) return;
    setSaving(true);
    setError("");
    try {
      const doc = await api.pasteDocument(
        `${form.template_id}-${form.jurisdiction.toLowerCase().replace("/", "-")}.txt`,
        editedBody
      );
      onSavedToWorkspace?.(doc);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  const activeTemplate = templates.find((t) => t.id === form.template_id);
  const isPrivacyPolicy = form.template_id === "privacy_policy";
  const isNda = form.template_id === "nda";
  const isPartnership = form.template_id === "partnership";

  return (
    <div className="grid gap-5 lg:grid-cols-[440px_1fr]">
      <form
        onSubmit={handleGenerate}
        className="card-clean max-h-[82vh] space-y-4 overflow-y-auto rounded-2xl p-5"
      >
        <div className="flex items-start justify-between gap-2">
          <div>
            <h3 className="font-legal text-lg font-semibold text-[#142320]">
              Smart Document Generator
            </h3>
            <p className="mt-0.5 text-xs text-[#5b6461]">
              Customize every party, term, financial, and compliance clause.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setForm(DEFAULT_FORM)}
            title="Reset fields to defaults"
            className="inline-flex items-center gap-1 rounded-lg border border-[#e3dfd4] bg-white px-2 py-1 text-[11px] text-[#5b6461] hover:text-[#142320]"
          >
            <RotateCcw size={11} aria-hidden="true" />
            Reset
          </button>
        </div>

        {/* Section 1: Document & Jurisdiction */}
        <fieldset className="space-y-2.5 rounded-xl border border-[#efece4] bg-[#fcfbf8] p-3.5">
          <legend className="px-1 text-[10px] font-semibold uppercase tracking-wider text-[#8a6522]">
            1. Document &amp; Jurisdiction
          </legend>

          <Field label="Template" hint={activeTemplate?.description}>
            <select
              value={form.template_id}
              onChange={(e) => update("template_id", e.target.value)}
              className={INPUT_CLS}
            >
              {(templates.length
                ? templates
                : [
                    { id: "nda", title: "Non-Disclosure Agreement (NDA)" },
                    { id: "mou", title: "Memorandum of Understanding (MOU)" },
                    { id: "partnership", title: "Partnership Agreement" },
                    { id: "msa", title: "Master Service Agreement (MSA)" },
                    { id: "privacy_policy", title: "Data Privacy & Protection Policy" },
                  ]
              ).map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title}
                </option>
              ))}
            </select>
          </Field>

          <div className="grid grid-cols-3 gap-2">
            <Field label="Jurisdiction">
              <select
                value={form.jurisdiction}
                onChange={(e) => update("jurisdiction", e.target.value)}
                className={INPUT_CLS}
              >
                {JURISDICTIONS.map((j) => (
                  <option key={j} value={j}>
                    {j}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="City / Seat">
              <input
                type="text"
                value={form.city}
                onChange={(e) => update("city", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
            <Field label="Effective Date">
              <input
                type="date"
                value={form.effective_date}
                onChange={(e) => update("effective_date", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
          </div>

          {isNda && (
            <Field label="NDA Type">
              <select
                value={form.nda_type}
                onChange={(e) => update("nda_type", e.target.value)}
                className={INPUT_CLS}
              >
                <option value="mutual">Mutual (both parties protect info)</option>
                <option value="one_way">One-Way (Party B protects Party A's info)</option>
              </select>
            </Field>
          )}
        </fieldset>

        {/* Section 2: Parties & Signatories */}
        <fieldset className="space-y-2.5 rounded-xl border border-[#efece4] bg-[#fcfbf8] p-3.5">
          <legend className="px-1 text-[10px] font-semibold uppercase tracking-wider text-[#8a6522]">
            2. Parties &amp; Signatories
          </legend>

          <div className="grid grid-cols-2 gap-2">
            <Field label={isPrivacyPolicy ? "Organization Name" : "Party A Name"}>
              <input
                type="text"
                required
                value={form.party_a}
                onChange={(e) => update("party_a", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
            <Field label="Role (optional)">
              <input
                type="text"
                value={form.party_a_role}
                onChange={(e) => update("party_a_role", e.target.value)}
                placeholder={isPrivacyPolicy ? "Data Fiduciary" : "Client / Partner 1"}
                className={INPUT_CLS}
              />
            </Field>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Field label="Party A Signatory">
              <input
                type="text"
                value={form.party_a_signatory}
                onChange={(e) => update("party_a_signatory", e.target.value)}
                placeholder="Name, Director"
                className={INPUT_CLS}
              />
            </Field>
            <Field label="Party A Address">
              <input
                type="text"
                value={form.party_a_address}
                onChange={(e) => update("party_a_address", e.target.value)}
                placeholder="Registered office"
                className={INPUT_CLS}
              />
            </Field>
          </div>

          {!isPrivacyPolicy && (
            <>
              <div className="border-t border-[#efece4] pt-2 grid grid-cols-2 gap-2">
                <Field label="Party B Name">
                  <input
                    type="text"
                    value={form.party_b}
                    onChange={(e) => update("party_b", e.target.value)}
                    className={INPUT_CLS}
                  />
                </Field>
                <Field label="Role (optional)">
                  <input
                    type="text"
                    value={form.party_b_role}
                    onChange={(e) => update("party_b_role", e.target.value)}
                    placeholder="Vendor / Partner 2"
                    className={INPUT_CLS}
                  />
                </Field>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <Field label="Party B Signatory">
                  <input
                    type="text"
                    value={form.party_b_signatory}
                    onChange={(e) => update("party_b_signatory", e.target.value)}
                    placeholder="Name, Partner"
                    className={INPUT_CLS}
                  />
                </Field>
                <Field label="Party B Address">
                  <input
                    type="text"
                    value={form.party_b_address}
                    onChange={(e) => update("party_b_address", e.target.value)}
                    placeholder="Registered office"
                    className={INPUT_CLS}
                  />
                </Field>
              </div>
            </>
          )}

          <Field label={isPrivacyPolicy ? "Privacy Officer Email" : "Legal Notice Email"}>
            <input
              type="email"
              value={form.contact_email}
              onChange={(e) => update("contact_email", e.target.value)}
              placeholder="legal@company.com"
              className={INPUT_CLS}
            />
          </Field>
        </fieldset>

        {/* Section 3: Commercial & Term */}
        <fieldset className="space-y-2.5 rounded-xl border border-[#efece4] bg-[#fcfbf8] p-3.5">
          <legend className="px-1 text-[10px] font-semibold uppercase tracking-wider text-[#8a6522]">
            3. Commercial &amp; Term
          </legend>

          <Field label="Business Purpose / Scope">
            <textarea
              rows={2}
              value={form.purpose}
              onChange={(e) => update("purpose", e.target.value)}
              className={INPUT_CLS}
            />
          </Field>

          <div className="grid grid-cols-3 gap-2">
            <Field label="Term (Months)">
              <input
                type="number"
                min={1}
                max={120}
                value={form.term_months}
                onChange={(e) => update("term_months", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
            <Field label="Notice (Days)">
              <input
                type="number"
                min={0}
                max={365}
                value={form.notice_period_days}
                onChange={(e) => update("notice_period_days", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
            <Field label="Cure (Days)">
              <input
                type="number"
                min={0}
                max={180}
                value={form.cure_period_days}
                onChange={(e) => update("cure_period_days", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
          </div>

          {!isPrivacyPolicy && (
            <>
              <div className="grid grid-cols-3 gap-2">
                <Field label="Currency">
                  <select
                    value={form.currency}
                    onChange={(e) => update("currency", e.target.value)}
                    className={INPUT_CLS}
                  >
                    {CURRENCIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label={isPartnership ? "Capital / Value" : "Contract Value"}>
                  <input
                    type="text"
                    value={form.contract_value}
                    onChange={(e) => update("contract_value", e.target.value)}
                    placeholder="e.g. 500,000"
                    className={INPUT_CLS}
                  />
                </Field>
                <Field label="Late Interest">
                  <input
                    type="text"
                    value={form.late_interest_rate}
                    onChange={(e) => update("late_interest_rate", e.target.value)}
                    placeholder="e.g. 1.5%/mo"
                    className={INPUT_CLS}
                  />
                </Field>
              </div>

              <Field label="Payment Terms">
                <input
                  type="text"
                  value={form.payment_terms}
                  onChange={(e) => update("payment_terms", e.target.value)}
                  className={INPUT_CLS}
                />
              </Field>

              {isPartnership && (
                <div className="grid grid-cols-2 gap-2">
                  <Field label="Party A Profit Share (%)">
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={form.profit_share_a}
                      onChange={(e) => {
                        const a = Math.max(0, Math.min(100, Number(e.target.value) || 0));
                        setForm((prev) => ({ ...prev, profit_share_a: a, profit_share_b: 100 - a }));
                      }}
                      className={INPUT_CLS}
                    />
                  </Field>
                  <Field label="Party B Profit Share (%)">
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={form.profit_share_b}
                      onChange={(e) => {
                        const b = Math.max(0, Math.min(100, Number(e.target.value) || 0));
                        setForm((prev) => ({ ...prev, profit_share_b: b, profit_share_a: 100 - b }));
                      }}
                      className={INPUT_CLS}
                    />
                  </Field>
                </div>
              )}

              <label className="flex items-center gap-2 pt-1 text-xs text-[#475569]">
                <input
                  type="checkbox"
                  checked={form.auto_renewal}
                  onChange={(e) => update("auto_renewal", e.target.checked)}
                  className="accent-[#142320]"
                />
                Allow renewal with advance written reminder &amp; opt-out
              </label>
            </>
          )}
        </fieldset>

        {/* Section 4: Legal Protections & Custom Clauses */}
        <fieldset className="space-y-2.5 rounded-xl border border-[#efece4] bg-[#fcfbf8] p-3.5">
          <legend className="px-1 text-[10px] font-semibold uppercase tracking-wider text-[#8a6522]">
            4. Legal Protections &amp; Custom Clauses
          </legend>

          <div className="grid grid-cols-2 gap-2">
            <Field label={isPrivacyPolicy ? "Retention (Years)" : "Confidentiality (Years)"}>
              <input
                type="number"
                min={1}
                max={20}
                value={form.confidentiality_years}
                onChange={(e) => update("confidentiality_years", e.target.value)}
                className={INPUT_CLS}
              />
            </Field>
            {!isPrivacyPolicy && (
              <Field label="Non-Solicitation (Months)" hint="0 = omit (Sec. 27 safe)">
                <input
                  type="number"
                  min={0}
                  max={60}
                  value={form.non_solicitation_months}
                  onChange={(e) => update("non_solicitation_months", e.target.value)}
                  className={INPUT_CLS}
                />
              </Field>
            )}
          </div>

          {!isPrivacyPolicy && (
            <>
              <div className="grid grid-cols-2 gap-2">
                <Field label="IP Ownership">
                  <select
                    value={form.ip_ownership}
                    onChange={(e) => update("ip_ownership", e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="client">Party A (Client) owns Deliverables</option>
                    <option value="provider">Party B (Provider) + License</option>
                    <option value="joint">Joint Equal Ownership</option>
                  </select>
                </Field>
                <Field label="Dispute Resolution">
                  <select
                    value={form.dispute_mode}
                    onChange={(e) => update("dispute_mode", e.target.value)}
                    className={INPUT_CLS}
                  >
                    <option value="arbitration">Arbitration (with seat)</option>
                    <option value="courts">Competent Civil Courts</option>
                  </select>
                </Field>
              </div>

              <Field label="Liability Cap">
                <input
                  type="text"
                  value={form.liability_cap}
                  onChange={(e) => update("liability_cap", e.target.value)}
                  placeholder="e.g. 12 months' fees paid or payable"
                  className={INPUT_CLS}
                />
              </Field>

              <div className="flex flex-wrap gap-x-4 gap-y-1.5 pt-1 text-xs text-[#475569]">
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.include_data_protection}
                    onChange={(e) => update("include_data_protection", e.target.checked)}
                    className="accent-[#142320]"
                  />
                  Data Protection
                </label>
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.include_force_majeure}
                    onChange={(e) => update("include_force_majeure", e.target.checked)}
                    className="accent-[#142320]"
                  />
                  Force Majeure
                </label>
                <label className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.include_stamp_duty}
                    onChange={(e) => update("include_stamp_duty", e.target.checked)}
                    className="accent-[#142320]"
                  />
                  Stamp Duty / Tax
                </label>
              </div>
            </>
          )}

          <Field label="Custom / Special Conditions (optional)">
            <textarea
              rows={3}
              value={form.special_terms}
              onChange={(e) => update("special_terms", e.target.value)}
              placeholder="Add milestones, deliverables, SLA targets, exclusions, or custom clauses…"
              className={INPUT_CLS}
            />
          </Field>

          <label className="flex items-center gap-2 pt-0.5 text-xs text-[#5b6461]">
            <input
              type="checkbox"
              checked={form.use_gemini}
              onChange={(e) => update("use_gemini", e.target.checked)}
              className="accent-[#142320]"
            />
            Polish draft with Gemini (when API key is configured)
          </label>
        </fieldset>

        <button
          type="submit"
          disabled={busy}
          className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#142320] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#1f3530] disabled:opacity-60"
        >
          <Sparkles size={14} aria-hidden="true" />
          {busy ? "Generating draft…" : "Generate Custom Document"}
        </button>

        {error && (
          <p role="alert" className="text-xs text-[#b91c1c]">
            {error}
          </p>
        )}
      </form>

      <div className="card-clean flex flex-col rounded-2xl p-5">
        {!generated ? (
          <div className="flex flex-1 flex-col items-center justify-center py-16 text-center">
            <FilePlus2 size={32} className="text-[#c9bfa7]" aria-hidden="true" />
            <h4 className="mt-3 font-legal text-lg text-[#142320]">
              Ready to draft your custom legal document
            </h4>
            <p className="mt-1 max-w-sm text-xs text-[#5b6461]">
              Fill in party addresses, signatories, financial terms, liability caps, IP ownership,
              and optional clauses on the left, then generate and export as DOCX or analyze its risk.
            </p>
          </div>
        ) : (
          <>
            <div className="mb-3 flex flex-wrap items-start justify-between gap-2 border-b border-[#efece4] pb-3">
              <div className="min-w-0 flex-1">
                {editingBody ? (
                  <input
                    type="text"
                    value={editedTitle}
                    onChange={(e) => setEditedTitle(e.target.value)}
                    aria-label="Document title"
                    className="w-full rounded-lg border border-[#c9bfa7] bg-[#faf8f4] px-2.5 py-1 font-legal text-base font-semibold text-[#142320] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
                  />
                ) : (
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="font-legal text-base font-semibold text-[#142320]">
                      {editedTitle}
                    </h4>
                    {isEdited && (
                      <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                        Edited
                      </span>
                    )}
                  </div>
                )}
                <p className="mt-0.5 text-[11px] text-[#5b6461]">
                  {generated.jurisdiction} · Engine: {generated.engine}
                  {!isEdited && (
                    <>
                      {" "}· SHA-256: <code>{generated.content_hash.slice(0, 14)}…</code>
                    </>
                  )}
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button
                  type="button"
                  onClick={() => setEditingBody((v) => !v)}
                  className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                    editingBody
                      ? "border-[#142320] bg-[#142320] text-white"
                      : "border-[#c9bfa7] bg-[#fcf8ee] text-[#142320] hover:border-[#a67c2e]"
                  }`}
                >
                  {editingBody ? <Eye size={12} /> : <Pencil size={12} />}
                  {editingBody ? "Preview" : "Edit Body"}
                </button>
                {isEdited && (
                  <button
                    type="button"
                    onClick={() => {
                      setEditedTitle(generated.title);
                      setEditedBody(generated.content);
                    }}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#d8d3c6] bg-white px-2.5 py-1.5 text-xs text-[#5b6461] hover:text-[#142320]"
                  >
                    <RotateCcw size={12} />
                    Revert
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleCopy}
                  className="inline-flex items-center gap-1 rounded-lg border border-[#d8d3c6] bg-white px-2.5 py-1.5 text-xs text-[#142320] hover:bg-[#faf8f4]"
                >
                  {copied ? <Check size={12} className="text-emerald-700" /> : <Copy size={12} />}
                  {copied ? "Copied" : "Copy"}
                </button>
                <button
                  type="button"
                  onClick={handleDownloadDocx}
                  className="inline-flex items-center gap-1 rounded-lg border border-[#d8d3c6] bg-white px-2.5 py-1.5 text-xs text-[#142320] hover:bg-[#faf8f4]"
                >
                  <Download size={12} />
                  DOCX
                </button>
                <button
                  type="button"
                  onClick={handleSaveToWorkspace}
                  disabled={saving || !editedBody.trim()}
                  className="inline-flex items-center gap-1 rounded-lg bg-[#a67c2e] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#8a6522] disabled:opacity-60"
                >
                  {saving ? "Saving…" : "Save & Analyze"}
                </button>
              </div>
            </div>

            {editingBody ? (
              <div className="flex flex-1 flex-col gap-1.5">
                <textarea
                  value={editedBody}
                  onChange={(e) => setEditedBody(e.target.value)}
                  aria-label="Edit generated document body"
                  className="min-h-[64vh] flex-1 resize-y rounded-xl border border-[#c9bfa7] bg-white p-4 font-sans text-xs leading-relaxed text-[#182220] focus:border-[#a67c2e] focus:outline-none focus:ring-2 focus:ring-[#a67c2e]/20"
                />
                <p className="text-right text-[10px] text-[#7c8582]">
                  {editedBody.trim() ? editedBody.trim().split(/\s+/).length : 0} words ·{" "}
                  {editedBody.length.toLocaleString()} chars · Changes apply to Copy, DOCX export, and Save &amp; Analyze
                </p>
              </div>
            ) : (
              <pre className="max-h-[70vh] flex-1 overflow-auto whitespace-pre-wrap rounded-xl border border-[#efece4] bg-[#faf8f4] p-4 font-sans text-xs leading-relaxed text-[#182220]">
                {editedBody}
              </pre>
            )}
          </>
        )}
      </div>
    </div>
  );
}
