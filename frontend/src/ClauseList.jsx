import { AlertTriangle, CheckCircle2, Scale, ShieldAlert } from "lucide-react";

const STATUS_STYLES = {
  exact: {
    label: "Verified (exact)",
    classes: "bg-emerald-50 text-emerald-800 border-emerald-200",
    Icon: CheckCircle2,
  },
  normalized: {
    label: "Verified (normalized)",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    Icon: AlertTriangle,
  },
  unverified: {
    label: "Unverified quote",
    classes: "bg-red-50 text-red-800 border-red-200",
    Icon: ShieldAlert,
  },
};

export default function ClauseList({
  clauses,
  selectedId,
  onSelect,
  categoryFilter,
  onCategoryChange,
  verifiedFilter,
  onVerifiedChange,
}) {
  const categories = Array.from(new Set(clauses.map((c) => c.category))).sort();

  const filtered = clauses.filter((c) => {
    if (categoryFilter && c.category !== categoryFilter) return false;
    if (verifiedFilter === "verified" && !c.verified) return false;
    if (verifiedFilter === "unverified" && c.verified) return false;
    return true;
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label="Filter by clause category"
          value={categoryFilter}
          onChange={(e) => onCategoryChange(e.target.value)}
          className="rounded-lg border border-[#e3dfd4] bg-white px-2.5 py-1.5 text-xs text-[#182220] focus:border-[#a67c2e] focus:outline-none"
        >
          <option value="">All categories ({clauses.length})</option>
          {categories.map((cat) => (
            <option key={cat} value={cat}>
              {cat.replaceAll("_", " ")}
            </option>
          ))}
        </select>

        <div className="inline-flex rounded-lg border border-[#e3dfd4] bg-[#f6f4ef] p-0.5 text-xs">
          {[
            { id: "all", label: "All" },
            { id: "verified", label: "Verified" },
            { id: "unverified", label: "Unverified" },
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => onVerifiedChange(opt.id)}
              className={`rounded-md px-2.5 py-1 font-medium transition ${
                verifiedFilter === opt.id
                  ? "bg-[#142320] text-white"
                  : "text-[#5b6461] hover:text-[#142320]"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <p className="rounded-lg border border-dashed border-[#d8d3c6] p-6 text-center text-sm text-[#5b6461]">
          No clauses match the current filter.
        </p>
      ) : (
        <ul className="space-y-3">
          {filtered.map((clause) => {
            const meta = STATUS_STYLES[clause.verification_status] || STATUS_STYLES.unverified;
            const StatusIcon = meta.Icon;
            const isSelected = selectedId === clause.id;
            const canJump = clause.start_offset !== null && clause.end_offset !== null;

            return (
              <li key={clause.id}>
                <button
                  type="button"
                  onClick={() => onSelect(clause)}
                  className={`card-hover w-full rounded-xl border p-4 text-left focus:outline-none focus:ring-2 focus:ring-[#a67c2e] ${
                    isSelected
                      ? "border-[#a67c2e] bg-[#fcf9f2]"
                      : "border-[#e3dfd4] bg-white"
                  }`}
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-[#8a6522]">
                        {clause.category.replaceAll("_", " ")}
                      </span>
                      <h4 className="text-sm font-semibold text-[#142320]">
                        {clause.title}
                      </h4>
                    </div>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${meta.classes}`}
                    >
                      <StatusIcon size={12} aria-hidden="true" />
                      {meta.label}
                    </span>
                  </div>

                  {clause.summary && (
                    <p className="mt-2 text-xs leading-relaxed text-[#475569]">
                      {clause.summary}
                    </p>
                  )}

                  <blockquote className="mt-2.5 whitespace-pre-wrap rounded-r-md border-l-2 border-[#a67c2e] bg-[#faf8f4] py-2 pl-3 pr-2 text-xs leading-relaxed text-[#182220]">
                    {clause.quote}
                  </blockquote>

                  <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#5b6461]">
                    {clause.indian_law_ref ? (
                      <span className="inline-flex items-center gap-1 text-[#142320]">
                        <Scale size={12} className="text-[#a67c2e]" aria-hidden="true" />
                        {clause.indian_law_ref}
                      </span>
                    ) : (
                      <span />
                    )}
                    <span>
                      {canJump
                        ? `Offset ${clause.start_offset}–${clause.end_offset} · ${Math.round(clause.confidence * 100)}% conf.`
                        : `Not located · ${Math.round(clause.confidence * 100)}% conf.`}
                    </span>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
