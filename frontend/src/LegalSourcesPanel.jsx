import { useEffect, useState } from "react";
import { BookOpen, ExternalLink, Search } from "lucide-react";
import { api } from "./api.js";

const DOMAINS = [
  { id: "all", label: "All domains" },
  { id: "contract", label: "Contract Law" },
  { id: "corporate", label: "Corporate Law" },
  { id: "labor", label: "Labor Law" },
  { id: "privacy", label: "GDPR / DPDP Privacy" },
  { id: "tax", label: "UAE Corporate Tax" },
  { id: "ip", label: "Intellectual Property" },
  { id: "licensing", label: "Business Licensing" },
  { id: "healthcare", label: "HIPAA / Healthcare" },
];

export default function LegalSourcesPanel() {
  const [sources, setSources] = useState([]);
  const [query, setQuery] = useState("");
  const [domain, setDomain] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    api
      .getLegalSources(query, domain)
      .then((rows) => {
        if (!cancelled) setSources(rows || []);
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
  }, [query, domain]);

  return (
    <div className="card-clean rounded-2xl p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 font-legal text-lg font-semibold text-[#142320]">
            <BookOpen size={18} className="text-[#a67c2e]" aria-hidden="true" />
            Official Legal &amp; Regulatory Sources ({sources.length})
          </h3>
          <p className="mt-0.5 text-xs text-[#5b6461]">
            Grounded statutory corpus covering India, UAE, EU/GDPR, and US/HIPAA compliance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filter sources by domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value)}
            className="rounded-lg border border-[#e3dfd4] bg-white px-2.5 py-1.5 text-xs text-[#182220]"
          >
            {DOMAINS.map((d) => (
              <option key={d.id} value={d.id}>
                {d.label}
              </option>
            ))}
          </select>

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
              placeholder="Filter acts or sections…"
              className="rounded-lg border border-[#e3dfd4] bg-[#faf8f4] py-1.5 pl-8 pr-3 text-xs text-[#182220] focus:border-[#a67c2e] focus:bg-white focus:outline-none"
            />
          </label>
        </div>
      </div>

      {error && (
        <p role="alert" className="mb-3 text-xs text-[#b91c1c]">
          {error}
        </p>
      )}

      {loading ? (
        <p className="py-8 text-center text-xs text-[#5b6461]">Loading sources…</p>
      ) : sources.length === 0 ? (
        <p className="py-8 text-center text-xs text-[#5b6461]">
          No legal sources matched your filter.
        </p>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {sources.map((src) => (
            <li
              key={src.id}
              className="card-hover rounded-xl border border-[#e3dfd4] bg-[#faf8f4]/70 p-4"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide">
                    <span className="text-[#8a6522]">{src.jurisdiction}</span>
                    <span className="text-[#94a3b8]">·</span>
                    <span className="text-[#142320]">{src.domain}</span>
                  </div>
                  <p className="mt-1 text-xs font-semibold text-[#142320]">{src.act}</p>
                  <h4 className="text-xs text-[#475569]">
                    {src.section} · {src.title}
                  </h4>
                </div>
                <a
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`Open official text for ${src.act} ${src.section}`}
                  className="rounded-lg p-1.5 text-[#142320] hover:bg-white"
                >
                  <ExternalLink size={13} />
                </a>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-[#475569]">{src.summary}</p>
              <p className="mt-2 text-[10px] text-[#7c8582]">
                Effective: {src.effective_date}
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
