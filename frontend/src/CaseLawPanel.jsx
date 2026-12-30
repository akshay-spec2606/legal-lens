import { useEffect, useState } from "react";
import { ExternalLink, Gavel, Lightbulb, Search } from "lucide-react";
import { api } from "./api.js";

const DOMAINS = ["all", "contract", "corporate", "labor", "privacy"];
const JURISDICTIONS = ["all", "India", "EU/GDPR", "Global"];

export default function CaseLawPanel() {
  const [cases, setCases] = useState([]);
  const [query, setQuery] = useState("");
  const [domain, setDomain] = useState("all");
  const [jurisdiction, setJurisdiction] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .searchCases(query, domain, jurisdiction)
      .then((rows) => {
        if (!cancelled) setCases(rows || []);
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
  }, [query, domain, jurisdiction]);

  return (
    <div className="card-clean space-y-5 rounded-2xl p-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 font-legal text-lg font-semibold text-[#142320]">
            <Gavel size={18} className="text-[#a67c2e]" aria-hidden="true" />
            Legal Precedents &amp; Case Law Search ({cases.length})
          </h3>
          <p className="mt-0.5 text-xs text-[#5b6461]">
            NLP/BM25 search across landmark Supreme Court of India, CJEU (GDPR), and common-law precedents with dispute-resolution argument tips.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="relative">
            <Search
              size={13}
              className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-[#5b6461]"
              aria-hidden="true"
            />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. non-compete, Section 74, stamp duty…"
              className="w-60 rounded-lg border border-[#e3dfd4] bg-[#faf8f4] py-1.5 pl-8 pr-3 text-xs text-[#182220] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
            />
          </label>

          <select
            aria-label="Filter cases by domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="rounded-lg border border-[#e3dfd4] bg-white px-2.5 py-1.5 text-xs text-[#182220]"
          >
            {DOMAINS.map((d) => (
              <option key={d} value={d}>
                {d === "all" ? "All domains" : d}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter cases by jurisdiction"
            value={jurisdiction}
            onChange={(e) => setJurisdiction(e.target.value)}
            className="rounded-lg border border-[#e3dfd4] bg-white px-2.5 py-1.5 text-xs text-[#182220]"
          >
            {JURISDICTIONS.map((j) => (
              <option key={j} value={j}>
                {j === "all" ? "All jurisdictions" : j}
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <p role="alert" className="text-xs text-[#b91c1c]">
          {error}
        </p>
      )}

      {loading ? (
        <p className="py-10 text-center text-xs text-[#5b6461]">Searching precedents…</p>
      ) : cases.length === 0 ? (
        <p className="rounded-xl border border-dashed border-[#d8d3c6] py-10 text-center text-xs text-[#5b6461]">
          No precedents matched your query. Try keywords like “Section 27”, “force majeure”, “arbitration seat”, or “GDPR”.
        </p>
      ) : (
        <ul className="space-y-4">
          {cases.map((c) => (
            <li
              key={c.id}
              className="card-hover rounded-xl border border-[#e3dfd4] bg-white p-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2 text-[10px] font-semibold uppercase tracking-wide">
                    <span className="rounded-full bg-[#f6f4ef] px-2 py-0.5 text-[#8a6522] border border-[#e3dfd4]">
                      {c.jurisdiction}
                    </span>
                    <span className="rounded-full bg-[#f6f4ef] px-2 py-0.5 text-[#142320] border border-[#e3dfd4]">
                      {c.domain}
                    </span>
                    <span className="text-[#5b6461]">{c.year}</span>
                  </div>
                  <h4 className="mt-1.5 font-legal text-base font-semibold text-[#142320]">
                    {c.title}
                  </h4>
                  <p className="text-xs text-[#5b6461]">
                    {c.citation} · {c.court}
                  </p>
                </div>

                <a
                  href={c.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg border border-[#d8d3c6] bg-[#faf8f4] px-2.5 py-1.5 text-[11px] font-medium text-[#142320] hover:border-[#a67c2e]"
                >
                  Source
                  <ExternalLink size={11} aria-hidden="true" />
                </a>
              </div>

              <p className="mt-2.5 text-xs leading-relaxed text-[#475569]">
                <strong>Summary:</strong> {c.summary}
              </p>
              <p className="mt-1.5 rounded-lg border-l-2 border-[#142320] bg-[#faf8f4] px-3 py-2 text-xs leading-relaxed text-[#142320]">
                <strong>Holding:</strong> {c.holding}
              </p>

              {c.argument_tips?.length > 0 && (
                <div className="mt-3 space-y-1">
                  <p className="inline-flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wide text-[#8a6522]">
                    <Lightbulb size={12} aria-hidden="true" />
                    Suggested Legal Arguments
                  </p>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-[#334155]">
                    {c.argument_tips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
