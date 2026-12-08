import { useState } from "react";
import { api, SbCategory, SbStatus } from "../api";
import { useApi } from "../useApi";

const CATEGORIES: SbCategory[] = ["MANDATORY", "RECOMMENDED", "OPTIONAL"];
const STATUSES: SbStatus[] = ["ACTIVE", "SUPERSEDED", "TERMINATED"];

export function ServiceBulletinsPage() {
  const [category, setCategory] = useState<SbCategory | "">("");
  const [status, setStatus] = useState<SbStatus | "">("");
  const { data, error, loading } = useApi(
    () => api.serviceBulletins({ category: category || undefined, status: status || undefined }),
    [category, status],
  );
  const filtered = category !== "" || status !== "";

  function clearFilters() {
    setCategory("");
    setStatus("");
  }

  if (error) return <p className="error">{error}</p>;
  if (loading && data === null) return <p className="muted">Loading service bulletins…</p>;

  const bulletins = data ?? [];

  return (
    <section>
      <div className="page-head">
        <h1>Service Bulletins</h1>
        <div className="filter-bar">
          <label>
            Category
            <select
              aria-label="Category"
              value={category}
              onChange={(e) => setCategory(e.target.value as SbCategory | "")}
            >
              <option value="">All</option>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            Status
            <select
              aria-label="Status"
              value={status}
              onChange={(e) => setStatus(e.target.value as SbStatus | "")}
            >
              <option value="">All</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn" onClick={clearFilters} disabled={!filtered}>
            Clear filters
          </button>
        </div>
      </div>
      <table>
        <thead>
          <tr>
            <th>Number</th>
            <th>Title</th>
            <th>Family</th>
            <th>Category</th>
            <th>Status</th>
            <th>Related AD</th>
            <th className="num">Deadline (cyc)</th>
          </tr>
        </thead>
        <tbody>
          {bulletins.length === 0 ? (
            <tr>
              <td colSpan={7} className="muted empty-row">
                {loading
                  ? "Loading service bulletins…"
                  : filtered
                    ? "No bulletins match these filters."
                    : "No service bulletins loaded."}
                {filtered && !loading && (
                  <>
                    {" "}
                    <button type="button" className="link-button" onClick={clearFilters}>
                      Clear filters
                    </button>
                  </>
                )}
              </td>
            </tr>
          ) : (
            bulletins.map((s) => (
              <tr key={s.id}>
                <td>{s.sbNumber}</td>
                <td>{s.title}</td>
                <td>{s.family}</td>
                <td>
                  <span className={`chip cat-${s.category.toLowerCase()}`}>{s.category}</span>
                </td>
                <td>{s.status}</td>
                <td>{s.relatedAdNumber ?? "—"}</td>
                <td className="num">{s.complianceDeadlineCycles?.toLocaleString() ?? "—"}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </section>
  );
}
